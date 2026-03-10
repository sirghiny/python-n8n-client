from __future__ import annotations

import importlib.resources
import json
from dataclasses import dataclass, field
from typing import Any

import httpx
import yaml


def _load_bundled_spec() -> dict[str, Any]:
    """Read the bundled openapi.yml from package data using importlib.resources."""
    ref = importlib.resources.files("n8n").joinpath("openapi.yml")
    with importlib.resources.as_file(ref) as path:
        with open(path) as f:
            result: dict[str, Any] = yaml.safe_load(f)
            return result


def _fetch_spec_from_url(url: str) -> dict[str, Any]:
    """Fetch an OpenAPI spec from a URL (YAML or JSON)."""
    response = httpx.get(url, timeout=30.0)
    response.raise_for_status()
    ct = response.headers.get("content-type", "")
    if "yaml" in ct or url.endswith(".yml") or url.endswith(".yaml"):
        result: dict[str, Any] = yaml.safe_load(response.text)
        return result
    try:
        data: dict[str, Any] = response.json()
        return data
    except Exception:
        fallback: dict[str, Any] = yaml.safe_load(response.text)
        return fallback


def _load_file_spec(path: str) -> dict[str, Any]:
    """Load an OpenAPI spec from a local file (YAML or JSON)."""
    with open(path) as f:
        content = f.read()
    try:
        data: dict[str, Any] = json.loads(content)
        return data
    except json.JSONDecodeError:
        result: dict[str, Any] = yaml.safe_load(content)
        return result


_HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}


def _extract_endpoints(spec: dict[str, Any]) -> dict[str, set[str]]:
    """Return {path: {method, ...}} for every path in the spec."""
    result: dict[str, set[str]] = {}
    for path, methods in spec.get("paths", {}).items():
        if isinstance(methods, dict):
            result[path] = {m.upper() for m in methods if m.lower() in _HTTP_METHODS}
    return result


def _prop_type(prop_schema: dict[str, Any]) -> str:
    """Return a concise type string for a property schema."""
    if "$ref" in prop_schema:
        ref: str = prop_schema["$ref"].rsplit("/", 1)[-1]
        return ref
    t: str = prop_schema.get("type", "")
    fmt: str = prop_schema.get("format", "")
    return f"{t}({fmt})" if fmt else t


def _extract_schema_props(schema: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return {prop_name: {type, required}} for a single component schema."""
    required = set(schema.get("required", []))
    return {
        name: {"type": _prop_type(ps), "required": name in required}
        for name, ps in schema.get("properties", {}).items()
        if isinstance(ps, dict)
    }


def _diff_component_schemas(
    bundled: dict[str, Any],
    remote: dict[str, Any],
) -> list[str]:
    """Compare components/schemas between two specs; return diff lines."""
    b_schemas: dict[str, Any] = bundled.get("components", {}).get("schemas", {})
    r_schemas: dict[str, Any] = remote.get("components", {}).get("schemas", {})
    diffs: list[str] = []

    for name in sorted(set(r_schemas) - set(b_schemas)):
        diffs.append(f"+ schema/{name}  (new component schema)")
    for name in sorted(set(b_schemas) - set(r_schemas)):
        diffs.append(f"- schema/{name}  (removed component schema)")

    for name in sorted(set(b_schemas) & set(r_schemas)):
        b_props = _extract_schema_props(b_schemas[name])
        r_props = _extract_schema_props(r_schemas[name])
        prefix = f"schema/{name}"

        for prop in sorted(set(r_props) - set(b_props)):
            req = " required" if r_props[prop]["required"] else ""
            diffs.append(f"+ {prefix}.{prop}  (new{req} property)")
        for prop in sorted(set(b_props) - set(r_props)):
            diffs.append(f"- {prefix}.{prop}  (removed property)")
        for prop in sorted(set(b_props) & set(r_props)):
            b, r = b_props[prop], r_props[prop]
            if b["type"] != r["type"] and r["type"]:
                diffs.append(
                    f"~ {prefix}.{prop}  (type: {b['type']!r} → {r['type']!r})"
                )
            if not b["required"] and r["required"]:
                diffs.append(f"~ {prefix}.{prop}  (became required)")
            elif b["required"] and not r["required"]:
                diffs.append(f"~ {prefix}.{prop}  (became optional)")

    return diffs


def _extract_operation_params(
    paths: dict[str, Any],
) -> dict[tuple[str, str], dict[str, dict[str, Any]]]:
    """Return {(path, METHOD): {param_name: {required, type}}} for every operation."""
    result: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        # Path-level parameters apply to all methods
        path_params = {
            p["name"]: p
            for p in path_item.get("parameters", [])
            if isinstance(p, dict) and "name" in p
        }
        for method, operation in path_item.items():
            if method not in _HTTP_METHODS or not isinstance(operation, dict):
                continue
            params = dict(path_params)
            for p in operation.get("parameters", []):
                if isinstance(p, dict) and "name" in p:
                    params[p["name"]] = p
            result[(path, method.upper())] = {
                name: {
                    "required": p.get("required", False),
                    "type": _prop_type(p.get("schema", {})),
                }
                for name, p in params.items()
            }
    return result


def _diff_operation_params(
    bundled: dict[str, Any],
    remote: dict[str, Any],
) -> list[str]:
    """Compare per-operation parameters between two specs; return diff lines."""
    b_ops = _extract_operation_params(bundled.get("paths", {}))
    r_ops = _extract_operation_params(remote.get("paths", {}))
    diffs: list[str] = []

    for key in sorted(set(b_ops) & set(r_ops)):
        path, method = key
        b_params, r_params = b_ops[key], r_ops[key]
        label = f"{method} {path}"

        for name in sorted(set(r_params) - set(b_params)):
            req = " required" if r_params[name]["required"] else ""
            diffs.append(f"+ {label} ?{name}  (new{req} parameter)")
        for name in sorted(set(b_params) - set(r_params)):
            diffs.append(f"- {label} ?{name}  (removed parameter)")
        for name in sorted(set(b_params) & set(r_params)):
            b, r = b_params[name], r_params[name]
            if not b["required"] and r["required"]:
                diffs.append(f"~ {label} ?{name}  (became required)")
            elif b["required"] and not r["required"]:
                diffs.append(f"~ {label} ?{name}  (became optional)")
            if b["type"] != r["type"] and r["type"]:
                diffs.append(
                    f"~ {label} ?{name}  (type: {b['type']!r} → {r['type']!r})"
                )

    return diffs


@dataclass
class CompatReport:
    is_compatible: bool
    bundled_version: str
    remote_version: str
    added_endpoints: list[str] = field(default_factory=list)
    removed_endpoints: list[str] = field(default_factory=list)
    changed_endpoints: list[str] = field(default_factory=list)
    schema_diffs: list[str] = field(default_factory=list)
    param_diffs: list[str] = field(default_factory=list)

    def summary(self) -> str:
        lines = [
            "",
            "Compatibility Report",
            "====================",
            f"python-n8n spec version: {self.bundled_version}",
            f"Remote spec version:     {self.remote_version}",
            "",
        ]
        for ep in self.added_endpoints:
            lines.append(f"+ {ep}  (new endpoint — not in SDK)")
        for ep in self.removed_endpoints:
            lines.append(f"- {ep}  (removed from remote — present in SDK)")
        for ep in self.changed_endpoints:
            lines.append(f"~ {ep}  (methods changed)")
        for s in self.schema_diffs:
            lines.append(s)
        for p in self.param_diffs:
            lines.append(p)

        total = sum(
            [
                len(self.added_endpoints),
                len(self.removed_endpoints),
                len(self.changed_endpoints),
                len(self.schema_diffs),
                len(self.param_diffs),
            ]
        )
        if total == 0:
            lines.append("Summary: No differences — SDK is up-to-date.")
        else:
            parts = []
            if self.added_endpoints:
                parts.append(f"{len(self.added_endpoints)} endpoint(s) added")
            if self.removed_endpoints:
                parts.append(f"{len(self.removed_endpoints)} endpoint(s) removed")
            if self.changed_endpoints:
                parts.append(f"{len(self.changed_endpoints)} endpoint(s) changed")
            if self.schema_diffs:
                parts.append(f"{len(self.schema_diffs)} schema diff(s)")
            if self.param_diffs:
                parts.append(f"{len(self.param_diffs)} parameter diff(s)")
            lines.append(f"Summary: {', '.join(parts)} — SDK may be outdated.")
        return "\n".join(lines)


def check_compatibility(
    remote_spec_direct_url: str | None = None,
    remote_spec_path: str | None = None,
) -> CompatReport:
    """Compare the bundled spec against a remote or local spec.

    Provide exactly one of ``remote_spec_direct_url`` or ``remote_spec_path``.
    """
    if remote_spec_direct_url is None and remote_spec_path is None:
        raise ValueError("Provide either remote_spec_direct_url or remote_spec_path.")

    bundled = _load_bundled_spec()
    if remote_spec_path:
        remote = _load_file_spec(remote_spec_path)
    else:
        remote = _fetch_spec_from_url(remote_spec_direct_url)  # type: ignore[arg-type]

    bundled_version: str = bundled.get("info", {}).get("version", "unknown")
    remote_version: str = remote.get("info", {}).get("version", "unknown")

    bundled_eps = _extract_endpoints(bundled)
    remote_eps = _extract_endpoints(remote)

    bundled_keys = set(bundled_eps)
    remote_keys = set(remote_eps)

    added = sorted(
        f"{m} {p}" for p in remote_keys - bundled_keys for m in remote_eps[p]
    )
    removed = sorted(
        f"{m} {p}" for p in bundled_keys - remote_keys for m in bundled_eps[p]
    )
    changed = sorted(
        f"{'/'.join(sorted(remote_eps[p]))} {p}"
        for p in bundled_keys & remote_keys
        if bundled_eps[p] != remote_eps[p]
    )

    schema_diffs = _diff_component_schemas(bundled, remote)
    param_diffs = _diff_operation_params(bundled, remote)

    is_compatible = not (added or removed or changed or schema_diffs or param_diffs)
    return CompatReport(
        is_compatible=is_compatible,
        bundled_version=bundled_version,
        remote_version=remote_version,
        added_endpoints=added,
        removed_endpoints=removed,
        changed_endpoints=changed,
        schema_diffs=schema_diffs,
        param_diffs=param_diffs,
    )
