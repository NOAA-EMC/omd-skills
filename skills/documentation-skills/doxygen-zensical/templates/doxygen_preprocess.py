#!/usr/bin/env python3
"""Doxygen INPUT_FILTER: blank attribute macros and compiler directives.

Doxygen attaches a documentation comment to the next symbol it parses. An
attribute or function-like macro on its own line, such as
``__declspec(dllexport)`` or ``EXPORT_SYMBOL(name);``, is parsed as a symbol and
takes the comment with it. A Fortran compiler directive such as ``!$acc`` can do
the same. Doxygen 1.18 already attaches a comment across ``!$``, ``!$acc``, and
``!DIR$`` directives, so blanking them is a guard for versions or configurations
that do not rather than a fix for a reproduced failure. This filter blanks exactly
those lines and touches nothing else.

Opt in with::

    INPUT_FILTER = "python3 scripts/doxygen_preprocess.py"

A neutralised line becomes spaces of the same length, so line numbers and column
offsets never move. Every other line, including its CR/LF line ending, is copied
byte-for-byte. Neutralisation is fail open: a line the filter does not positively
recognise is left alone and ends the attachment window.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

C_EXTS = {".c", ".h", ".cpp", ".hpp", ".cc", ".hh", ".cxx", ".hxx", ".inl"}
FORTRAN_EXTS = {".f90", ".f", ".f95", ".for", ".ftn"}

FORTRAN_DIRECTIVES = ("!$", "!DIR$", "!DEC$", "!GCC$")

_ATTRIBUTE_HEAD = re.compile(
    r"^[ \t]*(?:\[\[|__attribute__|__declspec|_Pragma\b)"
)
_MACRO_HEAD = re.compile(r"^[ \t]*(?P<name>[A-Z][A-Z0-9_]*)(?=[ \t]*\()")
_DOC_BLOCK_OPEN = re.compile(r"^[ \t]*/\*\*|^[ \t]*/\*!")
_DOC_LINE = re.compile(r"^[ \t]*///|^[ \t]*//!")


def language_of(path: Path) -> str | None:
    """Return the filter language for a path, or None to pass it through."""
    suffix = path.suffix.lower()
    if suffix in C_EXTS:
        return "c"
    if suffix in FORTRAN_EXTS:
        return "fortran"
    return None


def _split_newline(line: str) -> tuple[str, str]:
    """Split the trailing CR/LF so blanks keep the file's line ending."""
    body = line.rstrip("\r\n")
    return body, line[len(body):]


def _blank(body: str) -> str:
    """Replace a body with spaces, preserving its length exactly."""
    return " " * len(body)


def _group_end(text: str, open_index: int) -> int | None:
    """Return the index just past the balanced group opening at open_index."""
    depth = 0
    for index in range(open_index, len(text)):
        if text[index] == "(":
            depth += 1
        elif text[index] == ")":
            depth -= 1
            if depth == 0:
                return index + 1
    return None


def _neutralise_c(body: str) -> str | None:
    """Return the blanked body when the whole line is an attribute or macro."""
    text = body.strip()
    if not text:
        return None
    match = _ATTRIBUTE_HEAD.match(body)
    if match:
        if re.fullmatch(r'(?:\[\[(?:[^\]"]|"(?:[^"\\]|\\.)*")*\]\][ \t]*)+', text):
            return _blank(body)
        if text.startswith(("__attribute__", "__declspec", "_Pragma")):
            open_index = body.find("(", match.end())
            if open_index == -1:
                return None
            end = _group_end(body, open_index)
            if end is None:
                return None
            if body[end:].strip() in ("", ";"):
                return _blank(body)
        return None
    match = _MACRO_HEAD.match(body)
    if match:
        open_index = body.index("(", match.end("name"))
        end = _group_end(body, open_index)
        if end is None:
            return None
        if body[end:].strip() in ("", ";"):
            return _blank(body)
    return None


def filter_c(lines: list[str]) -> list[str]:
    """Blank attribute and function-like macro lines that follow a doc comment."""
    out: list[str] = []
    window = False
    in_block = False
    for line in lines:
        body, newline = _split_newline(line)
        stripped = body.strip()
        if in_block:
            out.append(line)
            if "*/" in body:
                in_block = False
                window = True
            continue
        if not stripped:
            out.append(line)
            continue
        if window:
            if stripped.startswith("//"):
                out.append(line)
                window = stripped.startswith(("///", "//!"))
                continue
            blanked = _neutralise_c(body)
            if blanked is not None:
                out.append(blanked + newline)
                continue
            window = False
        out.append(line)
        if _DOC_BLOCK_OPEN.match(body):
            if "*/" in body:
                window = True
            else:
                in_block = True
        elif _DOC_LINE.match(body):
            window = True
    return out


def filter_fortran(lines: list[str]) -> list[str]:
    """Blank Fortran compiler directives that follow a doc comment."""
    out: list[str] = []
    window = False
    for line in lines:
        body, newline = _split_newline(line)
        stripped = body.strip()
        if not stripped:
            out.append(line)
            continue
        if window and stripped.upper().startswith(FORTRAN_DIRECTIVES):
            out.append(_blank(body) + newline)
            continue
        if window:
            window = False
        out.append(line)
        if stripped.startswith(("!>", "!!")):
            window = True
    return out


def filter_text(filename: str, text: str) -> str:
    """Apply the filter for a filename, or return the text unchanged."""
    language = language_of(Path(filename))
    if language is None:
        return text
    lines = text.splitlines(keepends=True)
    filtered = filter_c(lines) if language == "c" else filter_fortran(lines)
    return "".join(filtered)


def main(argv: list[str]) -> int:
    """Doxygen INPUT_FILTER entry point: FILE on argv, filtered text on stdout."""
    if len(argv) != 2:
        print("usage: doxygen_preprocess.py FILE", file=sys.stderr)
        return 1
    path = Path(argv[1])
    try:
        data = path.read_bytes()
    except OSError as exc:
        print(f"doxygen_preprocess: cannot read {path}: {exc}", file=sys.stderr)
        return 1
    text = data.decode("utf-8", errors="surrogateescape")
    filtered = filter_text(str(path), text)
    sys.stdout.buffer.write(filtered.encode("utf-8", errors="surrogateescape"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))