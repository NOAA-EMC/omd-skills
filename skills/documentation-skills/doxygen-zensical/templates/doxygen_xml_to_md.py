#!/usr/bin/env python3
"""Convert Doxygen XML output into Zensical-ready Markdown reference pages."""

from __future__ import annotations

import argparse
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from defusedxml import ElementTree as safe_xml


def clean_text(elem: ET.Element | None) -> str:
    """Extract readable single-line text from a Doxygen XML element."""
    if elem is None:
        return ""
    text = "".join(elem.itertext())
    return re.sub(r"\s+", " ", text).strip()


def extract_prose(detailed_elem: ET.Element | None) -> str:
    """Extract narrative paragraphs from detaileddescription, excluding param/return lists."""
    if detailed_elem is None:
        return ""
    paragraphs: list[str] = []
    for para in detailed_elem.findall("para"):
        parts: list[str] = []
        if para.text:
            parts.append(para.text)
        for child in para:
            if child.tag not in {"parameterlist", "simplesect"}:
                parts.append("".join(child.itertext()))
            if child.tail:
                parts.append(child.tail)
        cleaned = re.sub(r"\s+", " ", "".join(parts)).strip()
        if cleaned:
            paragraphs.append(cleaned)
    return "\n\n".join(paragraphs)


def parse_param_docs(detailed_elem: ET.Element | None) -> dict[str, tuple[str, str]]:
    """Parse <parameterlist kind='param'> into {param_name: (direction, description)}."""
    param_docs: dict[str, tuple[str, str]] = {}
    if detailed_elem is None:
        return param_docs

    for plist in detailed_elem.findall(".//parameterlist"):
        if plist.attrib.get("kind") != "param":
            continue
        for item in plist.findall("parameteritem"):
            desc = clean_text(item.find("parameterdescription")).replace("|", "\\|")
            namelist = item.find("parameternamelist")
            if namelist is None:
                continue
            for pname_elem in namelist.findall("parametername"):
                pname = clean_text(pname_elem)
                direction = pname_elem.attrib.get("direction", "")
                if pname:
                    param_docs[pname] = (direction, desc)
    return param_docs


def parse_return_docs(detailed_elem: ET.Element | None) -> list[tuple[str, str]]:
    """Parse <simplesect kind='return'> and <parameterlist kind='retval'> entries."""
    returns: list[tuple[str, str]] = []
    if detailed_elem is None:
        return returns

    for ssect in detailed_elem.findall(".//simplesect"):
        if ssect.attrib.get("kind") == "return":
            desc = clean_text(ssect)
            if desc:
                returns.append(("", desc))

    for plist in detailed_elem.findall(".//parameterlist"):
        if plist.attrib.get("kind") == "retval":
            for item in plist.findall("parameteritem"):
                desc = clean_text(item.find("parameterdescription"))
                namelist = item.find("parameternamelist")
                if namelist is None:
                    continue
                for pname_elem in namelist.findall("parametername"):
                    val_name = clean_text(pname_elem)
                    if val_name:
                        returns.append((val_name, desc))
    return returns


def safe_slug(name: str) -> str:
    """Convert a symbol/compound name into a filesystem-safe Markdown slug."""
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", name).strip("_")
    return slug.lower() or "unnamed"


def render_member(member: ET.Element) -> list[str]:
    """Render a single Doxygen memberdef (function, subroutine, variable) to Markdown."""
    name = clean_text(member.find("name"))
    type_str = clean_text(member.find("type"))
    args_str = clean_text(member.find("argsstring"))
    brief = clean_text(member.find("briefdescription"))
    detailed_elem = member.find("detaileddescription")
    prose = extract_prose(detailed_elem)
    param_docs = parse_param_docs(detailed_elem)
    return_docs = parse_return_docs(detailed_elem)

    sig = f"{type_str} {name}{args_str}".strip()
    lines = [
        f"### `{name}`",
        "",
        f"```text\n{sig}\n```",
        "",
    ]
    if brief:
        lines.extend([brief, ""])
    if prose and prose != brief:
        lines.extend([prose, ""])

    params = member.findall("param")
    if params:
        has_direction = any(
            param_docs.get(clean_text(p.find("declname")) or clean_text(p.find("defname")), ("", ""))[0]
            for p in params
        )
        if has_direction:
            lines.extend([
                "| Parameter | Intent / Dir | Type | Description |",
                "| :--- | :--- | :--- | :--- |",
            ])
        else:
            lines.extend([
                "| Parameter | Type | Description |",
                "| :--- | :--- | :--- |",
            ])

        for p in params:
            p_type = clean_text(p.find("type")).replace("|", "\\|")
            p_name = clean_text(p.find("declname")) or clean_text(p.find("defname"))
            direction, p_desc = param_docs.get(p_name, ("", ""))
            desc_cell = p_desc if p_desc else "—"
            if has_direction:
                dir_cell = f"`{direction}`" if direction else "—"
                lines.append(f"| `{p_name}` | {dir_cell} | `{p_type}` | {desc_cell} |")
            else:
                lines.append(f"| `{p_name}` | `{p_type}` | {desc_cell} |")
        lines.append("")

    if return_docs:
        lines.append("**Returns:**")
        lines.append("")
        for val_name, r_desc in return_docs:
            if val_name:
                lines.append(f"- `{val_name}`: {r_desc}")
            else:
                lines.append(f"- {r_desc}")
        lines.append("")

    return lines


def convert_compound(xml_path: Path, out_dir: Path) -> tuple[str, str, str] | None:
    """Convert one Doxygen compound XML file into a Markdown page."""
    tree = safe_xml.parse(xml_path)
    root = tree.getroot()
    cdef = root.find("compounddef")
    if cdef is None:
        return None

    kind = cdef.attrib.get("kind", "compound")
    if kind not in {"module", "class", "struct", "namespace", "file"}:
        return None

    name = clean_text(cdef.find("compoundname"))
    brief = clean_text(cdef.find("briefdescription"))
    detailed = extract_prose(cdef.find("detaileddescription"))

    filename = f"{kind}_{safe_slug(name)}.md"
    lines = [
        "---",
        f'title: "{name}"',
        "---",
        "",
        f"# `{name}` ({kind})",
        "",
    ]
    if brief:
        lines.extend([brief, ""])
    if detailed and detailed != brief:
        lines.extend([detailed, ""])

    for section in cdef.findall("sectiondef"):
        sec_kind = section.attrib.get("kind", "members").replace("-", " ").title()
        members = section.findall("memberdef")
        if not members:
            continue
        lines.extend([f"## {sec_kind}", ""])
        for m in members:
            lines.extend(render_member(m))

    (out_dir / filename).write_text("\n".join(lines), encoding="utf-8")
    return (name, kind, filename)


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert Doxygen XML to Zensical Markdown.")
    parser.add_argument("--xml-dir", type=Path, required=True, help="Path to Doxygen XML directory")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output Markdown directory")
    parser.add_argument("--clean", action="store_true", help="Remove existing output directory first")
    args = parser.parse_args()

    if args.clean and args.out_dir.exists():
        shutil.rmtree(args.out_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)

    index_entries: list[tuple[str, str, str]] = []
    for xml_file in sorted(args.xml_dir.glob("*.xml")):
        if xml_file.name == "index.xml":
            continue
        entry = convert_compound(xml_file, args.out_dir)
        if entry:
            index_entries.append(entry)

    index_lines = [
        "---",
        'title: "API Reference"',
        "---",
        "",
        "# API Reference",
        "",
        "Auto-generated from Doxygen XML.",
        "",
        "| Symbol | Kind |",
        "| :--- | :--- |",
    ]
    for name, kind, filename in sorted(index_entries):
        index_lines.append(f"| [`{name}`]({filename}) | {kind} |")
    index_lines.append("")

    (args.out_dir / "index.md").write_text("\n".join(index_lines), encoding="utf-8")
    print(f"Generated {len(index_entries)} API pages in {args.out_dir}")


if __name__ == "__main__":
    main()
