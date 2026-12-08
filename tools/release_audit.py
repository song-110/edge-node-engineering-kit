from __future__ import annotations

import argparse
import re
from pathlib import Path


ALLOWED_ROOT_ENTRIES = {
    ".editorconfig",
    ".gitattributes",
    ".gitignore",
    "changelog.md",
    "contributing.md",
    "makefile",
    "pyproject.toml",
    "readme.md",
    "security.md",
    ".github",
    "docs",
    "examples",
    "include",
    "schemas",
    "src",
    "templates",
    "tests",
    "tools",
}
FORBIDDEN_SUFFIXES = {
    ".7z",
    ".bin",
    ".docx",
    ".img",
    ".log",
    ".model",
    ".onnx",
    ".pdf",
    ".pkl",
    ".pt",
    ".zip",
}
SKIPPED_COMPONENTS = {".git", "__pycache__", ".pytest_cache", ".venv"}
MAX_FILE_BYTES = 5 * 1024 * 1024
SECRET_PATTERNS = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "user home path": re.compile(r"[A-Za-z]:\\Users\\[^\\\r\n]+"),
}


def audit(root: Path) -> list[str]:
    issues: list[str] = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if SKIPPED_COMPONENTS & set(relative.parts) or not path.is_file():
            continue

        root_entry = relative.parts[0].lower()
        if root_entry not in ALLOWED_ROOT_ENTRIES:
            issues.append(
                f"{relative}: unexpected top-level entry {relative.parts[0]}"
            )
            continue

        if path.suffix.lower() in FORBIDDEN_SUFFIXES:
            issues.append(
                f"{relative}: forbidden file type {path.suffix.lower()}"
            )
            continue

        size = path.stat().st_size
        if size > MAX_FILE_BYTES:
            issues.append(
                f"{relative}: {size} bytes exceeds {MAX_FILE_BYTES} byte limit"
            )

        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            issues.append(f"{relative}: non-text file in release tree")
            continue
        except OSError as exc:
            issues.append(f"{relative}: cannot read file: {exc}")
            continue

        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                issues.append(f"{relative}: possible {label}")

    return issues


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit a sanitized EdgeKit release tree."
    )
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        print(f"ERROR {root}: root must be a directory")
        return 2

    issues = audit(root)
    if issues:
        for issue in issues:
            print(f"ERROR {issue}")
        print(f"\nRelease audit failed with {len(issues)} issue(s).")
        return 1

    print(f"Release audit passed for {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
