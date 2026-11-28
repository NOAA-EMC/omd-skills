---
name: doxygen-zensical
description: Integrate Doxygen API documentation (Fortran, C, C++) into a Zensical static documentation site. Use when configuring a Doxyfile for XML output, converting Doxygen XML into Zensical-ready Markdown reference pages, wiring Fortran/C/C++ API docs into Diataxis Reference sections, or automating Doxygen + Zensical builds in GitHub Actions.
---

# Doxygen to Zensical Integration

Generate clean, searchable Fortran, C, and C++ API reference documentation from Doxygen XML and publish it natively inside a Zensical site (without needing Sphinx/Breathe or unsupported third-party MkDocs plugins).

## Why XML-to-Markdown Instead of `mkdoxy`

Zensical does not execute arbitrary third-party MkDocs plugins (such as `mkdoxy`). Generating Doxygen XML (`GENERATE_XML = YES`) and running a deterministic pre-build converter (`doxygen_xml_to_md.py`) into `docs/reference/api/` keeps the pipeline fast, version-controlled, CI-friendly, and 100% compatible with Zensical's Rust core and built-in search.

## When to Use

- Documenting Fortran (`.f90`, `.F90`, `.f`, `.F`), C (`.c`, `.h`), or C++ (`.cpp`, `.hpp`) scientific/HPC codebases inside a Zensical site.
- Replacing a legacy Sphinx + Breathe + Doxygen stack with Zensical.
- Setting up an automated CI pipeline that runs Doxygen, converts XML to Markdown, and builds/deploys the Zensical site to GitHub Pages.

## Steps

### 1. Configure `Doxyfile` for XML Output

Copy `templates/Doxyfile.txt` to `docs/Doxyfile` (or repository root) and customize:

1. Set `PROJECT_NAME`, `INPUT` (e.g., `src/ include/`), and `OUTPUT_DIRECTORY = build/doxygen`.
2. Enable `GENERATE_XML = YES` and `XML_OUTPUT = xml` (disable `GENERATE_HTML = NO` and `GENERATE_LATEX = NO` unless you also want standalone Doxygen HTML).
3. For **Fortran** codebases (e.g., NOAA-EMC / UFS models), set `OPTIMIZE_FOR_FORTRAN = YES` and include `*.f90 *.F90 *.f *.F` in `FILE_PATTERNS`.
4. For **C/C++** codebases, set `OPTIMIZE_OUTPUT_FOR_C = YES` (for pure C) and configure `PREDEFINED` for any compiler or framework macros that confuse Doxygen.

### 2. Convert Doxygen XML to Zensical Markdown

Install `defusedxml` in the Python environment (`python3 -m pip install defusedxml`). Copy `templates/doxygen_xml_to_md.py` to `scripts/doxygen_xml_to_md.py` and run:

```bash
doxygen docs/Doxyfile
python3 scripts/doxygen_xml_to_md.py \
  --xml-dir build/doxygen/xml \
  --out-dir docs/reference/api \
  --clean
```

The converter generates:
- `docs/reference/api/index.md` — Module/class/file API index table.
- One clean Markdown page per compound (module, class, struct, namespace, or file) with YAML front matter, brief/detailed descriptions, parameter tables (including directions `[in]`/`[out]`/`[inout]` and `@param` descriptions), and return values (`@return` / `@retval`).

### 3. Wire into `zensical.toml` and `.gitignore`

1. Add `docs/reference/api/` to `.gitignore` if you generate API docs dynamically in CI (recommended so PR diffs stay clean), OR commit them if contributors preview without Doxygen installed.
2. Add the API section to `nav` in `zensical.toml` (or let `awesome-nav` discover `docs/reference/api/`).
3. Run `zensical serve` to verify search indexing, code blocks, and cross-links.

### 4. Automate in GitHub Actions

Copy `templates/doxygen-zensical-ci.yml` to `.github/workflows/docs.yml`. It installs `doxygen` (and `graphviz` if call graphs are enabled), runs Doxygen -> `doxygen_xml_to_md.py` -> `zensical build`, and deploys to GitHub Pages.

## Gotchas

- **Fortran preprocessing macros:** Fortran `.F90` files with `#ifdef` blocks require `ENABLE_PREPROCESSING = YES` and `MACRO_EXPANSION = YES` in `Doxyfile` so Doxygen does not drop conditional interfaces.
- **Unescaped `<` / `>` in C++ templates:** C++ template signatures like `std::vector<double>` inside Markdown prose can be misinterpreted as raw HTML tags. Always wrap signatures in backticks (`` `std::vector<double>` ``) or fenced code blocks—`templates/doxygen_xml_to_md.py` handles this automatically.
- **Stale generated files:** Always pass `--clean` when running `doxygen_xml_to_md.py` so deleted modules or classes do not leave orphaned Markdown pages behind.
