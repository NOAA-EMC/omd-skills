# Mermaid Production Style Guide (NOAA / Section 508 / Dual-Theme)

This style guide ensures every Mermaid figure in documentation, GitHub READMEs, and exported technical notes is visually cohesive, legible in both light and dark modes, accessible under Section 508 / WCAG 2.1 AA, and readable in monochrome printouts.

---

## 1. Dual-Theme, Colorblind-Safe Palette

Always set `fill`, `stroke`, and `color` explicitly on every `classDef`. Because each node carries its own high-contrast background and foreground text pair (>= 4.5:1 WCAG AA contrast), nodes remain legible on both light pages (`#FFFFFF`) and dark slate pages (`#1E2129` / `#0D1117`).

| Semantic Class | Role / Meaning | Fill | Stroke | Text Color | Contrast | Shape & Border Pairing |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `core` | Primary model, solver, compute step | `#0B4F6C` | `#083347` | `#FFFFFF` | ~8.8:1 | `[Rectangle]`, solid `2px` |
| `coupler` | Coupler, mediator, orchestrator, API | `#0F6B66` | `#094440` | `#FFFFFF` | ~6.2:1 | `[[Subroutine]]`, solid `2px` |
| `data` | NetCDF, GRIB2, checkpoint, database | `#E8F1F5` | `#0B4F6C` | `#0F172A` | ~14.0:1 | `[(Cylinder)]`, solid `1.5px` |
| `external` | External system, user, upstream feed | `#F3F4F6` | `#475569` | `#0F172A` | ~15.0:1 | `([Stadium])`, dashed `5 3` |
| `decision` | Branch, phase gate, QC/validation | `#FEF3C7` | `#B45309` | `#1E293B` | ~13.0:1 | `{Diamond}`, solid `2px` |
| `warning` | Critical constraint, error, fault state | `#FEE2E2` | `#B91C1C` | `#7F1D1D` | ~8.5:1 | `[/Parallelogram/]`, solid `2px` |

### Reusable `classDef` Block (Paste at Bottom of Flowcharts)

```mermaid
    classDef core fill:#0B4F6C,stroke:#083347,color:#FFFFFF,stroke-width:2px
    classDef coupler fill:#0F6B66,stroke:#094440,color:#FFFFFF,stroke-width:2px
    classDef data fill:#E8F1F5,stroke:#0B4F6C,color:#0F172A,stroke-width:1.5px
    classDef external fill:#F3F4F6,stroke:#475569,color:#0F172A,stroke-width:1.5px,stroke-dasharray: 5 3
    classDef decision fill:#FEF3C7,stroke:#B45309,color:#1E293B,stroke-width:2px
    classDef warning fill:#FEE2E2,stroke:#B91C1C,color:#7F1D1D,stroke-width:2px
```

### Redundant Encoding (Color Vision Deficiency & Monochrome Print)

Never use color alone to distinguish node types or edge statuses:

- **Nodes:** Combine color + shape + border pattern (solid vs. dashed) + concise text tag.
- **Edges:** Combine line style + arrow type + label:
  - Solid arrow (`-->`): primary data or control flow.
  - Dashed arrow (`-.->`): optional, asynchronous, metadata, or feedback path.
  - Thick arrow (`==>`): high-bandwidth or critical-path flow.
  - Bidirectional (`<-->`): coupled two-way exchange (only when symmetric; otherwise use two labeled one-way edges).

---

## 2. Layout & Density Budgets

- **Node budget:** Target **5-12 nodes** (hard soft-cap at **15 nodes**). Beyond 15 nodes, split into one high-level system overview plus linked subsystem diagrams.
- **Subgraph budget:** Maximum **3-4 subgraphs** per diagram, nested at most 2 levels deep.
- **Flow direction:**
  - Use `flowchart LR` for pipelines, time-ordered workflows, and data processing chains (fits widescreen monitors and Zensical content columns cleanly).
  - Use `flowchart TB` for hierarchical layers (e.g., application -> mediator -> hardware) or narrow PDF columns.
- **ELK vs. Dagre layout:**
  - Mermaid v12+ uses `layout: elk` by default, which dramatically reduces edge crossings in coupled model architectures.
  - For deterministic layout across older and newer Mermaid renderers, declare layout explicitly via YAML front matter when needed:
    ```yaml
    ---
    config:
      layout: elk
    ---
    ```
  - If a simple 4-node tree looks overly boxy in ELK, switch to `layout: dagre`.

---

## 3. Typography & Labeling Standards

- **Quote every non-trivial label:** Always wrap labels containing spaces, parentheses, colons, hyphens, or slashes in double quotes: `FV3["FV3 Core (C96)"]`.
- **2-4 words per line:** Break subtitles onto a second line with `<br/>` (`CMEPS["CMEPS Mediator<br/>(ESMF/NUOPC)"]`). Never put multi-sentence paragraphs inside nodes.
- **Meaningful edge labels:** Write concrete artifacts or conditions (`"Surface Fluxes"`, `"Status == 0"`, `"Diverged"`), never vague labels (`"data"`, `"next"`, `"yes"`).
- **Consistent node IDs:** Use short alphanumeric IDs (`FV3`, `MOM6`, `RST_OUT`) without hyphens or reserved keywords (`end`, `subgraph`, `class`, `style`).

---

## 4. Section 508 Accessibility Checklist

Every production Mermaid diagram MUST pass all five checks:

1. **`accTitle:` present (no `%%` prefix):** Concise, unique figure title identifying the subject (not `"Diagram"` or a filename).
2. **`accDescr:` present (no `%%` prefix):** 1-3 sentences describing the starting point, main components, key relationships, and outcomes in domain terms (not colors/shapes). Use `accDescr { ... }` for multi-line descriptions.
3. **Visible heading or caption:** Place a Markdown heading or italicized figure caption (`*Figure 1: Coupled atmosphere-ocean exchange through CMEPS.*`) adjacent to the diagram.
4. **Prose companion:** Summarize the key architectural takeaway in surrounding text so screen-reader users and scanners do not rely solely on SVG navigation.
5. **Contrast & zoom:** All custom fills pair explicit foreground `color` meeting >= 4.5:1 contrast, and text stays legible at 200% zoom (enforced via density budgets).

---

## 5. Publication Export Presets (`mmdc`)

Use `@mermaid-js/mermaid-cli` (`mmdc`) with `templates/mermaid-config.json` when embedding diagrams into LaTeX Tech Notes, Word documents, or slide decks:

| Target Artifact | Command | Rationale |
| :--- | :--- | :--- |
| Web / Docs / Inkscape (Vector) | `mmdc -i fig.mmd -o fig.svg -c mermaid-config.json -b transparent` | Infinite sharpness; clean transparent canvas |
| PowerPoint / Google Slides / Word | `mmdc -i fig.mmd -o fig.png -c mermaid-config.json -b white -s 3` | 3x scale (~300 DPI) crisp raster on white canvas |
| LaTeX / NOAA Tech Note (PDF) | `mmdc -i fig.mmd -o fig.pdf -c mermaid-config.json -b white -f` | `-f` (`--pdfFit`) crops page to exact bounding box |
| Ubuntu GitHub Actions CI | Add `-p puppeteer-config.json` to any command above | Enables `--no-sandbox` for headless Chromium in containers |
