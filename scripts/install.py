#!/usr/bin/env python3
"""Install one governance skill into explicitly selected Agent skill roots."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path


REPOSITORY = Path(__file__).resolve().parents[1]
SOURCE = REPOSITORY / "skills" / "project-governance"
TOOL_DIRECTORIES = {"codex": ".codex", "claude": ".claude", "zcode": ".zcode", "dsh": ".dsh"}


def skill_root(tool: str, home: Path, isolated: bool) -> Path:
    variable = {"codex": "CODEX_HOME", "dsh": "DSH_HOME"}.get(tool)
    if not isolated and variable and os.environ.get(variable):
        return Path(os.environ[variable]).expanduser().resolve() / "skills"
    return home / TOOL_DIRECTORIES[tool] / "skills"


def same_copy(destination: Path) -> bool:
    def contents(root: Path) -> dict[str, bytes]:
        return {
            str(path.relative_to(root)): path.read_bytes()
            for path in root.rglob("*")
            if path.is_file() and "__pycache__" not in path.parts and path.name != ".DS_Store"
        }
    return contents(destination) == contents(SOURCE)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools", nargs="+", choices=TOOL_DIRECTORIES, required=True)
    parser.add_argument("--home", type=Path, help="Isolated home for installation or testing")
    parser.add_argument("--copy", action="store_true", help="Copy instead of linking (never overwrite changed copies)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--adopt-link-from", type=Path, help="Replace only symlinks resolving to this old skill")
    options = parser.parse_args()
    home = (options.home or Path.home()).expanduser().resolve()
    old_source = options.adopt_link_from.expanduser().resolve() if options.adopt_link_from else None
    if not (SOURCE / "SKILL.md").is_file():
        parser.error("Repository skill source is missing")

    plans: list[tuple[str, Path, str]] = []
    conflicts: list[Path] = []
    for tool in dict.fromkeys(options.tools):
        target = skill_root(tool, home, options.home is not None) / "project-governance"
        if target.is_symlink():
            if target.resolve() == SOURCE:
                action = "current-link"
            elif old_source is not None and target.resolve() == old_source:
                action = "replace-old-link"
            else:
                conflicts.append(target)
                continue
        elif target.exists():
            if target.is_dir() and same_copy(target):
                action = "current-copy"
            else:
                conflicts.append(target)
                continue
        else:
            action = "install-copy" if options.copy else "install-link"
        plans.append((tool, target, action))

    if conflicts:
        for target in conflicts:
            print(f"CONFLICT {target}: existing skill retained; compare it before migration", file=sys.stderr)
        return 1

    for tool, target, action in plans:
        print(f"{tool}: {action} -> {target}")
        if options.dry_run or action.startswith("current-"):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if action == "replace-old-link":
            target.unlink()
        if options.copy:
            shutil.copytree(SOURCE, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
        else:
            target.symlink_to(SOURCE, target_is_directory=True)
    print("DRY_RUN: no changes" if options.dry_run else "Installed skill entrypoints; no Agent or task was started")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
