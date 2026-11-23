#!/usr/bin/env python3
"""Read-only checks for a state-driven project governance directory."""

from __future__ import annotations

import re
import sys
from pathlib import Path


GOVERNANCE_NAMES = ("PROJECT.md", "REQUIREMENTS.md", "DECISIONS.md", "STATUS.md", "WORKLOG.md", "TASKBOARD.md")

LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
MINUTE_RE = re.compile(r"\b\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}\b")
SECRET_PATTERNS = {
    "private_key": re.compile(r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY"),
    "credential_assignment": re.compile(
        r"(?i)(?:api[_-]?key|token|password|passwd|secret)\s*[:=]\s*[\"']?[^\s\"'${}<]{8,}"
    ),
}


def local_link_target(source: Path, raw: str) -> Path | None:
    target = raw.strip().split("#", 1)[0].strip()
    if not target or target.startswith(("http://", "https://", "mailto:", "#")):
        return None
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1]
    target = target.replace("%20", " ")
    target = re.sub(r":\d+$", "", target)
    path = Path(target)
    return path if path.is_absolute() else (source.parent / path).resolve()


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: check_governance.py <project-root>")
        return 2

    root = Path(sys.argv[1]).expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []

    if not root.is_dir():
        print(f"ERROR project root does not exist: {root}")
        return 2

    nested = root / "00-项目治理"
    root_names = [name for name in GOVERNANCE_NAMES if (root / name).is_file()]
    nested_names = [name for name in GOVERNANCE_NAMES if (nested / name).is_file()]
    base = root if root_names and not nested_names else nested
    if root_names and nested_names:
        errors.append("mixed or duplicate governance layouts: resolve the current source before editing")
    entry = nested / "README.md" if (nested / "README.md").is_file() else base / "README.md"
    required = [root / "AGENTS.md", entry, *(base / name for name in GOVERNANCE_NAMES)]
    files: list[Path] = []
    for path in required:
        if not path.is_file():
            errors.append(f"missing required file: {path.relative_to(root)}")
        else:
            files.append(path)

    # Scan both layouts even when a duplicate is reported; never silently omit files.
    files.extend(path for directory in (root, nested) for name in GOVERNANCE_NAMES if (path := directory / name).is_file())

    for optional in (root / "README.md", root / "CLAUDE.md"):
        if optional.is_file():
            files.append(optional)

    broken: set[tuple[str, str]] = set()
    sensitive: set[tuple[str, str]] = set()
    for path in dict.fromkeys(files):
        text = path.read_text(encoding="utf-8", errors="replace")
        for raw in LINK_RE.findall(text):
            target = local_link_target(path, raw)
            if target is not None and not target.exists():
                broken.add((str(path.relative_to(root)), raw))
        for label, pattern in SECRET_PATTERNS.items():
            if pattern.search(text):
                sensitive.add((str(path.relative_to(root)), label))

    for rel, raw in sorted(broken):
        errors.append(f"broken local link: {rel} -> {raw}")
    for rel, label in sorted(sensitive):
        errors.append(f"possible sensitive value ({label}): {rel}; inspect without printing it")

    status = base / "STATUS.md"
    if status.is_file():
        lines = status.read_text(encoding="utf-8", errors="replace").splitlines()
        if len(lines) > 120:
            warnings.append(f"STATUS.md is long ({len(lines)} lines); consider keeping only current state")

    worklog = base / "WORKLOG.md"
    if worklog.is_file():
        text = worklog.read_text(encoding="utf-8", errors="replace")
        if not MINUTE_RE.search(text):
            warnings.append("WORKLOG.md has no YYYY-MM-DD HH:mm timestamp")

    missing_count = sum(1 for item in errors if item.startswith("missing required file:"))
    print(f"PROJECT {root}")
    print(f"LAYOUT {'root' if base == root else '00-项目治理'}")
    print(f"REQUIRED {len(required) - missing_count}/{len(required)}")
    print(f"ERRORS {len(errors)}")
    for item in errors:
        print(f"ERROR {item}")
    print(f"WARNINGS {len(warnings)}")
    for item in warnings:
        print(f"WARN {item}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
