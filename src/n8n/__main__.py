"""CLI entry point for schema drift detection and SDK coverage checking.

Usage::

    # Compare bundled spec against a remote or local spec (drift detection)
    python -m n8n --url https://my-n8n.example.com/api/openapi.yml
    python -m n8n --file ./latest-openapi.yml

    # Check that all spec schemas and endpoints are covered by the SDK (coverage)
    python -m n8n --coverage
    python -m n8n --coverage --file ./latest-openapi.yml
"""

from __future__ import annotations

import argparse
import sys

from n8n._compat import _load_bundled_spec, _load_file_spec, check_compatibility
from n8n._model_check import check_coverage


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m n8n",
        description=(
            "n8n SDK tooling. "
            "Use --coverage to check SDK completeness, or compare two OpenAPI specs for drift."
        ),
    )
    parser.add_argument(
        "--coverage",
        action="store_true",
        help=(
            "Check whether every schema and endpoint in the spec is covered by "
            "the SDK's Pydantic models and resource methods."
        ),
    )
    spec_group = parser.add_mutually_exclusive_group()
    spec_group.add_argument(
        "--url",
        metavar="URL",
        default="https://docs.n8n.io/api/v1/openapi.yml",
        help=(
            "URL of an OpenAPI spec (YAML or JSON). "
            "Defaults to https://docs.n8n.io/api/v1/openapi.yml. "
            "Used for drift detection (ignored when --coverage checks the bundled spec)."
        ),
    )
    spec_group.add_argument(
        "--file",
        metavar="PATH",
        help=(
            "Path to a local OpenAPI spec file (YAML or JSON). "
            "For --coverage, checks this spec instead of the bundled one."
        ),
    )
    args = parser.parse_args()

    try:
        if args.coverage:
            spec = _load_file_spec(args.file) if args.file else _load_bundled_spec()
            report = check_coverage(spec)
            print(report.summary())
            return 0 if report.is_complete else 1
        else:
            compat = check_compatibility(
                remote_spec_direct_url=args.url if not args.file else None,
                remote_spec_path=args.file,
            )
            print(compat.summary())
            return 0 if compat.is_compatible else 1
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
