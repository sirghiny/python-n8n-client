# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-03-28

### Added

- `AsyncN8nClient` and `N8nClient` (sync wrapper) for the n8n REST API.
- Full coverage of all 59 endpoints across 10 resource groups: audit, credentials,
  data tables, executions, projects, source control, tags, users, variables, workflows.
- Pydantic v2 models for all request/response types with camelCase aliasing.
- Cursor-based auto-pagination via `list_all()` on every list resource.
- Typed exception hierarchy mapping HTTP status codes.
- `WorkflowBuilder` fluent API for constructing workflow graphs.
- Schema drift detection via `check_compatibility()` and `python -m n8n` CLI.
- `py.typed` marker for PEP 561 compliance.

[Unreleased]: https://github.com/sirghiny/python-n8n/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/sirghiny/python-n8n/releases/tag/v0.1.0
