---
name: sphinx-to-zensical
description: Migrate documentation projects from Sphinx (reStructuredText, MyST, Read the Docs, conf.py, BibTeX, Jupyter notebooks) to Zensical (zensical.toml and Python Markdown). Use when converting .rst files to Markdown, translating Sphinx directives/roles (toctree, autodoc, autosummary, breathe, intersphinx, literalinclude, math, cite, bibliography), migrating nbsphinx or myst-nb notebooks, replacing conf.py with zensical.toml, or migrating scientific/HPC Python, C++, or Fortran docs off Sphinx.
---

# Sphinx to Zensical Migration

Migrate existing Sphinx documentation sites (`.rst`, MyST Markdown, `conf.py`, BibTeX bibliographies, Jupyter notebooks, Read the Docs) to Zensical (`zensical.toml` and Python Markdown) with deterministic syntax conversion, API doc replacement, and redirect preservation.

## When to Use

- Converting a Sphinx repository (`docs/source/conf.py`, `index.rst`, `*.rst`) to Zensical (`zensical.toml`, `docs/`).
- Translating Sphinx directives (`.. toctree::`, `.. note::`, `.. code-block::`, `.. literalinclude::`, `.. math::`, `.. automodule::`, `.. doxygenfunction::`, `.. bibliography::`) into Zensical / Python Markdown equivalents.
- Migrating scientific Sphinx features (`sphinxcontrib-bibtex`, `nbsphinx`, `myst-nb`, `mathjax`, `intersphinx`, `breathe`) to Zensical-compatible pipelines.
- Migrating Read the Docs (`.readthedocs.yaml`) builds to Zensical + GitHub Pages.

## Steps

### 1. Audit the Existing Sphinx Project

Inspect `conf.py`, `requirements.txt` / `pyproject.toml`, and `docs/`:

1. **Capture a Sphinx baseline before converting anything:** Run the repository's normal docs build using its declared dependencies and build command (for example, `make html` from `docs/` or the configured `sphinx-build` command). Save the full output and record every warning and error with its source path and line. Do not fix or attribute these findings to the migration unless they are caused by a conversion change. If the baseline build fails, record that result and continue with independent conversion checks.
2. **Inventory Sphinx extensions:** List every entry in `extensions = [...]` in `conf.py`. Map each to its Zensical replacement (see `references/rst-to-markdown-map.md`).
3. **Inventory source formats and constructs:** Record every page, image, download, and public link target, including assets referenced through links or custom HTML. Count `.rst`, MyST `.md`, `.bib`, and `.ipynb` files; map `.. toctree::` entries and explicit labels; inventory `:ref:`, `:doc:`, API roles, `.. include::` / `.. literalinclude::` snippets, grid/simple tables, and custom roles. This inventory is the checklist for conversion; do not rely only on searching the converted output for RST syntax.
4. **Identify API doc generators:**
   - Python (`sphinx.ext.autodoc`, `autosummary`, `napoleon`) -> `mkdocstrings[python]` + `autorefs`.
   - C/C++/Fortran (`breathe` + Doxygen) -> `doxygen-zensical` pipeline (Doxygen XML -> Markdown -> Zensical).
5. **Capture URL structure:** Record existing public URLs (especially if hosted on Read the Docs) so you can preserve paths or emit `redirects` in `zensical.toml`.

### 2. Convert `conf.py` to `zensical.toml`

Copy `templates/zensical.toml.txt` to `zensical.toml` (and `templates/mathjax.js` to `docs/javascripts/mathjax.js` if math rendering is needed):

1. Map `project`, `html_title`, `copyright`, and `html_theme_options` into `[project]` and `[project.theme]`.
2. Translate `.. toctree::` trees into either explicit `nav = [...]` in `zensical.toml` or directory-level `.nav.yml` files (with the built-in `awesome-nav` plugin).
3. Enable required Python Markdown extensions (`admonition`, `pymdownx.details`, `pymdownx.superfences`, `pymdownx.tabbed`, `pymdownx.arithmatex`, `pymdownx.snippets`, `attr_list`, `md_in_html`, `tables`, `footnotes`).
4. Configure `[[project.plugins]]` for `search`, `autorefs`, and `mkdocstrings` (if migrating Python API docs).

### 3. Convert `.rst` and MyST `.md` Content

Perform conversion systematically (use `pandoc` for bulk `.rst` -> `.md` if large, followed by targeted cleanup for Sphinx-specific constructs). Treat automated output as an intermediate: Pandoc may silently turn Sphinx references into inline code or emit RST grid tables as raw HTML while still producing valid Markdown.

1. **Directives & Admonitions:** Convert `.. note::`, `.. warning::`, `.. tip::`, `.. danger::` into `!!! note`, `!!! warning`, `!!! tip`, `!!! danger` (4-space indented body).
2. **Code & Includes:** Convert `.. code-block:: <lang>` to fenced blocks with the language after the opening fence, and `.. literalinclude:: path` to `--8<-- "path"` (`pymdownx.snippets`).
3. **Cross-references:** Convert every inventoried `:doc:` and `:ref:` to a real relative Markdown link (`[Label](../section/page.md#anchor)`) or a supported `autorefs` reference. Resolve each Sphinx label against the source heading/label inventory and check its destination. Convert `:func:`, `:class:`, `:mod:` to `mkdocstrings` / `autorefs` cross-references (`[my_pkg.my_func][]`). After conversion, compare every source reference with its converted counterpart; confirm it is a link/reference with the intended label and destination. Pandoc can turn unresolved `:ref:` / `:doc:` roles into inline code (for example, `` `aws_setup` ``), so a search for leftover `:ref:` syntax alone is insufficient.
4. **Math:** Convert `.. math::` to `$$ ... $$` and `:math:` to `$ ... $` with `pymdownx.arithmatex` + `docs/javascripts/mathjax.js`.
5. **Tabs & Grids:** Convert `sphinx-design` / `sphinx-tabs` (`.. tab-set::`, `.. grid::`) into `pymdownx.tabbed` (`=== "Tab"`) and Material/Zensical grid cards (`<div class="grid cards" markdown>`).
6. **Rename index files:** Convert `index.rst` -> `index.md` and remove any colliding `README.md` inside `docs/`.
7. **Review converted tables:** Inspect every converted RST simple/grid table. Prefer Markdown tables when the content fits; for complex spans or layouts, use intentional HTML and confirm it is readable in the rendered page. Verify headers, row boundaries, cell text, inline code, and links were preserved. Do not accept raw HTML emitted by Pandoc without checking it; malformed or awkward table output may build without an error.

### 4. Migrate BibTeX Citations (`sphinxcontrib-bibtex`)

Zensical does not run third-party MkDocs plugins such as `mkdocs-bibtex` (unsupported plugins are silently ignored). Choose one of two Zensical-native patterns (details in `references/rst-to-markdown-map.md`):

- **Living `.bib` bibliographies (recommended for scientific repos):** Convert Sphinx `:cite:` / `:cite:p:` / `:cite:t:` (or MyST `{cite}`) to Pandoc citations (`[@key]` / `@key`) in source files and run a pre-build step with `pandoc --citeproc --bibliography=docs/references.bib --csl=style.csl` to emit rendered Markdown citations and reference lists before `zensical build`.
- **Lightweight static references:** Convert citations to Python Markdown footnotes (`[^smith2024]`) and place shared definitions in `docs/includes/references.md`, loaded automatically across pages via `pymdownx.snippets` `auto_append`.

### 5. Migrate Jupyter Notebooks (`nbsphinx` / `myst-nb`)

Zensical does not natively run `mkdocs-jupyter`. Keep notebooks executable while serving clean Markdown in Zensical:

1. Store source notebooks in `notebooks/` outside `docs/` (or add `*.ipynb` to `exclude_docs` in `zensical.toml`).
2. Convert notebooks in a pre-build step (local Makefile and CI before `zensical build`):
   ```bash
   jupyter nbconvert --to markdown      --output-dir docs/tutorials      notebooks/*.ipynb
   ```
   Add `--execute` in CI when the environment can run the notebook kernels to verify tutorials stay working.
3. Confirm extracted figure directories (`<notebook>_files/*.png`) sit alongside the generated `.md` files in `docs/tutorials/` so relative image links resolve cleanly in `zensical build`.
4. Only use post-build `nbconvert --to html` (embedded via iframe or linked directly under `site/`) as an escape hatch when interactive JavaScript outputs (e.g., Plotly or Bokeh) cannot be rendered statically.

### Conversion acceptance record

Before claiming migration complete, record the source revision and a source-to-output inventory covering every source page, landing-page navigation, image, and local link/anchor. For each item record the output destination and status: verified, repaired, pre-existing defect, or unresolved. Render and inspect landing pages as well as content pages; a title-only overview is not equivalent to a source toctree. Resolve original labels against rendered destinations, including labels converted into plain text. Check old public URLs and redirects on the destination host; redirects on a new domain cannot redirect requests to the old domain. If the old host cannot be configured, report the specific unpreserved paths and hosting dependency. Never claim complete preservation based on a clean build or an empty redirects map.

### 6. Validate Build and Links

1. Run `zensical build --strict` and inspect output for missing links, malformed admonitions, or `mkdocstrings` resolution errors. Compare warnings and errors with the recorded Sphinx baseline; report pre-existing Sphinx issues separately from regressions introduced by conversion.
2. Audit built HTML for every inventoried cross-reference and representative table. Confirm references render as anchors with the expected `href` (not inline code), targets exist, and table headers and cells remain readable. A successful Zensical build is not proof that converted references survived: the sample source below can build cleanly even when Pandoc has downgraded Sphinx references to code spans.
3. Run `zensical serve` and inspect representative pages in a browser when available to verify navigation, tables, admonitions, math rendering, code blocks, citations, notebook figures, and search indexing. If a browser is unavailable, inspect the generated HTML and run any project-local link check; state that visual inspection was not performed.
4. Compare the source and output page and asset inventories, including image `src`, image-link `href`, alt text, captions, heading IDs and local targets. Render the landing page and representative inner pages at desktop and mobile widths; check navigation and actual image loads. Treat HTTP errors or absent downloaded assets as unresolved, even when the build passes. Preserve a separate list of pre-existing source defects.
5. For a Diátaxis request, use `diataxis-docs` to map existing content by purpose and identify gaps or mixed pages; conversion alone does not establish four complete pillars.
6. For reviewer handoff, follow the device-accessible preview guidance in `zensical`; a PDF or screenshots are static review artifacts, not an interactive site.
7. If migrating off Read the Docs, add `redirects` entries for renamed paths and configure GitHub Actions deployment + `lychee` link checking (see the `zensical-ci-pages` skill).

## Gotchas

- **Unsupported plugins are silently ignored:** Zensical does not load `mkdocs-bibtex` or `mkdocs-jupyter` and will not throw an error if they are listed in `plugins`. Always replace them with pre-build conversion steps or supported extensions.
- **Pandoc mangles Sphinx roles and tables:** Running raw `pandoc -f rst -t markdown` may strip or break `:ref:`, `:doc:`, `:py:class:`, and `.. toctree::`, convert role targets to inline code, or emit grid tables as raw HTML. Reconcile against the pre-conversion inventory and inspect built HTML; a residual-syntax regex does not detect all these failures.
- **4-space indentation in admonitions and tabs:** Python Markdown requires 4-space indentation inside `!!! note` and `=== "Tab"` blocks; 2-space or 3-space indentation silently breaks rendering.
- **MathJax vs. Arithmatex:** Enabling `pymdownx.arithmatex` with `generic = true` requires `docs/javascripts/mathjax.js` (provided in `templates/mathjax.js`) alongside the MathJax CDN script in `extra_javascript` so instant navigation re-typesets equations.
- **Notebook raw HTML and huge diffs:** Commit source `.ipynb` files (or paired `jupytext` `.py`/`.md` files) and add generated `docs/tutorials/*_files/` to `.gitignore` when converting in CI, or strip execution counts with `nbstripout` so PR diffs remain readable.
- **`intersphinx` replacement:** `mkdocstrings` supports loading Sphinx `objects.inv` inventories via `inventories = ["https://docs.python.org/3/objects.inv"]` under the Python handler options.
