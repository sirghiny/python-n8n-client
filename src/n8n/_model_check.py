"""SDK coverage checker — validates Python models and resources against an OpenAPI spec.

This module answers the question: "Is our SDK a 1:1 mapping of the API?"

Two checks are performed:

1. **Schema coverage**: every ``components/schemas`` entry in the spec should have a
   matching Pydantic model in ``n8n.models``, and all required fields should be present.

2. **Endpoint coverage**: every ``(HTTP_METHOD, path)`` pair in the spec should be
   handled by a method on the corresponding resource class.

Known limitations
-----------------
- ``allOf`` with ``$ref`` chains are resolved one level only.
- Enum schemas are matched by class name only; enum values are not compared.
- Schema names that intentionally differ from their class names (e.g. the ``audit``
  schema → ``AuditReport`` class) appear as expected false positives.
- Complex path patterns (e.g. ``/executions/stop``) are skipped rather than guessed.
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel
from pydantic.alias_generators import to_camel

import n8n.models as _models_pkg

# ---------------------------------------------------------------------------
# Static mapping: first URL path segment → AsyncN8nClient attribute name
# ---------------------------------------------------------------------------

_PATH_TO_RESOURCE: dict[str, str] = {
    "audit": "audit",
    "credentials": "credentials",
    "data-tables": "data_tables",
    "executions": "executions",
    "projects": "projects",
    "source-control": "source_control",
    "tags": "tags",
    "users": "users",
    "variables": "variables",
    "workflows": "workflows",
}

_HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}

# Spec schema names that intentionally map to a differently-named Python class.
# Extend this when a schema's class name deviates from the camelCase→PascalCase convention.
_SCHEMA_CLASS_ALIASES: dict[str, str] = {
    "Audit": "AuditReport",
    "audit": "AuditReport",
    "create-credential-response": "CredentialResponse",
    "update-credential-request": "CredentialUpdate",
    "Pull": "PullRequest",
    "pull": "PullRequest",
}

# Explicit method-name overrides for endpoints whose names cannot be derived from
# the path pattern by the general algorithm.  Key: (HTTP_METHOD_UPPER, path).
_ENDPOINT_METHOD_OVERRIDES: dict[tuple[str, str], list[str]] = {
    ("DELETE", "/projects/{projectId}/users/{userId}"): ["remove_user"],
    ("PATCH", "/projects/{projectId}/users/{userId}"): ["change_user_role"],
    ("POST", "/data-tables/{dataTableId}/rows/upsert"): ["upsert_row"],
}

# Spec schemas that are intentionally NOT represented as standalone Pydantic classes
# because they are handled by generic constructs (e.g. PaginatedList[T]) or are
# internal implementation details not exposed by the SDK.
_SCHEMA_SKIP: frozenset[str] = frozenset(
    {
        # Paginated list wrappers — represented by PaginatedList[T]
        "credentialList",
        "credentialType",
        "CredentialType",
        "dataTableList",
        "dataTableRowList",
        "executionList",
        "ExecutionList",
        "projectList",
        "projectMemberList",
        "tagList",
        "userList",
        "UserList",
        "variableList",
        "workflowList",
        "WorkflowList",
        # Simple tag/id-only response wrappers
        "tagIds",
        "workflowTags",
        "executionTags",
        # Generic error and role schemas not exposed as SDK types
        "error",
        "Error",
        "role",
        "Role",
        # Variable creation schema with a dot (variable.create) — handled by VariableCreate
        "variable.create",
    }
)


# ---------------------------------------------------------------------------
# Helper: schema name → Python class name
# ---------------------------------------------------------------------------


def _schema_to_class_name(schema_name: str) -> str:
    """Convert an OpenAPI schema name to the expected Python class name.

    Checks ``_SCHEMA_CLASS_ALIASES`` first, then converts camelCase
    (``tag`` → ``Tag``) or kebab-case (``create-credential-response`` →
    ``CreateCredentialResponse``) automatically.
    """
    if schema_name in _SCHEMA_CLASS_ALIASES:
        return _SCHEMA_CLASS_ALIASES[schema_name]
    if "-" in schema_name:
        return "".join(w.capitalize() for w in schema_name.split("-"))
    return schema_name[0].upper() + schema_name[1:]


# ---------------------------------------------------------------------------
# Helper: discover all Pydantic model classes in n8n.models.*
# ---------------------------------------------------------------------------


def _discover_models() -> dict[str, type[BaseModel]]:
    """Walk ``n8n.models`` submodules and return ``{ClassName: class}``."""
    result: dict[str, type[BaseModel]] = {}
    for mod_info in pkgutil.iter_modules(_models_pkg.__path__):
        module = importlib.import_module(f"n8n.models.{mod_info.name}")
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(obj, BaseModel)
                and obj is not BaseModel
                and obj.__module__ == module.__name__
            ):
                result[name] = obj
    return result


# ---------------------------------------------------------------------------
# Helper: discover all resource classes in n8n.resources.*
# ---------------------------------------------------------------------------


def _discover_resources() -> dict[str, type]:
    """Return ``{attr_name: resource_class}`` matching ``_PATH_TO_RESOURCE`` values."""
    import n8n.resources as _resources_pkg

    attr_to_class: dict[str, type] = {}
    for mod_info in pkgutil.iter_modules(_resources_pkg.__path__):
        module = importlib.import_module(f"n8n.resources.{mod_info.name}")
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if obj.__module__ != module.__name__:
                continue
            # Map the module name (e.g. "tags") → the class if it's a resource
            if mod_info.name in _PATH_TO_RESOURCE.values():
                attr_to_class[mod_info.name] = obj
                break
    return attr_to_class


# ---------------------------------------------------------------------------
# Helper: flatten allOf / properties from a spec schema
# ---------------------------------------------------------------------------


def _flatten_schema_props(
    schema: dict[str, Any],
    all_schemas: dict[str, Any],
) -> tuple[dict[str, Any], set[str]]:
    """Return ``(properties, required_set)`` after resolving one level of allOf/$ref."""
    props: dict[str, Any] = {}
    required: set[str] = set(schema.get("required", []))

    # Direct properties
    props.update(schema.get("properties", {}))

    # allOf: merge each element
    for sub in schema.get("allOf", []):
        if "$ref" in sub:
            ref_name = sub["$ref"].rsplit("/", 1)[-1]
            ref_schema = all_schemas.get(ref_name, {})
            sub_props, sub_req = _flatten_schema_props(ref_schema, all_schemas)
            props.update(sub_props)
            required |= sub_req
        else:
            sub_props, sub_req = _flatten_schema_props(sub, all_schemas)
            props.update(sub_props)
            required |= sub_req

    return props, required


# ---------------------------------------------------------------------------
# Helper: get model field aliases (camelCase keys the API sees)
# ---------------------------------------------------------------------------


def _model_aliases(model: type[BaseModel]) -> set[str]:
    """Return the set of camelCase aliases the model exposes."""
    aliases: set[str] = set()
    for fname in model.model_fields:
        aliases.add(to_camel(fname))
    return aliases


# ---------------------------------------------------------------------------
# Helper: derive expected resource method name from HTTP verb + path segments
# ---------------------------------------------------------------------------


def _candidate_methods(http_method: str, remaining: list[str]) -> list[str] | None:
    """Return candidate Python method names for a given HTTP verb + path pattern.

    Returns a list of names to check (any match counts as covered), or ``None``
    if the pattern is too complex to classify automatically.

    ``remaining`` is the list of path segments *after* the base resource name,
    e.g. for ``/workflows/{id}/activate`` it would be ``["{id}", "activate"]``.
    """
    m = http_method.upper()
    params = [s for s in remaining if s.startswith("{")]
    non_params = [s for s in remaining if not s.startswith("{")]

    if not remaining:
        if m == "GET":
            return ["list"]
        if m == "POST":
            # Some resources use a verb other than "create" (e.g. AuditResource.generate)
            return ["create", "generate", "add", "insert", "run"]
        return None

    if len(remaining) == 1 and params:
        # /{id}
        if m == "GET":
            return ["get"]
        if m in ("PUT", "PATCH"):
            return ["update"]
        if m == "DELETE":
            return ["delete"]
        return None

    if non_params:
        action = non_params[-1].replace("-", "_")
        if m == "GET":
            # e.g. GET /{id}/rows → list_rows or get_rows; GET /{id}/users → list_users
            return [f"list_{action}", f"get_{action}", action]
        if m == "POST":
            # e.g. POST /{id}/rows → insert_rows or rows; POST /{id}/users → add_users
            return [
                action,
                f"insert_{action}",
                f"add_{action}",
                f"upsert_{action}",
                f"create_{action}",
            ]
        if m in ("PUT", "PATCH"):
            # e.g. PUT /{id}/transfer → transfer or update_transfer
            return [action, f"update_{action}", f"change_{action}"]
        if m == "DELETE":
            # e.g. DELETE /{id}/rows/delete → delete_rows; DELETE /{id}/users/{uid} → remove_user
            return [f"delete_{action}", action, f"remove_{action}"]

    return None  # too complex


# ---------------------------------------------------------------------------
# Report dataclass
# ---------------------------------------------------------------------------


@dataclass
class CoverageReport:
    """Results of running the SDK coverage check."""

    missing_models: list[str] = field(default_factory=list)
    """Spec schema names that have no corresponding Pydantic model."""

    missing_required_fields: list[str] = field(default_factory=list)
    """Required spec fields absent from the matching model. Format: ``SchemaName.fieldName``."""

    missing_optional_fields: list[str] = field(default_factory=list)
    """Optional spec fields absent from the matching model (informational only)."""

    uncovered_endpoints: list[str] = field(default_factory=list)
    """Spec endpoints with no matching resource method. Format: ``METHOD /path``."""

    skipped_endpoints: list[str] = field(default_factory=list)
    """Endpoints skipped because the path pattern is too complex to classify automatically."""

    @property
    def is_complete(self) -> bool:
        """True if there are no missing models, required fields, or uncovered endpoints."""
        return not (
            self.missing_models
            or self.missing_required_fields
            or self.uncovered_endpoints
        )

    def summary(self) -> str:
        """Return a human-readable summary of the coverage report."""
        lines = [
            "",
            "SDK Coverage Report",
            "===================",
            "",
        ]

        if self.missing_models:
            lines.append(f"Missing models ({len(self.missing_models)}):")
            for name in self.missing_models:
                lines.append(f"  - {name}")
            lines.append("")

        if self.missing_required_fields:
            lines.append(
                f"Missing required fields ({len(self.missing_required_fields)}):"
            )
            for f in self.missing_required_fields:
                lines.append(f"  - {f}")
            lines.append("")

        if self.missing_optional_fields:
            lines.append(
                f"Missing optional fields ({len(self.missing_optional_fields)}) [informational]:"
            )
            for f in self.missing_optional_fields:
                lines.append(f"  - {f}")
            lines.append("")

        if self.uncovered_endpoints:
            lines.append(f"Uncovered endpoints ({len(self.uncovered_endpoints)}):")
            for ep in self.uncovered_endpoints:
                lines.append(f"  - {ep}")
            lines.append("")

        if self.skipped_endpoints:
            lines.append(
                f"Skipped (complex path, manual review needed) ({len(self.skipped_endpoints)}):"
            )
            for ep in self.skipped_endpoints:
                lines.append(f"  - {ep}")
            lines.append("")

        if self.is_complete:
            lines.append(
                "Result: SDK appears complete — all schemas and endpoints are covered."
            )
        else:
            parts: list[str] = []
            if self.missing_models:
                parts.append(f"{len(self.missing_models)} missing model(s)")
            if self.missing_required_fields:
                parts.append(
                    f"{len(self.missing_required_fields)} missing required field(s)"
                )
            if self.uncovered_endpoints:
                parts.append(f"{len(self.uncovered_endpoints)} uncovered endpoint(s)")
            lines.append(f"Result: SDK may be incomplete — {', '.join(parts)}.")

        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main entry points
# ---------------------------------------------------------------------------


def check_schema_coverage(
    spec: dict[str, Any],
) -> tuple[list[str], list[str], list[str]]:
    """Check Pydantic model coverage against spec schemas.

    Returns ``(missing_models, missing_required_fields, missing_optional_fields)``.
    """
    all_schemas: dict[str, Any] = spec.get("components", {}).get("schemas", {})
    models = _discover_models()

    missing_models: list[str] = []
    missing_required: list[str] = []
    missing_optional: list[str] = []

    for schema_name, schema in all_schemas.items():
        if schema_name in _SCHEMA_SKIP:
            continue
        class_name = _schema_to_class_name(schema_name)
        model = models.get(class_name)
        if model is None:
            missing_models.append(schema_name)
            continue

        props, required_set = _flatten_schema_props(schema, all_schemas)
        aliases = _model_aliases(model)

        for prop_name in required_set:
            if prop_name not in aliases:
                missing_required.append(f"{class_name}.{prop_name}")

        for prop_name in props:
            if prop_name not in required_set and prop_name not in aliases:
                missing_optional.append(f"{class_name}.{prop_name}")

    return sorted(missing_models), sorted(missing_required), sorted(missing_optional)


def check_endpoint_coverage(spec: dict[str, Any]) -> tuple[list[str], list[str]]:
    """Check resource method coverage against spec endpoints.

    Returns ``(uncovered_endpoints, skipped_endpoints)``.
    """
    resources = _discover_resources()

    # Build {attr_name: set_of_method_names}
    resource_methods: dict[str, set[str]] = {}
    for attr_name, cls in resources.items():
        resource_methods[attr_name] = {
            name for name, _ in inspect.getmembers(cls, predicate=inspect.isfunction)
        }

    uncovered: list[str] = []
    skipped: list[str] = []

    for path, path_item in spec.get("paths", {}).items():
        if not isinstance(path_item, dict):
            continue

        # Split path into segments, drop empty strings
        segments = [s for s in path.lstrip("/").split("/") if s]
        if not segments:
            continue

        base = segments[0]
        maybe_attr = _PATH_TO_RESOURCE.get(base)
        if maybe_attr is None:
            skipped.append(f"(unknown resource) {path}")
            continue
        attr_name = maybe_attr

        remaining = segments[1:]

        for http_method, operation in path_item.items():
            if http_method not in _HTTP_METHODS or not isinstance(operation, dict):
                continue

            m_upper = http_method.upper()
            label = f"{m_upper} {path}"
            override = _ENDPOINT_METHOD_OVERRIDES.get((m_upper, path))
            candidates = (
                override
                if override is not None
                else _candidate_methods(http_method, remaining)
            )

            if candidates is None:
                skipped.append(label)
                continue

            known_methods = resource_methods.get(attr_name, set())
            if not any(c in known_methods for c in candidates):
                uncovered.append(
                    f"{label}  (tried: {', '.join(repr(c) for c in candidates)})"
                )

    return sorted(uncovered), sorted(skipped)


def check_coverage(spec: dict[str, Any]) -> CoverageReport:
    """Run both schema and endpoint coverage checks against ``spec``.

    Args:
        spec: A parsed OpenAPI spec dict (from ``_load_bundled_spec()`` or similar).

    Returns:
        A :class:`CoverageReport` describing what is missing or uncovered.
    """
    missing_models, missing_required, missing_optional = check_schema_coverage(spec)
    uncovered, skipped = check_endpoint_coverage(spec)
    return CoverageReport(
        missing_models=missing_models,
        missing_required_fields=missing_required,
        missing_optional_fields=missing_optional,
        uncovered_endpoints=uncovered,
        skipped_endpoints=skipped,
    )
