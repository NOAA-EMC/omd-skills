# Sphinx to Zensical Syntax & Extension Mapping

## Extension Mapping

| Sphinx Extension | Zensical Equivalent | Notes |
| :--- | :--- | :--- |
| `sphinx.ext.autodoc` / `napoleon` | `mkdocstrings[python]` | Supports Google, NumPy, and Sphinx docstring styles |
| `sphinx.ext.autosummary` | `mkdocstrings` + `autoapi` / `api-autonav` | Auto-generates API reference tree |
| `sphinx.ext.intersphinx` | `mkdocstrings` `inventories` | Reads standard `objects.inv` URLs |
| `sphinx.ext.mathjax` | `pymdownx.arithmatex` + MathJax JS | Set `generic = true` + `docs/javascripts/mathjax.js` |
| `sphinx.ext.todo` | `admonition` (`!!! todo`) or `draft_docs` | Use `draft_docs` to hide drafts in production |
| `sphinx_design` / `sphinx_tabs` | `pymdownx.tabbed` + `attr_list` + `md_in_html` | Supports synced tabs and grid cards |
| `sphinxcontrib.mermaid` | `pymdownx.superfences` custom fence | Built-in Mermaid fence support |
| `sphinxcontrib-bibtex` | `pandoc --citeproc` pre-build OR `footnotes` + `pymdownx.snippets` | `mkdocs-bibtex` is not supported in Zensical |
| `nbsphinx` / `myst-nb` | `jupyter nbconvert --to markdown` pre-build | `mkdocs-jupyter` is not supported in Zensical |
| `breathe` / `exhale` | `doxygen-zensical` skill pipeline | Doxygen XML -> Markdown -> Zensical |
| `sphinx_copybutton` | `content.code.copy` theme feature | Built into Zensical theme |
| `sphinx_rtd_theme` / `furo` | `[project.theme]` (`variant = "modern"`) | Built-in light/dark palette |

## Directive & Role Conversion

### Admonitions
- **Sphinx (rST):**
  ```rst
  .. warning::
     Do not run on login nodes.
  ```
- **Zensical (Markdown):**
  ```markdown
  !!! warning
      Do not run on login nodes.
  ```

### Code Blocks & Line Highlighting
- **Sphinx (rST):**
  ```rst
  .. code-block:: python
     :linenos:
     :emphasize-lines: 2

     import numpy as np
     x = np.zeros(10)
  ```
- **Zensical (Markdown):**
  ````markdown
  ```python linenums="1" hl_lines="2"
  import numpy as np
  x = np.zeros(10)
  ```
  ````

### Literal Includes
- **Sphinx (rST):**
  ```rst
  .. literalinclude:: ../src/config.yaml
     :language: yaml
     :lines: 1-20
  ```
- **Zensical (Markdown with `pymdownx.snippets`):**
  ````markdown
  ```yaml
  --8<-- "src/config.yaml:1:20"
  ```
  ````

### Cross-References
- `:doc:` / `:ref:` -> `[Link Text](../path/to/page.md#section-anchor)`
- `:py:func:` / `:class:` -> `[package.module.MyClass][]` (with `autorefs` + `mkdocstrings`)

### Python API Documentation (`autodoc` -> `mkdocstrings`)
- **Sphinx (rST):**
  ```rst
  .. automodule:: mypkg.solver
     :members:
     :undoc-members:
  ```
- **Zensical (Markdown):**
  ```markdown
  ::: mypkg.solver
      options:
        show_root_heading: true
        members_order: source
  ```

### BibTeX Citations (`sphinxcontrib-bibtex`)

**Pattern A: Pre-build resolution with `pandoc --citeproc` (large/active `.bib` files)**
- Convert Sphinx roles to Pandoc citation syntax:
  - `:cite:p:` / `:cite:` `{key}` -> `[@key]`
  - `:cite:t:` `{key}` -> `@key`
  - `.. bibliography::` -> `## References` (Pandoc appends the formatted bibliography at the end, or at `<div id="refs"></div>`)
- Run before `zensical build`:
  ```bash
  pandoc docs_src/explanation/physics.md     --from=markdown+citations     --to=gfm     --citeproc     --bibliography=docs_src/references.bib     --csl=docs_src/ams.csl     --output=docs/explanation/physics.md
  ```

**Pattern B: Footnotes + `pymdownx.snippets` `auto_append` (lightweight static citations)**
- Cite inline using standard Markdown footnotes: `See the FV3 dynamical core[^putman2007].`
- Store shared definitions once in `docs/includes/references.md`:
  ```markdown
  [^putman2007]: Putman, W. M., and S.-J. Lin (2007). Finite-volume transport on various cubed-sphere grids. *J. Comput. Phys.*, 227(1), 55-78. https://doi.org/10.1016/j.jcp.2007.07.022
  ```
- Enable automatic inclusion in `zensical.toml`:
  ```toml
  [project.markdown_extensions.pymdownx.snippets]
  check_paths = true
  auto_append = ["docs/includes/references.md"]
  ```

### Jupyter Notebooks (`nbsphinx` / `myst-nb`)

- Keep executable `.ipynb` sources in `notebooks/` (outside `docs/`) and convert to Markdown before `zensical build`:
  ```bash
  jupyter nbconvert --to markdown     --output-dir docs/tutorials     notebooks/getting_started.ipynb
  ```
- To execute and verify notebooks in CI before publishing:
  ```bash
  jupyter nbconvert --to markdown --execute     --ExecutePreprocessor.timeout=300     --output-dir docs/tutorials     notebooks/*.ipynb
  ```
- If notebooks live inside `docs/`, add `exclude_docs = "*.ipynb"` in `zensical.toml` so raw JSON notebooks are not copied into `site/`.
