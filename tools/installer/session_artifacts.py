"""Create a numbered OMD workflow folder without requiring an install record."""

import argparse
import re
import sys
from pathlib import Path

_NUMBERED = re.compile(r"^(\d{3,})-")


def allocate_session(project, name):
    project = Path(project).expanduser().resolve(strict=True)
    if not project.is_dir():
        raise ValueError("Project must be a directory.")
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:48].rstrip("-")
    if not slug:
        raise ValueError("Session name must contain an ASCII letter or digit.")
    root = project
    for segment in (".omd", "sessions"):
        root = root / segment
        if root.is_symlink():
            raise ValueError("Session storage cannot be a symlink.")
        root.mkdir(exist_ok=True)

    def occupied_numbers():
        return {int(match[1]) for item in root.iterdir() if (match := _NUMBERED.match(item.name))}

    number = max(occupied_numbers(), default=0) + 1
    while True:
        claim = root / f".allocate-{number:03d}"
        try:
            claim.mkdir()
        except FileExistsError:
            number += 1
            continue
        try:
            if number not in occupied_numbers():
                folder = root / f"{number:03d}-{slug}"
                folder.mkdir()
                return folder
        finally:
            claim.rmdir()
        number += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="Short session name")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        folder = allocate_session(args.project, args.name)
        for filename, content in {
            "spec.md": (
                "# Scope and acceptance\n\n"
                "Record workload, behaviors to preserve, and measurable criteria with SC-001 IDs.\n"
            ),
            "plan.md": "# Plan\n\nRecord the workload, stage order, rationale, acceptance checks, and review cadence.\n",
            "research.md": "# Research\n\nRecord workload and evidence, then document each decision, rationale, alternatives, and open questions. For a kernel port, finish with dependencies and the recommended queue before drafting the plan.\n",
            "quickstart.md": "# Quickstart\n\nRecord inputs, prerequisites, and how to reproduce baseline and verification runs.\n",
        }.items():
            (folder / filename).write_text(content, encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"omd-skills session: {exc}", file=sys.stderr)
        return 1
    print(folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
