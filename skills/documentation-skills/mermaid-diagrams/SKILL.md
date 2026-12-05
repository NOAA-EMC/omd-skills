---
name: mermaid-diagrams
description: Author, style, validate, and export production-quality Mermaid diagrams for Zensical documentation, GitHub Markdown, and technical notes/PDFs. Use when creating architecture flowcharts, sequence diagrams, state machines, class diagrams, ER diagrams, Gantt timelines, or lightweight XY charts; applying NOAA/Section 508 colorblind-safe dual-theme styling; adding accTitle/accDescr accessibility metadata; debugging Mermaid syntax errors; or configuring mmdc CI validation and SVG/PNG/PDF export.
---

# Mermaid Diagrams

Create crisp, accessible, dual-theme (light and dark mode) Mermaid diagrams that render reliably across Zensical, GitHub Markdown, and static SVG/PNG/PDF exports for technical notes and publications.

## When to Use

- Drawing system architectures, coupled Earth System Model (ESM) data flows, MPI/coupler interactions, workflow state machines, module hierarchies, data schemas, or project charter Gantt charts.
- Upgrading ad-hoc or hard-to-read Mermaid diagrams to match a consistent, colorblind-safe, light/dark-compatible style guide.
- Adding Section 508 / WCAG accessibility metadata (`accTitle`, `accDescr`) and text alternatives to diagrams.
- Fixing Mermaid parser crashes (unquoted punctuation, `end` keyword collisions, broken subgraphs, or ELK vs. Dagre layout issues).
- Setting up automated `mmdc` (`@mermaid-js/mermaid-cli`) validation in CI or exporting crisp SVG, 300-DPI PNG, or cropped PDF figures for LaTeX/Word tech notes.

## Steps

### 1. Choose the Right Diagram Type

Never default every visual to `flowchart TD`. Select the Mermaid diagram type that matches the underlying relationship:

| Concept to Communicate | Mermaid Type | Direction / Layout |
| :--- | :--- | :--- |
| System architecture, model coupling, data pipelines | `flowchart LR` (or `TB` for layers) | `layout: elk` for dense graphs |
| MPI handshakes, coupler calls, CI/API message order | `sequenceDiagram` | Left-to-right lifelines |
| Forecast cycling, job scheduler states, lifecycles | `stateDiagram-v2` | Top-to-bottom or LR |
| Fortran derived types, Python/C++ class interfaces | `classDiagram` | Top-to-bottom inheritance |
| Config, metadata, or database schema cardinality | `erDiagram` | Automatic |
| Project charters, milestones, release roadmaps | `gantt` | Chronological bars |
| Quick benchmark or scaling trend sketch | `xychart-beta` | Bar/line (see caveat below) |

**When NOT to use Mermaid:** For publication-grade scientific plots (maps, vertical profiles, error bars, multi-panel verification scorecards, log-scale scaling curves), use Matplotlib, Cartopy, or Plotly instead of `xychart-beta`.

Consult `references/diagram-templates.md` for copy-pasteable starter templates for every diagram type above.

### 2. Apply the Production Style Guide

Follow `references/style-guide.md` so every diagram works in both light mode and Zensical `slate` / GitHub dark mode, as well as monochrome printouts:

1. **Enforce density budgets:** Keep a single diagram to 12-15 nodes and at most 3-4 `subgraph` containers. Split larger architectures into an overview diagram plus per-subsystem detail diagrams.
2. **Use semantic shapes + redundant encoding:** Never rely on color alone. Pair shape, border style, and color consistently:
   - `[Rectangle]` (`class core`): primary model, solver, or compute process.
   - `[[Subroutine]]` (`class coupler`): mediator, coupler, or orchestrator.
   - `[(Cylinder)]` (`class data`): NetCDF, GRIB2, checkpoint, or database storage.
   - `([Stadium])` (`class external`): entry/exit triggers, users, or external inputs (dashed border).
   - `{Diamond}` (`class decision`): branching decision, phase gate, or QC check.
   - `[/Parallelogram/]` (`class warning`): critical path constraint, fault state, or error handler.
3. **Use dual-theme, colorblind-safe `classDef` pairs:** Always specify explicit `fill`, `stroke`, AND `color` (text color) together on every `classDef` so contrast stays >= 4.5:1 (WCAG AA) regardless of whether the surrounding page is white or dark slate. Never use bare `fill:#ffffff` without setting a dark `color`.
4. **Keep labels crisp:** Use 2-4 word titles with `<br/>` for compact 2-line labels (e.g., `FV3["FV3 Atmospheric Core<br/>(C96 Cubed-Sphere)"]`). Label branching edges with meaningful outcomes (`"Converged"` / `"Diverged"`) rather than bare `"Yes"` / `"No"`.

### 3. Add Section 508 Accessibility & Visible Context

Every production diagram MUST include both Mermaid accessibility directives and a brief visible caption or prose explanation:

1. Add `accTitle:` and `accDescr:` immediately below the diagram declaration **without** a `%%` prefix (lines starting with `%%` are comments and are silently ignored by Mermaid).
2. Describe *meaning and flow* in `accDescr`, not visual appearance ("Coupled forecast flow from initialization through atmospheric-ocean exchange to NetCDF output", never "A blue box pointing to a green box").
3. Pair the diagram with a visible heading or figure caption in Markdown, and expand uncommon acronyms in surrounding prose or via `abbreviations.md`.

### 4. Verify Compatibility Across Targets

- **Zensical:** Enable `pymdownx.superfences` with the custom `mermaid` fence in `zensical.toml` (`format = "pymdownx.superfences.fence_code_format"`).
- **GitHub Markdown:** Avoid bleeding-edge beta syntax if the same file must render identically on GitHub.com and Zensical. Stick to standard `flowchart`, `sequenceDiagram`, `stateDiagram-v2`, `classDiagram`, `erDiagram`, and `gantt`.
- **Static Export (`mmdc`) for Tech Notes / PDFs:** Use `templates/mermaid-config.json` and `templates/puppeteer-config.json` with `@mermaid-js/mermaid-cli`:
  - **Vector SVG (web/Word/Inkscape):** `mmdc -i diagram.mmd -o diagram.svg -c mermaid-config.json -b transparent`
  - **Print-ready 300-DPI PNG (slides/Word):** `mmdc -i diagram.mmd -o diagram.png -c mermaid-config.json -b white -s 3`
  - **Cropped PDF (LaTeX Tech Notes):** `mmdc -i diagram.mmd -o diagram.pdf -c mermaid-config.json -b white -f`

### 5. Validate and Export in CI

Copy `templates/validate_mermaid.py`, `templates/mermaid-config.json`, `templates/puppeteer-config.json`, and `templates/mermaid-ci.yml` into your repository:

1. Run static lints locally: `python3 scripts/validate_mermaid.py docs/`
2. Run full headless render verification via `mmdc`: `python3 scripts/validate_mermaid.py docs/ --render-check --config mermaid-config.json --puppeteer-config puppeteer-config.json`
3. Export publication assets in batch: `python3 scripts/validate_mermaid.py docs/ --export-dir build/figures --format svg --config mermaid-config.json`

## Gotchas

- **`%%accTitle` is silently ignored:** `%%` starts a Mermaid comment. Always write bare `accTitle:` and `accDescr:` (or multi-line `accDescr { ... }`) directly inside the diagram body.
- **Lowercase `end` breaks flowcharts:** Using `end` as a bare node ID (`A --> end`) triggers a syntax error because `end` closes `subgraph` blocks. Capitalize (`End["End"]`) or rename (`Done["Complete"]`).
- **Unquoted punctuation crashes parsers:** Parentheses, brackets, colons, quotes, or slashes inside node labels (e.g., `A[Run (MPI)]`) break Mermaid. Always wrap labels in double quotes (`A["Run (MPI)"]`).
- **Invisible text in dark mode:** Setting `fill:#e0f2fe` without `color:#0f172a` renders light text on a light fill in Zensical `slate` or GitHub dark theme. Always declare `fill`, `stroke`, and `color` together.
- **Linux CI sandbox crashes with `mmdc`:** Headless Chromium fails on Ubuntu GitHub Actions runners unless passed `-p puppeteer-config.json` with `--no-sandbox`.
- **Edge labels with special characters:** Quote edge labels containing parentheses or arrows (`A -->|"dt = 225 s (C96)"| B`).
