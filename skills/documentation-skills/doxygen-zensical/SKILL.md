---
name: doxygen-zensical
description: Integrate Doxygen API documentation (Fortran, C, C++) into a Zensical static documentation site. Use when configuring a Doxyfile for XML output, blanking attribute macros and compiler directives that steal a doc comment, converting Doxygen XML into Zensical-ready Markdown reference pages, wiring Fortran/C/C++ API docs into Diataxis Reference sections, or automating Doxygen + Zensical builds in GitHub Actions.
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

### 1b. Blank attribute macros and directives (optional)

Doxygen attaches a doc comment to the next symbol it parses. An attribute or
function-like macro on its own line is parsed as a symbol and steals the comment,
so the real declaration is left undocumented. Fortran compiler directives can do
the same. Copy `templates/doxygen_preprocess.py` to
`scripts/doxygen_preprocess.py` and enable it in `docs/Doxyfile`:

```make
INPUT_FILTER = "python3 scripts/doxygen_preprocess.py"
```

It covers C, C++, and Fortran with no per-library macro list:

- C/C++: a whole line that is `[[...]]`, `__attribute__((...))`,
  `__declspec(...)`, `_Pragma(...)`, or an all-caps function-like macro such as
  `EXPORT_SYMBOL(name);`.
- Fortran: a whole line starting with `!$`, `!$omp`, `!$acc`, `!DIR$`, `!DEC$`,
  or `!GCC$`. Doxygen 1.18 already attaches a comment across `!$`, `!$acc`, and
  `!DIR$` directives, so blanking them is a guard for versions or configurations
  that do not rather than a fix for a reproduced failure.

Each such line is replaced by spaces of the same length, so line numbers and
column offsets stay identical and every untouched line is byte-identical. The
filter fails open: an unrecognised line is left alone and ends the attachment
window, so code is never removed. A macro that shares its line with the
declaration, as in `MYLIB_API int build(void);`, is left alone because current
Doxygen already attaches the comment there.

Opt-in rather than default because it costs one process per input file.

Trade-off: prose written inside the macro arguments is blanked with the macro and
does not reach the docs.

The technique follows [Unreal-Doxygen](https://github.com/candytaco/Unreal-Doxygen);
no code is reused, because that repository carries no license.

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
- `docs/reference/api/index.md` — grouped API hub: namespaces, types, files, and modules.
- One page per compound (module, class, struct, namespace, or file) with YAML front matter,
  brief and detailed descriptions, an **API summary** table, and **details** sections
  (Types, Attributes, Methods, Functions, Variables) carrying per-member anchors.
- Cross-references: `\ref` targets become relative links between pages and anchors, and
  referenced types render as code spans. Bracketed prose such as `[in]` is escaped so it
  stays text.
- Fortran modules arrive from Doxygen with `kind="namespace"`, so their page is titled
  `(namespace)`; the content is unchanged.

### 3. Wire into `zensical.toml` and `.gitignore`

1. Add `docs/reference/api/` to `.gitignore` if you generate API docs dynamically in CI (recommended so PR diffs stay clean), OR commit them if contributors preview without Doxygen installed.
2. Add the API section to `nav` in `zensical.toml` (or let `awesome-nav` discover `docs/reference/api/`).
3. Run `zensical serve` to verify search indexing, code blocks, and cross-links.

### 4. Automate in GitHub Actions

Copy `templates/doxygen-zensical-ci.yml` to `.github/workflows/docs.yml`. It installs `doxygen` (and `graphviz` if call graphs are enabled), runs Doxygen -> `doxygen_xml_to_md.py` -> `zensical build`, and deploys to GitHub Pages.

## Gotchas

- **Fortran preprocessing macros:** Fortran `.F90` files with `#ifdef` blocks require `ENABLE_PREPROCESSING = YES` and `MACRO_EXPANSION = YES` in `Doxyfile` so Doxygen does not drop conditional interfaces.
- **Unescaped `<` / `>` in C++ templates:** C++ template signatures like `std::vector<double>` inside Markdown prose can be misinterpreted as raw HTML tags. Always wrap signatures in backticks (`std::vector<double>`) or fenced code blocks—`templates/doxygen_xml_to_md.py` handles this automatically.
- **Stale generated files:** Always pass `--clean` when running `doxygen_xml_to_md.py` so deleted modules or classes do not leave orphaned Markdown pages behind.
- **Attribute filter fails open:** `doxygen_preprocess.py` blanks only whole
  lines it recognises as attributes, function-like macros, or directives. Any
  other shape is left in place, so Doxygen still misses that one comment rather
  than losing code.
- **Multi-line macro arguments are not handled:** a macro whose arguments span
  lines is left untouched; keep the whole invocation on one line or wrap it in a
  `PREDEFINED` entry.
- **Filter and `EXPAND_ONLY_PREDEF`:** do not combine the filter with
  `EXPAND_ONLY_PREDEF = YES`; the two address attachment differently and the
  interaction is untested.
