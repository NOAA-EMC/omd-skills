---
name: zensical
description: Configure, author, migrate, and deploy documentation sites with Zensical (the Rust and Python static site generator from the Material for MkDocs team). Use when setting up zensical.toml, scaffolding sites with zensical new, migrating from MkDocs or Material for MkDocs, configuring Python Markdown extensions, admonitions, content tabs, navigation, awesome-nav, mkdocstrings, or GitHub Actions deployments.
---

# Zensical

Build, configure, migrate, and maintain static documentation sites using Zensical, the Rust-and-Python static site generator created by the Material for MkDocs team.

## When to Use

- Scaffolding a new documentation site (`zensical new`) or writing `zensical.toml` from scratch.
- Migrating an existing MkDocs or Material for MkDocs project (`mkdocs.yml`) to Zensical (`zensical.toml`), including plugin and theme compatibility checks.
- Authoring technical Markdown using Zensical and Python Markdown extensions (admonitions, content tabs, code blocks, annotations, Mermaid diagrams, tooltips, grids, and cards).
- Configuring navigation, `awesome-nav` (`.nav.yml`), `mkdocstrings` API documentation, or multi-variant builds (`zensical.directives` and `catalog.toml`).
- Setting up local live preview (`zensical serve`), static builds (`zensical build`), or CI/CD deployment to GitHub Pages.

## Steps

### 1. Choose the Entry Path

Determine whether the project is greenfield or migrating from MkDocs:

- **Greenfield site:** Initialize with `zensical new .` (creates `zensical.toml`, `docs/index.md`, `docs/markdown.md`, and `.github/workflows/docs.yml`). Note that `zensical new` errors if `zensical.toml` already exists, while leaving other existing files untouched.
- **Gradual MkDocs migration:** Keep `mkdocs.yml` intact first. Zensical natively reads `mkdocs.yml` and preserves `docs_dir` and `site_dir`, allowing side-by-side validation (`zensical build` vs. `mkdocs build`) before converting configuration to `zensical.toml`.

### 2. Configure `zensical.toml`

Place `zensical.toml` at the repository root under the `[project]` scope. Only `site_name` is strictly required, though `site_url` should be set for instant navigation, instant previews, and custom 404 pages.

See `references/zensical-toml-reference.md` for complete TOML syntax, theme palette setup, plugin arrays (`[[project.plugins]]`), and MkDocs compatibility rules.

Key TOML rules to enforce:

1. **Plugins use array-of-tables syntax:** Configure plugins as `[[project.plugins]]` entries (not `[project.plugins]`) so multiple instances (e.g., two blogs or optimize passes) are valid TOML.
2. **Theme variants:** Set `variant = "classic"` under `[project.theme]` when migrating an existing Material for MkDocs site with custom CSS/JS; use `"modern"` (default) for new sites.
3. **Markdown extensions:** Configure under `[project.markdown_extensions]` (e.g., `admonition = {}`, `attr_list = {}`, `md_in_html = {}`, `tables = {}`, `footnotes = {}`, `toc.permalink = true`).
4. **File visibility controls:** Use `exclude_docs`, `draft_docs` (visible in `zensical serve` with a draft banner, excluded from `zensical build`), and `not_in_nav` (built and searchable, hidden from auto-generated nav). Note that `not_in_nav` does not apply when using `awesome-nav`; control visibility in `.nav.yml` instead.

### NOAA / NWS OMD branding

For an OMD documentation site where NOAA/NWS branding is requested or mandated, apply `templates/noaa-branding/README.md` and its reusable logo, override, and stylesheet files. The home page uses the generic agency hero above the navigation; inner pages use the slim agency bar in the same position. Keep the site name in the normal theme navigation. Merge existing branding and theme settings deliberately. Verify the requested assets exist and load; if official downloads are blocked, report the actual source and use approved supplied assets when available. Do not claim missing files are installed.

### 3. Author Content with Python Markdown Extensions

Apply clean, semantic Zensical authoring patterns:

- **Relative links only:** Always link between pages using relative `.md` paths (`[Guide](../how-to/deploy.md)`) so links resolve across local previews, subdirectories, and production `site_url` paths.
- **Avoid `README.md` + `index.md` collisions:** Both convert to `index.html`; having both in the same directory produces undefined behavior. Standardize on `index.md`.
- **Page title precedence:** Zensical resolves navigation titles in order: (1) explicit title in `nav`, (2) `title` in YAML front matter, (3) first `# H1` heading, (4) filename stem.
- **Admonitions and callouts:** Enable `admonition` and `pymdownx.details` for collapsible `??? note "Title"` and standard `!!! warning` blocks.
- **Content tabs:** Enable `pymdownx.tabbed = { alternate_style = true }` for synchronized multi-language or multi-platform tabs (`=== "Python"`, `=== "Fortran"`).
- **Code annotations and highlighting:** Enable `pymdownx.highlight` and `pymdownx.superfences` (including custom fences for Mermaid diagrams).

### 4. Validate and Deploy

1. **Local preview:** Run `zensical serve` (binds to `localhost:8000` by default, configurable via `dev_addr`).
2. **Production build:** Run `zensical build` to output static HTML/CSS/JS to `site/` (`site_dir`).
3. **Reviewer access:** Confirm the preview URL is reachable from the reviewer’s device. `localhost` on a remote workspace is not the reviewer’s localhost, and an unzipped multi-file site is not a reliable interactive Safari/Brave preview on iOS. Prefer an authorized hosted preview or a verified forwarded URL. If unavailable, provide screenshots or a bookmarked PDF as a static review fallback, clearly state its limitations, and keep the interactive review outstanding.
4. **CI/CD deployment:** For GitHub Pages, use official GitHub Actions (`actions/configure-pages`, `actions/upload-pages-artifact`, `actions/deploy-pages`) after running `zensical build`, because `mkdocs gh-deploy` is not provided in Zensical.

## Gotchas

- **CLI flag differences from MkDocs:** Zensical does not support `--theme`, `--use-directory-urls`, `--site-dir`, `gh-deploy`, or `get-deps` on the CLI. Configure `variant`, `use_directory_urls`, and `site_dir` in `zensical.toml`, and declare dependencies in `pyproject.toml`.
- **Unsupported MkDocs plugins:** Zensical runs built-in Rust/Python replacements for supported plugins (`api-autonav`, `autoapi`, `autorefs`, `awesome-nav`, `blog`, `callouts`, `exclude`, `gh-admonitions`, `git-revision-date-localized`, `glightbox`, `include-markdown`, `literate-nav`, `llmstxt`, `macros`, `markdown-exec`, `meta`, `mike`, `minify`, `mkdocstrings`, `offline`, `optimize`, `privacy`, `redirects`, `rss`, `search`, `section-index`, `social`, `table-reader`, `tags`, `video`). It does NOT execute arbitrary third-party MkDocs plugins (such as `gen-files` or `open-in-new-tab`).
- **MiniJinja template overrides:** Zensical renders templates with MiniJinja rather than Python Jinja2. Template overrides in `custom_dir` cannot call arbitrary Python functions; use supported MiniJinja filters/tests and extend `main.html`.
- **`uv` symlink mode:** Zensical does not support `uv`'s symlink installation mode due to theme asset packaging; install with standard `uv add --dev zensical` or `pip install zensical` in a virtual environment.
- **Symbolic links:** Zensical only follows symlinks whose targets reside inside a watched directory (`watch = [...]` in `zensical.toml`).
