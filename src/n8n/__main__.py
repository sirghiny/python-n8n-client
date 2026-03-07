"""CLI entry point for schema drift detection.

Usage::

    python -m n8n.check_compat --url https://my-n8n.example.com
    python -m n8n.check_compat --file ./latest-openapi.yml
"""

from __future__ import annotations

import argparse
import sys

from n8n._compat import check_compatibility


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m n8n.check_compat",
        description="Compare the bundled n8n OpenAPI spec against a live or local spec.",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--url",
        metavar="URL",
        default="https://docs.n8n.io/api/v1/openapi.yml",
        help=(
            "URL of an OpenAPI spec (YAML or JSON). "
            "Defaults to https://docs.n8n.io/api/v1/openapi.yml."
        ),
    )
    group.add_argument(
        "--file",
        metavar="PATH",
        help="Path to a local OpenAPI spec file (YAML or JSON).",
    )
    args = parser.parse_args()

    try:
        report = check_compatibility(
            remote_spec_direct_url=args.url if not args.file else None,
            remote_spec_path=args.file,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(report.summary())
    return 0 if report.is_compatible else 1


if __name__ == "__main__":
    sys.exit(main())
