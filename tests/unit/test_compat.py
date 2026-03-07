"""Tests for schema drift detection (_compat.py) and CLI (__main__.py)."""

from __future__ import annotations

import importlib.resources
import json
import sys

import pytest
import yaml
from pytest_httpx import HTTPXMock

from n8n.__main__ import main
from n8n._compat import (
    CompatReport,
    _diff_component_schemas,
    _diff_operation_params,
    _extract_endpoints,
    _load_file_spec,
    check_compatibility,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

MINIMAL_SPEC = {
    "info": {"version": "1.0.0"},
    "paths": {
        "/tags": {"get": {}, "post": {}},
        "/users": {"get": {}},
    },
}


def _bundled_path() -> str:
    ref = importlib.resources.files("n8n").joinpath("openapi.yml")
    with importlib.resources.as_file(ref) as path:
        return str(path)


def _bundled_spec() -> dict:
    with open(_bundled_path()) as f:
        return yaml.safe_load(f)


# ---------------------------------------------------------------------------
# _load_file_spec
# ---------------------------------------------------------------------------


def test_load_file_spec_json(tmp_path):
    f = tmp_path / "spec.json"
    f.write_text(json.dumps(MINIMAL_SPEC))
    result = _load_file_spec(str(f))
    assert result["info"]["version"] == "1.0.0"
    assert "/tags" in result["paths"]


def test_load_file_spec_yaml(tmp_path):
    f = tmp_path / "spec.yaml"
    f.write_text(yaml.dump(MINIMAL_SPEC))
    result = _load_file_spec(str(f))
    assert result["info"]["version"] == "1.0.0"
    assert "/users" in result["paths"]


# ---------------------------------------------------------------------------
# _extract_endpoints
# ---------------------------------------------------------------------------


def test_extract_endpoints_basic():
    eps = _extract_endpoints(MINIMAL_SPEC)
    assert eps["/tags"] == {"GET", "POST"}
    assert eps["/users"] == {"GET"}


def test_extract_endpoints_skips_x_extensions():
    spec = {"paths": {"/foo": {"get": {}, "x-custom": "ignored"}}}
    eps = _extract_endpoints(spec)
    assert "X-CUSTOM" not in eps["/foo"]
    assert "GET" in eps["/foo"]


def test_extract_endpoints_empty_spec():
    assert _extract_endpoints({}) == {}


def test_extract_endpoints_skips_non_dict_paths():
    spec = {"paths": {"/bad": "not-a-dict", "/ok": {"delete": {}}}}
    eps = _extract_endpoints(spec)
    assert "/bad" not in eps
    assert eps["/ok"] == {"DELETE"}


# ---------------------------------------------------------------------------
# CompatReport.summary
# ---------------------------------------------------------------------------


def test_summary_fully_compatible():
    r = CompatReport(
        is_compatible=True,
        bundled_version="1.0.0",
        remote_version="1.0.0",
    )
    s = r.summary()
    assert "No differences" in s
    assert "1.0.0" in s


def test_summary_with_all_diff_types():
    r = CompatReport(
        is_compatible=False,
        bundled_version="1.0.0",
        remote_version="1.1.0",
        added_endpoints=["GET /new-endpoint"],
        removed_endpoints=["DELETE /old-endpoint"],
        changed_endpoints=["GET /changed"],
        schema_diffs=["+ schema/Tag.color  (new property)"],
        param_diffs=["~ GET /tags ?limit  (became required)"],
    )
    s = r.summary()
    assert "+ GET /new-endpoint" in s
    assert "- DELETE /old-endpoint" in s
    assert "~ GET /changed" in s
    assert "1 endpoint(s) added" in s
    assert "1 endpoint(s) removed" in s
    assert "1 endpoint(s) changed" in s
    assert "1 schema diff(s)" in s
    assert "1 parameter diff(s)" in s
    assert "outdated" in s


@pytest.mark.parametrize(
    "added,removed,changed,expected",
    [
        (["GET /a"], [], [], "1 endpoint(s) added"),
        ([], ["DELETE /b"], [], "1 endpoint(s) removed"),
        ([], [], ["PATCH /c"], "1 endpoint(s) changed"),
        (["GET /a", "POST /b"], [], [], "2 endpoint(s) added"),
    ],
)
def test_summary_partial_diffs(added, removed, changed, expected):
    r = CompatReport(
        is_compatible=False,
        bundled_version="1.0",
        remote_version="1.1",
        added_endpoints=added,
        removed_endpoints=removed,
        changed_endpoints=changed,
    )
    assert expected in r.summary()


def test_summary_schema_and_param_diffs():
    r = CompatReport(
        is_compatible=False,
        bundled_version="1.0",
        remote_version="1.1",
        schema_diffs=[
            "+ schema/Tag.foo  (new required property)",
            "- schema/User.bar  (removed property)",
        ],
        param_diffs=["~ GET /tags ?limit  (became required)"],
    )
    s = r.summary()
    assert "2 schema diff(s)" in s
    assert "1 parameter diff(s)" in s
    assert "outdated" in s


# ---------------------------------------------------------------------------
# check_compatibility — validation
# ---------------------------------------------------------------------------


def test_check_compatibility_no_args_raises():
    with pytest.raises(ValueError, match="Provide either"):
        check_compatibility()  # type: ignore[call-overload]


# ---------------------------------------------------------------------------
# check_compatibility — file path
# ---------------------------------------------------------------------------


def test_check_compatibility_identical_specs():
    """Bundled spec vs itself → 100% compatible."""
    report = check_compatibility(remote_spec_path=_bundled_path())
    assert report.is_compatible is True
    assert report.added_endpoints == []
    assert report.removed_endpoints == []
    assert report.changed_endpoints == []
    assert report.bundled_version == report.remote_version


def test_check_compatibility_added_endpoint(tmp_path):
    """Remote has an extra endpoint → appears in added_endpoints."""
    remote = _bundled_spec()
    remote["paths"]["/brand-new-endpoint"] = {"get": {}}
    f = tmp_path / "remote.json"
    f.write_text(json.dumps(remote))

    report = check_compatibility(remote_spec_path=str(f))
    assert report.is_compatible is False
    assert any("/brand-new-endpoint" in ep for ep in report.added_endpoints)


def test_check_compatibility_removed_endpoint(tmp_path):
    """Remote is missing a bundled endpoint → appears in removed_endpoints."""
    remote = _bundled_spec()
    first_path = next(iter(remote["paths"]))
    del remote["paths"][first_path]
    f = tmp_path / "remote.json"
    f.write_text(json.dumps(remote))

    report = check_compatibility(remote_spec_path=str(f))
    assert report.is_compatible is False
    assert any(first_path in ep for ep in report.removed_endpoints)


def test_check_compatibility_changed_methods(tmp_path):
    """Remote has a different HTTP method set for an existing path."""
    remote = _bundled_spec()
    first_path = next(iter(remote["paths"]))
    # replace with a totally different method set
    remote["paths"][first_path] = {"trace": {}}
    f = tmp_path / "remote.json"
    f.write_text(json.dumps(remote))

    report = check_compatibility(remote_spec_path=str(f))
    assert report.is_compatible is False
    assert any(first_path in ep for ep in report.changed_endpoints)


# ---------------------------------------------------------------------------
# check_compatibility — remote URL (sync httpx.get intercepted by httpx_mock)
# ---------------------------------------------------------------------------


def test_check_compatibility_via_url_json(httpx_mock: HTTPXMock, tmp_path):
    """Direct URL mode fetches spec as JSON."""
    remote = _bundled_spec()
    httpx_mock.add_response(
        url="https://n8n.example.com/openapi.json",
        json=remote,
    )
    report = check_compatibility(
        remote_spec_direct_url="https://n8n.example.com/openapi.json"
    )
    assert report.is_compatible is True


def test_check_compatibility_via_url_yaml_content_type(httpx_mock: HTTPXMock):
    """Direct URL mode handles YAML content-type response."""
    remote = _bundled_spec()
    httpx_mock.add_response(
        url="https://docs.n8n.io/api/v1/openapi.yml",
        content=yaml.dump(remote).encode(),
        headers={"content-type": "application/yaml"},
    )
    report = check_compatibility(
        remote_spec_direct_url="https://docs.n8n.io/api/v1/openapi.yml"
    )
    assert report.is_compatible is True


# ---------------------------------------------------------------------------
# __main__.main()
# ---------------------------------------------------------------------------


def test_main_file_compatible(capsys):
    sys.argv = ["n8n.check_compat", "--file", _bundled_path()]
    result = main()
    assert result == 0
    assert "No differences" in capsys.readouterr().out


def test_main_file_incompatible(tmp_path, capsys):
    f = tmp_path / "spec.json"
    f.write_text(
        json.dumps({"info": {"version": "99.0.0"}, "paths": {"/foo": {"get": {}}}})
    )
    sys.argv = ["n8n.check_compat", "--file", str(f)]
    result = main()
    assert result == 1


def test_main_exception_returns_1(monkeypatch, capsys):
    def boom(*args, **kwargs):
        raise RuntimeError("connection refused")

    monkeypatch.setattr("n8n.__main__.check_compatibility", boom)
    sys.argv = ["n8n.check_compat", "--file", "/does-not-matter"]
    result = main()
    assert result == 1
    assert "Error" in capsys.readouterr().err


def test_main_url_compatible(httpx_mock: HTTPXMock, capsys):
    remote = _bundled_spec()
    httpx_mock.add_response(
        url="https://docs.n8n.io/api/v1/openapi.yml",
        content=yaml.dump(remote).encode(),
        headers={"content-type": "application/yaml"},
    )
    sys.argv = ["n8n.check_compat", "--url", "https://docs.n8n.io/api/v1/openapi.yml"]
    result = main()
    assert result == 0
    assert "No differences" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# _diff_component_schemas
# ---------------------------------------------------------------------------


def _make_spec(schemas: dict, paths: dict | None = None) -> dict:
    return {
        "info": {"version": "1.0"},
        "components": {"schemas": schemas},
        "paths": paths or {},
    }


def test_diff_schemas_identical():
    spec = _make_spec(
        {"Tag": {"properties": {"name": {"type": "string"}}, "required": ["name"]}}
    )
    assert _diff_component_schemas(spec, spec) == []


def test_diff_schemas_new_schema():
    b = _make_spec({})
    r = _make_spec({"NewModel": {"properties": {"id": {"type": "string"}}}})
    diffs = _diff_component_schemas(b, r)
    assert any("+ schema/NewModel" in d for d in diffs)


def test_diff_schemas_removed_schema():
    b = _make_spec({"OldModel": {"properties": {"id": {"type": "string"}}}})
    r = _make_spec({})
    diffs = _diff_component_schemas(b, r)
    assert any("- schema/OldModel" in d for d in diffs)


def test_diff_schemas_new_property():
    schema = {"properties": {"name": {"type": "string"}}}
    b = _make_spec({"Tag": schema})
    r = _make_spec(
        {
            "Tag": {
                "properties": {"name": {"type": "string"}, "color": {"type": "string"}}
            }
        }
    )
    diffs = _diff_component_schemas(b, r)
    assert any("schema/Tag.color" in d and "new" in d for d in diffs)


def test_diff_schemas_removed_property():
    b = _make_spec(
        {
            "Tag": {
                "properties": {"name": {"type": "string"}, "color": {"type": "string"}}
            }
        }
    )
    r = _make_spec({"Tag": {"properties": {"name": {"type": "string"}}}})
    diffs = _diff_component_schemas(b, r)
    assert any("schema/Tag.color" in d and "removed" in d for d in diffs)


def test_diff_schemas_type_change():
    b = _make_spec({"Tag": {"properties": {"id": {"type": "integer"}}}})
    r = _make_spec({"Tag": {"properties": {"id": {"type": "string"}}}})
    diffs = _diff_component_schemas(b, r)
    assert any("schema/Tag.id" in d and "type:" in d for d in diffs)


def test_diff_schemas_became_required():
    b = _make_spec({"Tag": {"properties": {"name": {"type": "string"}}}})
    r = _make_spec(
        {"Tag": {"properties": {"name": {"type": "string"}}, "required": ["name"]}}
    )
    diffs = _diff_component_schemas(b, r)
    assert any("schema/Tag.name" in d and "required" in d for d in diffs)


def test_diff_schemas_became_optional():
    b = _make_spec(
        {"Tag": {"properties": {"name": {"type": "string"}}, "required": ["name"]}}
    )
    r = _make_spec({"Tag": {"properties": {"name": {"type": "string"}}}})
    diffs = _diff_component_schemas(b, r)
    assert any("schema/Tag.name" in d and "optional" in d for d in diffs)


def test_diff_schemas_ref_type():
    b = _make_spec(
        {"Wf": {"properties": {"tag": {"$ref": "#/components/schemas/Tag"}}}}
    )
    r = _make_spec({"Wf": {"properties": {"tag": {"type": "string"}}}})
    diffs = _diff_component_schemas(b, r)
    assert any("schema/Wf.tag" in d and "type:" in d for d in diffs)


# ---------------------------------------------------------------------------
# _diff_operation_params
# ---------------------------------------------------------------------------


def _make_paths_spec(paths: dict) -> dict:
    return {"info": {"version": "1.0"}, "paths": paths}


def test_diff_params_identical():
    paths = {
        "/tags": {
            "get": {
                "parameters": [
                    {"name": "limit", "required": False, "schema": {"type": "integer"}}
                ]
            }
        }
    }
    spec = _make_paths_spec(paths)
    assert _diff_operation_params(spec, spec) == []


def test_diff_params_new_param():
    b = _make_paths_spec({"/tags": {"get": {"parameters": []}}})
    r = _make_paths_spec(
        {
            "/tags": {
                "get": {
                    "parameters": [
                        {
                            "name": "cursor",
                            "required": False,
                            "schema": {"type": "string"},
                        }
                    ]
                }
            }
        }
    )
    diffs = _diff_operation_params(b, r)
    assert any("GET /tags" in d and "cursor" in d and "new" in d for d in diffs)


def test_diff_params_removed_param():
    b = _make_paths_spec(
        {
            "/tags": {
                "get": {
                    "parameters": [
                        {
                            "name": "limit",
                            "required": False,
                            "schema": {"type": "integer"},
                        }
                    ]
                }
            }
        }
    )
    r = _make_paths_spec({"/tags": {"get": {"parameters": []}}})
    diffs = _diff_operation_params(b, r)
    assert any("GET /tags" in d and "limit" in d and "removed" in d for d in diffs)


def test_diff_params_became_required():
    b = _make_paths_spec(
        {
            "/tags": {
                "get": {
                    "parameters": [
                        {
                            "name": "limit",
                            "required": False,
                            "schema": {"type": "integer"},
                        }
                    ]
                }
            }
        }
    )
    r = _make_paths_spec(
        {
            "/tags": {
                "get": {
                    "parameters": [
                        {
                            "name": "limit",
                            "required": True,
                            "schema": {"type": "integer"},
                        }
                    ]
                }
            }
        }
    )
    diffs = _diff_operation_params(b, r)
    assert any("GET /tags" in d and "limit" in d and "required" in d for d in diffs)


def test_diff_params_path_level_params():
    """Path-level parameters are inherited by all operations."""
    paths = {
        "/tags/{id}": {
            "parameters": [
                {"name": "id", "required": True, "schema": {"type": "string"}}
            ],
            "get": {"parameters": []},
        }
    }
    b = _make_paths_spec(paths)
    r = _make_paths_spec(paths)
    assert _diff_operation_params(b, r) == []


# ---------------------------------------------------------------------------
# check_compatibility — schema + param integration
# ---------------------------------------------------------------------------


def test_check_compatibility_schema_diff(tmp_path):
    """Adding a required property to a component schema is flagged."""
    remote = _bundled_spec()
    first_schema = next(iter(remote.get("components", {}).get("schemas", {})))
    remote["components"]["schemas"][first_schema].setdefault("properties", {})[
        "_e2e_new_field"
    ] = {"type": "string"}
    f = tmp_path / "remote.json"
    f.write_text(json.dumps(remote))

    report = check_compatibility(remote_spec_path=str(f))
    assert report.is_compatible is False
    assert any("_e2e_new_field" in d for d in report.schema_diffs)
