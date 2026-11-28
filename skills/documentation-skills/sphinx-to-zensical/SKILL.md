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

1. **Inventory Sphinx extensions:** List every entry in `extensions = [...]` in `conf.py`. Map each to its Zensical replacement (see `references/rst-to-markdown-map.md`).
2. **Inventory source formats:** Count `.rst`, MyST `.md`, `.bib`, and `.ipynb` files; check for `.. toctree::` hierarchies, `.. include::` / `.. literalinclude::` snippets, and custom roles.
3. **Identify API doc generators:**
   - Python (`sphinx.ext.autodoc`, `autosummary`, `napoleon`) -> `mkdocstrings[python]` + `autorefs`.
   - C/C++/Fortran (`breathe` + Doxygen) -> `doxygen-zensical` pipeline (Doxygen XML -> Markdown -> Zensical).
4. **Capture URL structure:** Record existing public URLs (especially if hosted on Read the Docs) so you can preserve paths or emit `redirects` in `zensical.toml`.

### 2. Convert `conf.py` to `zensical.toml`

Copy `templates/zensical.toml.txt` to `zensical.toml` (and `templates/mathjax.js` to `docs/javascripts/mathjax.js` if math rendering is needed):

1. Map `project`, `html_title`, `copyright`, and `html_theme_options` into `[project]` and `[project.theme]`.
2. Translate `.. toctree::` trees into either explicit `nav = [...]` in `zensical.toml` or directory-level `.nav.yml` files (with the built-in `awesome-nav` plugin).
3. Enable required Python Markdown extensions (`admonition`, `pymdownx.details`, `pymdownx.superfences`, `pymdownx.tabbed`, `pymdownx.arithmatex`, `pymdownx.snippets`, `attr_list`, `md_in_html`, `tables`, `footnotes`).
4. Configure `[[project.plugins]]` for `search`, `autorefs`, and `mkdocstrings` (if migrating Python API docs).

### 3. Convert `.rst` and MyST `.md` Content

Perform conversion systematically (use `pandoc` for bulk `.rst` -> `.md` if large, followed by targeted cleanup for Sphinx-specific constructs):

1. **Directives & Admonitions:** Convert `.. note::`, `.. warning::`, `.. tip::`, `.. danger::` into `!!! note`, `!!! warning`, `!!! tip`, `!!! danger` (4-space indented body).
2. **Code & Includes:** Convert `.. code-block:: <lang>` to fenced blocks (` ```<lang> `), and `.. literalinclude:: path` to `--8<-- "path"` (`pymdownx.snippets`).
3. **Cross-references:** Convert `:doc:` and `:ref:` to standard relative Markdown links (`[Label](../section/page.md#anchor)`). Convert `:func:`, `:class:`, `:mod:` to `mkdocstrings` / `autorefs` cross-references (`[my_pkg.my_func][]`).
4. **Math:** Convert `.. math::` to `$$ ... $$` and `:math:` to `$ ... $` with `pymdownx.arithmatex` + `docs/javascripts/mathjax.js`.
5. **Tabs & Grids:** Convert `sphinx-design` / `sphinx-tabs` (`.. tab-set::`, `.. grid::`) into `pymdownx.tabbed` (`=== "Tab"`) and Material/Zensical grid cards (`<div class="grid cards" markdown>`).
6. **Rename index files:** Convert `index.rst` -> `index.md` and remove any colliding `README.md` inside `docs/`.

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

### 6. Validate Build and Links

1. Run `zensical build` and inspect stderr/stdout for missing links, malformed admonitions, or `mkdocstrings` resolution errors.
2. Run `zensical serve` to visually verify navigation, math rendering, code blocks, citations, notebook figures, and search indexing.
3. If migrating off Read the Docs, add `redirects` entries for renamed paths and configure GitHub Actions deployment + `lychee` link checking (see the `zensical-ci-pages` skill).

## Gotchas

- **Unsupported plugins are silently ignored:** Zensical does not load `mkdocs-bibtex` or `mkdocs-jupyter` and will not throw an error if they are listed in `plugins`. Always replace them with pre-build conversion steps or supported extensions.
- **Pandoc mangles Sphinx roles:** Running raw `pandoc -f rst -t markdown` strips or breaks `:ref:`, `:doc:`, `:py:class:`, and `.. toctree::`. Always run a post-pass or regex audit for leftover `:ref:`, `:doc:`, `.. `, and `::` blocks.
- **4-space indentation in admonitions and tabs:** Python Markdown requires 4-space indentation inside `!!! note` and `=== "Tab"` blocks; 2-space or 3-space indentation silently breaks rendering.
- **MathJax vs. Arithmatex:** Enabling `pymdownx.arithmatex` with `generic = true` requires `docs/javascripts/mathjax.js` (provided in `templates/mathjax.js`) alongside the MathJax CDN script in `extra_javascript` so instant navigation re-typesets equations.
- **Notebook raw HTML and huge diffs:** Commit source `.ipynb` files (or paired `jupytext` `.py`/`.md` files) and add generated `docs/tutorials/*_files/` to `.gitignore` when converting in CI, or strip execution counts with `nbstripout` so PR diffs remain readable.
- **`intersphinx` replacement:** `mkdocstrings` supports loading Sphinx `objects.inv` inventories via `inventories = ["https://docs.python.org/3/objects.inv"]` under the Python handler options.
