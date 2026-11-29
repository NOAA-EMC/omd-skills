#!/usr/bin/env python3
"""Tier 1 deterministic Diataxis freshness, quadrant purity, and writing-craft checker.

Zero external dependencies (Python 3.10+ standard library + git).
Subcommands:
  - init-index : Scan docs/ and generate docs/.diataxis-index.json
  - check      : Validate code_refs git OIDs, quadrant structure, cognitive walkthrough
                 heuristics, and writing quality
  - rebaseline : Update stored git_oid hashes for verified doc pages
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

VALID_QUADRANTS = {"tutorial", "how-to", "reference", "explanation", "index"}

DEFAULT_BANNED_WORDS = [
    "simply",
    "obviously",
    "easily",
    "trivial",
    "trivially",
    "of course",
    "basically",
]

DIR_TO_QUADRANT = {
    "tutorials": "tutorial",
    "tutorial": "tutorial",
    "how-to": "how-to",
    "howto": "how-to",
    "guides": "how-to",
    "reference": "reference",
    "references": "reference",
    "api": "reference",
    "explanation": "explanation",
    "explanations": "explanation",
    "concepts": "explanation",
    "architecture": "explanation",
}

HARDCODED_PATH_PATTERNS = [
    re.compile(r"(?<![<\w])/(scratch\d*|lfs|gpfs|work|glade)/[^\s`\"']+"),
    re.compile(r"(?<![<\w])/(home|Users)/[a-zA-Z0-9._-]+/[^\s`\"']+"),
]

SHELL_FENCE_LANGS = {"bash", "sh", "shell", "zsh", "console"}
OUTPUT_FENCE_LANGS = {"text", "txt", "output", "log", "plaintext", "console"}


@dataclass
class Finding:
    severity: str  # "error" or "warn"
    category: str  # "freshness", "quadrant", "writing", "structure", "walkthrough"
    path: str
    line: int | None
    message: str


def git_blob_oid(path: Path) -> str | None:
    """Return the git blob SHA-1 for an existing file, or None if missing."""
    if not path.is_file():
        return None
    proc = subprocess.run(
        ["git", "hash-object", "--", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def parse_front_matter(text: str) -> tuple[dict[str, str], str, int]:
    """Extract simple key: value YAML front matter and return (meta, body, body_start_line)."""
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        return {}, text, 1
    meta: dict[str, str] = {}
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            body = "\n".join(lines[idx + 1 :])
            return meta, body, idx + 2
        if ":" in lines[idx]:
            key, val = lines[idx].split(":", 1)
            meta[key.strip().lower()] = val.strip().strip('"').strip("'")
    return {}, text, 1


def infer_quadrant(doc_path: Path, docs_dir: Path, meta: dict[str, str]) -> str | None:
    """Resolve quadrant from YAML front matter or directory name."""
    if "quadrant" in meta and meta["quadrant"].lower() in VALID_QUADRANTS:
        return meta["quadrant"].lower()
    try:
        rel = doc_path.relative_to(docs_dir)
    except ValueError:
        rel = doc_path
    if rel.as_posix() == "index.md":
        return "index"
    for part in rel.parts[:-1]:
        mapped = DIR_TO_QUADRANT.get(part.lower())
        if mapped:
            return mapped
    return None


def strip_code_blocks_and_analyze_fences(
    body: str, start_line: int, doc_rel: str, quadrant: str | None
) -> tuple[list[tuple[int, str]], list[Finding], dict[str, int]]:
    """Return non-code prose lines, fence findings, and fence statistics."""
    findings: list[Finding] = []
    prose_lines: list[tuple[int, str]] = []
    stats = {"shell_blocks": 0, "output_blocks": 0}
    in_fence = False
    fence_marker = ""
    current_lang = ""

    for offset, raw_line in enumerate(body.splitlines()):
        line_no = start_line + offset
        stripped = raw_line.lstrip()
        fence_match = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)
        if fence_match:
            marker, info = fence_match.group(1), fence_match.group(2).strip()
            if not in_fence:
                in_fence = True
                fence_marker = marker[0] * len(marker)
                current_lang = info.split()[0].lower() if info else ""
                if not current_lang:
                    findings.append(
                        Finding(
                            severity="warn",
                            category="writing",
                            path=doc_rel,
                            line=line_no,
                            message="Code fence is missing a language identifier (for example bash, toml, or text).",
                        )
                    )
                else:
                    if current_lang in SHELL_FENCE_LANGS:
                        stats["shell_blocks"] += 1
                    if current_lang in OUTPUT_FENCE_LANGS:
                        stats["output_blocks"] += 1
            elif marker[0] == fence_marker[0] and len(marker) >= len(fence_marker):
                in_fence = False
                fence_marker = ""
                current_lang = ""
            continue

        if not in_fence:
            prose_lines.append((line_no, raw_line))
        else:
            if current_lang in SHELL_FENCE_LANGS and re.match(r"^\$\s+\S+", stripped):
                findings.append(
                    Finding(
                        severity="warn",
                        category="writing",
                        path=doc_rel,
                        line=line_no,
                        message="Leading '$' prompt inside shell block breaks copy-paste; omit the prompt.",
                    )
                )
            if quadrant == "tutorial":
                for pat in HARDCODED_PATH_PATTERNS:
                    m = pat.search(raw_line)
                    if m and "<" not in m.group(0) and "${" not in m.group(0):
                        findings.append(
                            Finding(
                                severity="warn",
                                category="walkthrough",
                                path=doc_rel,
                                line=line_no,
                                message=(
                                    f"Hardcoded machine/user path {m.group(0)} in tutorial code block; "
                                    "use a portable relative path or explicit $VAR placeholder."
                                ),
                            )
                        )

    return prose_lines, findings, stats


def lint_markdown_file(
    doc_path: Path,
    docs_dir: Path,
    banned_words: list[str],
    max_sentence_words: int,
    max_tutorial_table_rows: int,
) -> list[Finding]:
    """Run deterministic quadrant purity, cognitive walkthrough, and writing-craft lints."""
    findings: list[Finding] = []
    doc_rel = doc_path.as_posix()
    text = doc_path.read_text(encoding="utf-8")
    meta, body, body_start = parse_front_matter(text)
    quadrant = infer_quadrant(doc_path, docs_dir, meta)

    if quadrant is None:
        findings.append(
            Finding(
                severity="warn",
                category="quadrant",
                path=doc_rel,
                line=1,
                message="Could not determine Diataxis quadrant; add quadrant: tutorial|how-to|reference|explanation to front matter.",
            )
        )

    prose_lines, fence_findings, fence_stats = strip_code_blocks_and_analyze_fences(
        body, body_start, doc_rel, quadrant
    )
    findings.extend(fence_findings)

    non_empty_prose = [ln for _, ln in prose_lines if ln.strip() and not ln.strip().startswith("#")]
    if not non_empty_prose or all(
        re.search(r"\b(TODO|TBD|coming soon)\b", ln, re.IGNORECASE) for ln in non_empty_prose
    ):
        findings.append(
            Finding(
                severity="warn",
                category="structure",
                path=doc_rel,
                line=body_start,
                message="Page appears to be an empty or TODO stub. Remove placeholder pages until real content exists.",
            )
        )

    banned_pattern = re.compile(
        r"\b(" + "|".join(re.escape(w) for w in banned_words) + r")\b", re.IGNORECASE
    )
    weak_link_pattern = re.compile(r"\[(here|click here|this link|this page)\]\(", re.IGNORECASE)

    table_row_streak = 0
    numbered_step_count = 0
    has_prereqs_heading = False
    has_next_steps_heading = False
    has_checkpoint_phrase = False

    for line_no, raw_line in prose_lines:
        stripped = raw_line.strip()

        if re.match(r"^#{2,3}\s+(prerequisites|before you begin|requirements)\b", stripped, re.IGNORECASE):
            has_prereqs_heading = True
        if re.match(r"^#{2,3}\s+(next steps|summary|what you built|where to go next)\b", stripped, re.IGNORECASE):
            has_next_steps_heading = True
        if re.search(r"\b(you should see|expected output|verify that|confirm that|output ending with)\b", stripped, re.IGNORECASE):
            has_checkpoint_phrase = True

        if stripped.startswith("|") and stripped.endswith("|"):
            table_row_streak += 1
            if quadrant == "tutorial" and table_row_streak == max_tutorial_table_rows + 1:
                findings.append(
                    Finding(
                        severity="warn",
                        category="quadrant",
                        path=doc_rel,
                        line=line_no,
                        message=(
                            f"Tutorial contains a table exceeding {max_tutorial_table_rows} rows; "
                            "extract exhaustive tables to docs/reference/ and link to them."
                        ),
                    )
                )
        else:
            table_row_streak = 0

        if re.match(r"^\d+\.\s+", stripped):
            numbered_step_count += 1

        prose_only = re.sub(r"`[^`]+`", "", raw_line)

        for match in banned_pattern.finditer(prose_only):
            findings.append(
                Finding(
                    severity="warn",
                    category="writing",
                    path=doc_rel,
                    line=line_no,
                    message=f"Avoid minimizing/hedging word '{match.group(0)}'; state the fact or action directly.",
                )
            )

        if weak_link_pattern.search(prose_only):
            findings.append(
                Finding(
                    severity="warn",
                    category="writing",
                    path=doc_rel,
                    line=line_no,
                    message="Use descriptive link text instead of 'here' or 'click here'.",
                )
            )

        if (
            quadrant in {"tutorial", "how-to"}
            and stripped
            and not stripped.startswith(("#", "|", ">", "!!!", "???"))
        ):
            plain = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", prose_only)
            for sent in re.split(r"(?<=[.!?])\s+", plain):
                words = re.findall(r"\b[\w'-]+\b", sent)
                if len(words) > max_sentence_words:
                    findings.append(
                        Finding(
                            severity="warn",
                            category="writing",
                            path=doc_rel,
                            line=line_no,
                            message=(
                                f"Long sentence ({len(words)} words > {max_sentence_words}) in {quadrant}; "
                                "split for scannability."
                            ),
                        )
                    )

        if quadrant == "tutorial" and re.search(
            r"\b(alternatively,\s+you\s+can|optionally,\s+you\s+may)\b",
            prose_only,
            re.IGNORECASE,
        ):
            findings.append(
                Finding(
                    severity="warn",
                    category="quadrant",
                    path=doc_rel,
                    line=line_no,
                    message="Tutorial introduces branching alternatives; keep tutorials to one safe path and move options to How-to Guides.",
                )
            )

    if quadrant == "tutorial" and non_empty_prose:
        if not has_prereqs_heading:
            findings.append(
                Finding(
                    severity="warn",
                    category="walkthrough",
                    path=doc_rel,
                    line=body_start,
                    message="Tutorial lacks a ## Prerequisites section listing exact tools, modules, and disk/access needs.",
                )
            )
        if fence_stats["shell_blocks"] >= 2 and fence_stats["output_blocks"] == 0 and not has_checkpoint_phrase:
            findings.append(
                Finding(
                    severity="warn",
                    category="walkthrough",
                    path=doc_rel,
                    line=body_start,
                    message=(
                        f"Tutorial runs {fence_stats['shell_blocks']} shell blocks with no visible expected-output checkpoint; "
                        "add text fences showing expected output so beginners can verify progress."
                    ),
                )
            )
        if not has_next_steps_heading:
            findings.append(
                Finding(
                    severity="warn",
                    category="walkthrough",
                    path=doc_rel,
                    line=body_start,
                    message="Tutorial lacks a closing ## Next Steps section linking to How-to Guides, Reference, and Explanation.",
                )
            )

    if quadrant == "explanation" and numbered_step_count >= 5:
        findings.append(
            Finding(
                severity="warn",
                category="quadrant",
                path=doc_rel,
                line=body_start,
                message=(
                    f"Explanation page contains {numbered_step_count} numbered steps; "
                    "move step-by-step procedures into a How-to Guide and cross-link."
                ),
            )
        )

    return findings


def check_freshness(index_path: Path) -> tuple[list[Finding], list[str], dict]:
    """Compare git blob OIDs in docs/.diataxis-index.json against current working tree."""
    findings: list[Finding] = []
    stale_docs: list[str] = []

    if not index_path.is_file():
        findings.append(
            Finding(
                severity="warn",
                category="freshness",
                path=index_path.as_posix(),
                line=None,
                message="Freshness manifest missing; run python3 scripts/diataxis_check.py init-index to enable code-to-doc drift checks.",
            )
        )
        return findings, stale_docs, {}

    data = json.loads(index_path.read_text(encoding="utf-8"))
    for entry in data.get("docs", []):
        doc_rel = entry.get("path", "")
        quadrant = entry.get("quadrant", "unknown")
        doc_file = Path(doc_rel)
        if not doc_file.is_file():
            findings.append(
                Finding(
                    severity="error",
                    category="freshness",
                    path=doc_rel,
                    line=None,
                    message="Indexed documentation file no longer exists on disk.",
                )
            )
            continue

        for ref in entry.get("code_refs", []):
            code_rel = ref.get("path", "")
            expected_oid = ref.get("git_oid", "")
            current_oid = git_blob_oid(Path(code_rel))
            if current_oid is None:
                findings.append(
                    Finding(
                        severity="error",
                        category="freshness",
                        path=doc_rel,
                        line=None,
                        message=f"Linked code_ref {code_rel} no longer exists.",
                    )
                )
                stale_docs.append(doc_rel)
            elif current_oid != expected_oid:
                findings.append(
                    Finding(
                        severity="error",
                        category="freshness",
                        path=doc_rel,
                        line=None,
                        message=(
                            f"Stale {quadrant} doc: linked source {code_rel} changed "
                            f"({expected_oid[:8]} -> {current_oid[:8]}). Update doc or re-baseline."
                        ),
                    )
                )
                stale_docs.append(doc_rel)

    return findings, sorted(set(stale_docs)), data


def cmd_init_index(args: argparse.Namespace) -> int:
    docs_dir = Path(args.docs_dir)
    index_path = Path(args.index)
    entries = []

    for md_file in sorted(docs_dir.rglob("*.md")):
        if "includes" in md_file.relative_to(docs_dir).parts:
            continue
        meta, _, _ = parse_front_matter(md_file.read_text(encoding="utf-8"))
        quadrant = infer_quadrant(md_file, docs_dir, meta) or "reference"
        entries.append(
            {
                "path": md_file.as_posix(),
                "quadrant": quadrant,
                "last_verified": dt.date.today().isoformat(),
                "code_refs": [],
            }
        )

    payload = {
        "schema_version": 1,
        "writing_rules": {
            "max_sentence_words_practical": 35,
            "max_table_rows_in_tutorial": 15,
            "banned_words": DEFAULT_BANNED_WORDS,
        },
        "docs": entries,
    }
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(entries)} doc entries to {index_path}. Add code_refs for key source files.")
    return 0


def cmd_rebaseline(args: argparse.Namespace) -> int:
    index_path = Path(args.index)
    if not index_path.is_file():
        print(f"ERROR: Manifest not found at {index_path}", file=sys.stderr)
        return 1

    data = json.loads(index_path.read_text(encoding="utf-8"))
    targets = set(args.docs) if args.docs else None
    updated = 0

    for entry in data.get("docs", []):
        if targets is not None and entry.get("path") not in targets:
            continue
        for ref in entry.get("code_refs", []):
            oid = git_blob_oid(Path(ref["path"]))
            if oid:
                ref["git_oid"] = oid
        entry["last_verified"] = dt.date.today().isoformat()
        updated += 1

    index_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Re-baselined {updated} doc entries in {index_path}.")
    return 0


def format_markdown_report(findings: list[Finding], stale_docs: list[str]) -> str:
    errors = [f for f in findings if f.severity == "error"]
    warns = [f for f in findings if f.severity == "warn"]
    lines = [
        "## Diataxis Tier 1 Check Summary",
        "",
        f"- **Errors (Freshness / Broken Refs):** {len(errors)}",
        f"- **Warnings (Quadrant Purity / Writing Craft / Walkthrough):** {len(warns)}",
        f"- **Stale Docs Requiring Review:** {len(stale_docs)}",
        "",
    ]
    if not findings:
        lines.append("All freshness, quadrant purity, walkthrough, and writing-craft checks passed.")
        return "\n".join(lines) + "\n"

    lines.extend([
        "| Severity | Category | File | Line | Finding |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ])
    for f in findings:
        loc = str(f.line) if f.line is not None else "-"
        msg = f.message.replace("|", "\\|")
        path_cell = str(f.path).replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {f.severity} | {f.category} | {path_cell} | {loc} | {msg} |")
    lines.append("")
    return "\n".join(lines)


def cmd_check(args: argparse.Namespace) -> int:
    docs_dir = Path(args.docs_dir)
    index_path = Path(args.index)

    findings, stale_docs, index_data = check_freshness(index_path)
    rules = index_data.get("writing_rules", {})
    banned_words = rules.get("banned_words", DEFAULT_BANNED_WORDS)
    max_sentence_words = int(rules.get("max_sentence_words_practical", 35))
    max_tutorial_table_rows = int(rules.get("max_table_rows_in_tutorial", 15))

    if docs_dir.is_dir():
        for md_file in sorted(docs_dir.rglob("*.md")):
            if "includes" in md_file.relative_to(docs_dir).parts:
                continue
            findings.extend(
                lint_markdown_file(
                    md_file,
                    docs_dir,
                    banned_words,
                    max_sentence_words,
                    max_tutorial_table_rows,
                )
            )

    errors = [f for f in findings if f.severity == "error"]
    if args.json:
        output = {
            "error_count": len(errors),
            "warning_count": len(findings) - len(errors),
            "stale_docs": stale_docs,
            "findings": [asdict(f) for f in findings],
        }
        print(json.dumps(output, indent=2))
    else:
        print(format_markdown_report(findings, stale_docs))

    if args.strict and findings:
        return 1
    if args.fail_on_stale and errors:
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Diataxis Tier 1 freshness and writing checker.")
    parser.add_argument("--docs-dir", default="docs", help="Path to docs directory")
    parser.add_argument("--index", default="docs/.diataxis-index.json", help="Path to manifest JSON")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-index", help="Create docs/.diataxis-index.json from existing docs/")

    p_check = sub.add_parser("check", help="Run freshness, quadrant, walkthrough, and writing checks")
    p_check.add_argument("--json", action="store_true", help="Emit JSON output")
    p_check.add_argument(
        "--fail-on-stale", action="store_true", help="Exit 1 when freshness errors occur"
    )
    p_check.add_argument("--strict", action="store_true", help="Exit 1 on any error or warning")

    p_rebaseline = sub.add_parser("rebaseline", help="Refresh stored git_oid hashes in manifest")
    p_rebaseline.add_argument("docs", nargs="*", help="Specific doc paths to re-baseline (default: all)")

    args = parser.parse_args()
    if args.command == "init-index":
        return cmd_init_index(args)
    if args.command == "rebaseline":
        return cmd_rebaseline(args)
    return cmd_check(args)


if __name__ == "__main__":
    raise SystemExit(main())
