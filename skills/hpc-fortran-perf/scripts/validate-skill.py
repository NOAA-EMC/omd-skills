#!/usr/bin/env python3
"""CI lint & structural validator for skills/hpc-fortran-perf."""

from __future__ import annotations

import re
import sys
from pathlib import Path

REQUIRED_PATTERN_SECTIONS = [
    "## When to apply",
    "## Why this is slow",
    "## The fix",
    "## Verification",
    "## Presenting this to the user",
]

INTERNAL_LINK_RE = re.compile(
    r"`((?:triggers|guidelines|library|references|patterns)/[a-z0-9_-]+\.md)`"
)


def validate(skill_dir: Path) -> list[str]:
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.exists():
        return [f"Missing SKILL.md at {skill_md}"]

    # 1. Check YAML frontmatter in SKILL.md
    skill_text = skill_md.read_text(encoding="utf-8")
    if not skill_text.startswith("---\n"):
        errors.append("SKILL.md missing YAML frontmatter")
    else:
        fm = skill_text.split("---\n", 2)[1]
        if "name:" not in fm or "description:" not in fm:
            errors.append("SKILL.md frontmatter must include 'name' and 'description'")

    # 2. Check all markdown files
    md_files = sorted(skill_dir.rglob("*.md"))
    for md in md_files:
        rel = md.relative_to(skill_dir)
        text = md.read_text(encoding="utf-8")

        # Balanced code fences
        if text.count("```") % 2 != 0:
            errors.append(f"{rel}: unbalanced ``` code fences")

        # No accidental citation artifacts
        if "[cite:" in text:
            errors.append(f"{rel}: contains forbidden [cite:...] marker")

        # No collapsed bash continuations (triple spaces before --flag)
        for lineno, line in enumerate(text.splitlines(), 1):
            if "   --" in line:
                errors.append(f"{rel}:{lineno}: collapsed bash continuation ('   --')")

        # Internal relative links exist
        for target_rel in INTERNAL_LINK_RE.findall(text):
            if not (skill_dir / target_rel).exists():
                errors.append(f"{rel}: broken internal link `{target_rel}`")

    # 3. Check 5-section anatomy on every pattern file
    for pfile in sorted((skill_dir / "patterns").glob("*.md")):
        rel = pfile.relative_to(skill_dir)
        ptext = pfile.read_text(encoding="utf-8")
        positions = [ptext.find(sec) for sec in REQUIRED_PATTERN_SECTIONS]
        if any(pos == -1 for pos in positions):
            missing = [
                sec for sec, pos in zip(REQUIRED_PATTERN_SECTIONS, positions) if pos == -1
            ]
            errors.append(f"{rel}: missing required sections {missing}")
        elif positions != sorted(positions):
            errors.append(f"{rel}: required sections are out of order")

    return errors


def main() -> int:
    skill_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    errors = validate(skill_dir)
    if errors:
        print(f"FAILED ({len(errors)} issue(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    md_count = len(list(skill_dir.rglob("*.md")))
    pat_count = len(list((skill_dir / "patterns").glob("*.md")))
    print(f"OK: validated {md_count} markdown files ({pat_count} patterns) in {skill_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
