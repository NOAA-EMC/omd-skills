# Zensical Configuration & Migration Reference

## Complete `zensical.toml` Starter Template

```toml
[project]
site_name = "Project Documentation"
site_url = "https://org.github.io/project/"
site_description = "Technical documentation built with Zensical."
docs_dir = "docs"
site_dir = "site"
use_directory_urls = true

# Optional: exclude, draft, or hide files from auto-nav
# exclude_docs = """
# *.tmp
# internal/**
# """
# draft_docs = """
# drafts/**
# """

[project.theme]
# Use "modern" for new sites, or "classic" when migrating Material for MkDocs CSS/JS
variant = "modern"
language = "en"
# custom_dir = "overrides"
features = [
  "navigation.instant",
  "navigation.tabs",
  "navigation.sections",
  "navigation.indexes",
  "navigation.expand",
  "navigation.footer",
  "toc.follow",
  "search.suggest",
  "content.code.copy",
  "content.tabs.link",
]

# OS-aware Light / Dark / System palette toggle
[[project.theme.palette]]
media = "(prefers-color-scheme)"
toggle.icon = "lucide/sun-moon"
toggle.name = "Switch to light mode"

[[project.theme.palette]]
media = "(prefers-color-scheme: light)"
scheme = "default"
toggle.icon = "lucide/sun"
toggle.name = "Switch to dark mode"

[[project.theme.palette]]
media = "(prefers-color-scheme: dark)"
scheme = "slate"
toggle.icon = "lucide/moon"
toggle.name = "Switch to system preference"

[project.markdown_extensions]
abbr = {}
admonition = {}
attr_list = {}
def_list = {}
footnotes = {}
md_in_html = {}
tables = {}
toc = { permalink = true }

[project.markdown_extensions.pymdownx.details]
[project.markdown_extensions.pymdownx.highlight]
anchor_linenums = true
[project.markdown_extensions.pymdownx.inlinehilite]
[project.markdown_extensions.pymdownx.snippets]
check_paths = true
[project.markdown_extensions.pymdownx.superfences]
custom_fences = [
  { name = "mermaid", class = "mermaid", format = "pymdownx.superfences.fence_code_format" }
]
[project.markdown_extensions.pymdownx.tabbed]
alternate_style = true

# Plugins MUST be configured as [[project.plugins]] array entries
[[project.plugins]]
search = {}

# Optional: Python API documentation via mkdocstrings
# [[project.plugins]]
# mkdocstrings = { default_handler = "python" }
```

## MkDocs (`mkdocs.yml`) to Zensical (`zensical.toml`) Migration Checklist

1. **Test first without converting:** Run `zensical build` in the existing repository while `mkdocs.yml` is still present.
2. **Audit plugins:** Check every entry under `plugins:` in `mkdocs.yml` against Zensical's built-in plugin replacements:
   - **Supported built-ins:** `api-autonav`, `audio`, `autoapi`, `autorefs`, `awesome-nav`, `blog`, `callouts`, `exclude`, `gh-admonitions`, `git-revision-date-localized`, `glightbox`, `include-markdown`, `literate-nav`, `llmstxt`, `macros`, `markdown-exec`, `markdownextradata`, `meta`, `meta-descriptions`, `mike`, `minify`, `mkdocstrings`, `nav-weight`, `offline`, `optimize`, `privacy`, `redirects`, `rss`, `search`, `section-index`, `social`, `table-reader`, `tags`, `video`.
   - **Unsupported:** `gen-files`, `open-in-new-tab`, and custom third-party MkDocs plugins that hook into Python build events. Replace `gen-files` scripts with pre-build generation steps in CI or `zensical.directives` (`@use`, `@if`, `@var`).
3. **Convert YAML to TOML:**
   - Top-level keys (`site_name`, `site_url`, `nav`, `extra_css`, `extra_javascript`) move under `[project]`.
   - `theme:` moves under `[project.theme]`; `theme.palette` list items become `[[project.theme.palette]]`.
   - `plugins:` list items become `[[project.plugins]]`.
   - `markdown_extensions:` entries move under `[project.markdown_extensions]`.
4. **Verify template overrides:** If `custom_dir` overrides HTML templates, confirm all blocks use MiniJinja-compatible syntax (no arbitrary Python calls) and inherit from `main.html`.

## GitHub Actions Workflow (`.github/workflows/docs.yml`)

```yaml
name: Build and Deploy Docs
on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: false

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Install Zensical
        run: pip install zensical
      - name: Build static site
        run: zensical build
      - uses: actions/upload-pages-artifact@v3
        with:
          path: site

  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - id: deployment
        uses: actions/deploy-pages@v4
```
