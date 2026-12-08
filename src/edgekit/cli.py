from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .validation import ValidationIssue, validate_tree


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="edgekit",
        description="Validate EdgeKit node, sensor and interface documents.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate = subparsers.add_parser("validate", help="validate JSON documents")
    validate.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="JSON file or directory containing EdgeKit documents",
    )
    validate.add_argument(
        "--json",
        action="store_true",
        help="write a machine-readable report",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    results: list[tuple[Path, list]] = []
    for raw_path in args.paths:
        path = raw_path.resolve()
        if not path.exists():
            results.append(
                (path, [ValidationIssue("$", "path does not exist")])
            )
            continue
        results.extend(validate_tree(path))

    failed = any(issues for _, issues in results)
    if args.json:
        report = {
            "ok": not failed,
            "documents": [
                {
                    "path": str(path),
                    "ok": not issues,
                    "issues": [
                        {"path": issue.path, "message": issue.message}
                        for issue in issues
                    ],
                }
                for path, issues in results
            ],
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for path, issues in results:
            if issues:
                for issue in issues:
                    print(f"ERROR {path}: {issue.path}: {issue.message}")
            else:
                print(f"OK    {path}")
        valid_count = sum(not issues for _, issues in results)
        print(
            f"\nValidated {len(results)} document(s): "
            f"{valid_count} passed, {len(results) - valid_count} failed."
        )

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
