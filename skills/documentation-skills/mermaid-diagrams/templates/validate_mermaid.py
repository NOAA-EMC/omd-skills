#!/usr/bin/env python3
"""Static linter, headless mmdc validator, and batch SVG/PNG/PDF exporter for Mermaid diagrams.

Zero external Python dependencies (Python 3.10+ standard library).
Requires @mermaid-js/mermaid-cli (mmdc) only when --render-check or --export-dir is passed.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

MERMAID_FENCE_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})\s*mermaid\b.*$")
NODE_DEF_RE = re.compile(r"^\s*([A-Za-z_][\w]*)\s*(?:\[\[|\[\(|\(\[|\[/|\[\"|\[|\{|\()")


@dataclass
class DiagramBlock:
    source_path: Path
    index: int
    start_line: int
    code: str


@dataclass
class Finding:
    severity: str  # "error" or "warn"
    path: str
    line: int
    message: str


def extract_blocks(target: Path) -> list[DiagramBlock]:
    """Extract Mermaid blocks from .mmd files or Mermaid code fences in .md files."""
    blocks: list[DiagramBlock] = []
    files = [target] if target.is_file() else sorted(target.rglob("*"))

    for path in files:
        if not path.is_file():
            continue
        if path.suffix.lower() == ".mmd":
            blocks.append(
                DiagramBlock(
                    source_path=path,
                    index=1,
                    start_line=1,
                    code=path.read_text(encoding="utf-8"),
                )
            )
            continue
        if path.suffix.lower() != ".md":
            continue

        lines = path.read_text(encoding="utf-8").splitlines()
        in_block = False
        fence_char = ""
        fence_len = 0
        block_lines: list[str] = []
        block_start = 1
        block_idx = 0

        for idx, line in enumerate(lines, start=1):
            if not in_block:
                m = MERMAID_FENCE_RE.match(line)
                if m:
                    in_block = True
                    fence = m.group(1)
                    fence_char = fence[0]
                    fence_len = len(fence)
                    block_lines = []
                    block_start = idx + 1
            else:
                close_m = re.match(r"^[ \t]*(`{3,}|~{3,})\s*$", line)
                if close_m and close_m.group(1)[0] == fence_char and len(close_m.group(1)) >= fence_len:
                    in_block = False
                    block_idx += 1
                    blocks.append(
                        DiagramBlock(
                            source_path=path,
                            index=block_idx,
                            start_line=block_start,
                            code="\n".join(block_lines) + "\n",
                        )
                    )
                else:
                    block_lines.append(line)

    return blocks


def lint_block(block: DiagramBlock, max_nodes: int) -> list[Finding]:
    """Run static accessibility, dual-theme contrast, and parser-hazard checks."""
    findings: list[Finding] = []
    rel = block.source_path.as_posix()
    lines = block.code.splitlines()

    has_acc_title = False
    has_acc_descr = False
    node_ids: set[str] = set()
    is_flowchart = False

    for offset, raw in enumerate(lines):
        line_no = block.start_line + offset
        stripped = raw.strip()

        if re.match(r"^(flowchart|graph)\b", stripped):
            is_flowchart = True

        if re.match(r"^%%\s*acc(Title|Descr)\b", stripped):
            findings.append(
                Finding(
                    severity="error",
                    path=rel,
                    line=line_no,
                    message="Remove '%%' prefix from accTitle/accDescr; lines starting with '%%' are ignored comments.",
                )
            )

        if re.match(r"^accTitle\s*:", stripped):
            has_acc_title = True
        if re.match(r"^accDescr\s*(:|\{)", stripped):
            has_acc_descr = True

        if is_flowchart and re.search(r"(-->|-\.->|==>|<-->)\s*(\|[^|]*\|\s*)?end\b", stripped):
            findings.append(
                Finding(
                    severity="error",
                    path=rel,
                    line=line_no,
                    message="Lowercase 'end' used as a flowchart node ID triggers a parser error; rename (e.g., Done[\"Complete\"]).",
                )
            )

        if re.match(r"^(classDef|style)\b", stripped):
            if "fill:" in stripped and "color:" not in stripped:
                findings.append(
                    Finding(
                        severity="warn",
                        path=rel,
                        line=line_no,
                        message="classDef/style sets fill without explicit text color; add color:#... for light/dark mode contrast.",
                    )
                )

        if is_flowchart and not stripped.startswith(("%%", "subgraph", "classDef", "class ", "style ", "linkStyle", "accTitle", "accDescr")):
            nm = NODE_DEF_RE.match(stripped)
            if nm and nm.group(1) not in {"end", "direction"}:
                node_ids.add(nm.group(1))

    if not has_acc_title:
        findings.append(
            Finding(
                severity="warn",
                path=rel,
                line=block.start_line,
                message="Missing accTitle: directive for Section 508 screen-reader accessibility.",
            )
        )
    if not has_acc_descr:
        findings.append(
            Finding(
                severity="warn",
                path=rel,
                line=block.start_line,
                message="Missing accDescr: (or accDescr { ... }) directive for Section 508 accessibility.",
            )
        )
    if is_flowchart and len(node_ids) > max_nodes:
        findings.append(
            Finding(
                severity="warn",
                path=rel,
                line=block.start_line,
                message=(
                    f"Flowchart defines {len(node_ids)} nodes (budget <= {max_nodes}); "
                    "consider splitting into an overview + subsystem diagrams."
                ),
            )
        )

    return findings


def render_block_with_mmdc(
    block: DiagramBlock,
    out_file: Path,
    fmt: str,
    config_file: Path | None,
    puppeteer_config: Path | None,
    scale: int,
    background: str,
) -> Finding | None:
    """Invoke mmdc to validate syntax and optionally export SVG/PNG/PDF."""
    with tempfile.NamedTemporaryFile("w", suffix=".mmd", delete=False, encoding="utf-8") as tmp:
        tmp.write(block.code)
        tmp_path = Path(tmp.name)

    try:
        cmd = ["mmdc", "-i", str(tmp_path), "-o", str(out_file), "-b", background]
        if config_file:
            cmd.extend(["-c", str(config_file)])
        if puppeteer_config:
            cmd.extend(["-p", str(puppeteer_config)])
        if fmt == "png":
            cmd.extend(["-s", str(scale)])
        if fmt == "pdf":
            cmd.append("-f")

        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout).strip().splitlines()
            summary = err[-1] if err else f"mmdc exited with code {proc.returncode}"
            return Finding(
                severity="error",
                path=block.source_path.as_posix(),
                line=block.start_line,
                message=f"Mermaid render failure (block #{block.index}): {summary}",
            )
        return None
    finally:
        tmp_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and export Mermaid diagrams.")
    parser.add_argument("target", type=Path, help="File or directory containing .md or .mmd files")
    parser.add_argument("--max-nodes", type=int, default=15, help="Flowchart node density budget (default: 15)")
    parser.add_argument("--render-check", action="store_true", help="Render every block via mmdc to catch syntax errors")
    parser.add_argument("--export-dir", type=Path, help="Export rendered diagrams to this directory")
    parser.add_argument("--format", choices=["svg", "png", "pdf"], default="svg", help="Export format (default: svg)")
    parser.add_argument("--config", type=Path, help="Path to mermaid-config.json")
    parser.add_argument("--puppeteer-config", type=Path, help="Path to puppeteer-config.json")
    parser.add_argument("--scale", type=int, default=3, help="PNG export scale factor (default: 3)")
    parser.add_argument("--background", default="transparent", help="Background color (default: transparent)")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on warnings as well as errors")
    args = parser.parse_args()

    blocks = extract_blocks(args.target)
    if not blocks:
        print(f"No Mermaid blocks found under {args.target}.")
        return 0

    findings: list[Finding] = []
    for blk in blocks:
        findings.extend(lint_block(blk, args.max_nodes))

    do_render = args.render_check or args.export_dir is not None
    if do_render:
        if shutil.which("mmdc") is None:
            print("ERROR: mmdc not found on PATH. Install with npm install -g @mermaid-js/mermaid-cli.", file=sys.stderr)
            return 2

        bg = "white" if args.format in {"png", "pdf"} and args.background == "transparent" else args.background
        with tempfile.TemporaryDirectory() as tmp_out:
            dest_root = args.export_dir if args.export_dir else Path(tmp_out)
            dest_root.mkdir(parents=True, exist_ok=True)
            for blk in blocks:
                slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", blk.source_path.stem)
                out_path = dest_root / f"{slug}_fig{blk.index}.{args.format}"
                err = render_block_with_mmdc(
                    blk, out_path, args.format, args.config, args.puppeteer_config, args.scale, bg
                )
                if err:
                    findings.append(err)

    errors = [f for f in findings if f.severity == "error"]
    warns = [f for f in findings if f.severity == "warn"]

    print(f"## Mermaid Validation Summary ({len(blocks)} diagram(s) checked)\n")
    print(f"- **Errors:** {len(errors)}")
    print(f"- **Warnings:** {len(warns)}\n")
    if findings:
        print("| Severity | File | Line | Message |")
        print("| :--- | :--- | :--- | :--- |")
        for f in findings:
            msg = f.message.replace("|", "\\|")
            path_cell = str(f.path).replace("|", "\\|").replace("\n", " ")
            print(f"| {f.severity} | {path_cell} | {f.line} | {msg} |")
        print()

    if errors or (args.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
