---
name: diataxis-docs
description: Orchestrate, generate, audit, lint, and maintain project documentation following the Diataxis framework (Tutorials, How-to Guides, Reference, Explanation) with two-tier CI automation and Vale prose linting. Use when initializing project documentation (init), auditing docs for code staleness, quadrant drift, tutorial cognitive walkthroughs, or writing quality (audit), reviewing PR documentation impact (review-pr), refactoring mixed-mode docs (update), setting up CI freshness/Vale gates (setup-ci), or generating Zensical-ready documentation trees.
---

# Diataxis Docs

Treat documentation as a first-class engineering artifact built on the Diataxis framework (**Tutorials**, **How-to Guides**, **Reference**, **Explanation**), enforced through high-craft writing standards, tutorial cognitive walkthroughs, and two-tier CI automation.

## When to Use

- **`init`:** Bootstrapping documentation for a new or undocumented repository with a clean Diataxis architecture, Zensical acronym tooltips, and `docs/.diataxis-index.json`.
- **`audit`:** Auditing existing docs across four checks: **code-to-doc accuracy**, **quadrant purity**, **writing craft** (tone, completeness, examples, Vale prose linting), and **tutorial cognitive walkthroughs**.
- **`review-pr`:** Evaluating a pull request or git diff to identify required documentation updates across the four quadrants.
- **`update`:** Refactoring hybrid pages, fixing stale code references, or upgrading prose quality to match Diataxis standards.
- **`setup-ci`:** Installing Tier 1 deterministic freshness/writing/Vale CI checks and optional label-gated Tier 2 AI PR review workflows.

## The Four Diataxis Quadrants

Every documentation page MUST serve exactly one primary quadrant. Never mix modes on the same page; link across quadrants instead.

| Quadrant | User Mode | Orientation | Voice & Tone | What to Exclude |
| :--- | :--- | :--- | :--- | :--- |
| **Tutorials** | Learning (studying) | Practical steps | Assured, encouraging instructor ("We will...", "Run...", "You should see...") | Branching options, edge cases, config tables, deep theory |
| **How-to Guides** | Working (doing) | Practical steps | Direct, concise, imperative recipe ("Configure...", "Set...", "Run...") | Teaching basics from scratch, long conceptual digressions |
| **Reference** | Working (coding/configuring) | Theoretical knowledge | Austere, neutral, encyclopedic present tense ("Sets...", "Returns...") | Opinions, hand-holding walkthroughs, narrative prose |
| **Explanation** | Learning (understanding) | Theoretical knowledge | Discursive, analytical ("Why X uses Y", trade-offs, mental models) | Step-by-step runbooks, exhaustive parameter tables |

Consult `references/diataxis-rubric.md` for quadrant templates (including Fortran namelists and YAML schemas) and refactoring patterns, and `references/writing-craft.md` for tone, completeness, tutorial cognitive walkthroughs, Vale setup, and before/after rewrites.

## Migration handoff

When applying Diátaxis to a converted site, inventory existing pages and map their actual reader purpose to tutorial, how-to, reference, or explanation. Identify mixed-purpose pages and missing pillars, then propose or make the requested content and navigation changes. A format conversion, strict build, or one representative page per category does not establish a complete Diátaxis structure. Report the mapping, gaps, and any content not yet reorganized; do not imply that a pillar exists solely because a similar page was selected for a screenshot.

## Writing Craft Standards (Always Apply)

Apply both **functional quality** (objective accuracy, completeness, consistency) and **deep quality** (reader flow, right voice per quadrant, anticipating user needs) whenever generating or editing docs:

1. **Ban minimizing and hedging words:** Never write "simply", "just", "obviously", "easily", "trivial", "merely", "basically", or "of course". They frustrate readers when steps fail.
2. **Use realistic, copy-pasteable examples:** Replace placeholder names (`foo`, `bar`, `my_var`) with realistic domain identifiers (`fv3_grid.nc`, `dt_atmos = 225`, `npes = 16`). Omit shell `$` prompts in bash blocks so copy buttons work cleanly, tag every fenced block with a language (`bash`, `toml`, `fortran`, `text`), and separate commands from expected output.
3. **Front-load actions and keep rhythm crisp:** Put conditions and verbs first ("If the build fails, inspect `build.log`"). Target under 30 words per sentence in Tutorials and How-to Guides; break 3+ parallel items into lists or tables.
4. **Enforce scientific/HPC completeness:** In Reference docs, always state **type**, **default**, **units**, **valid range**, and **failure/exit behavior** alongside every parameter, namelist key, or CLI flag. Expand domain acronyms on first use per page and enable shared Zensical hover tooltips via `templates/abbreviations.md`.
5. **Preserve link clarity:** Use descriptive relative Markdown links (`See [MPI Decomposition](../how-to/mpi-decomposition.md)`), never "click here" or "this page".

## Workflows

### 1. Discover Project Context (All Modes)

Before writing or auditing docs, inspect the repository:

1. **Detect tooling:** Check for `zensical.toml`, `mkdocs.yml`, `pyproject.toml`, `.vale.ini`, `docs/`, `docs/.diataxis-index.json`, `README.md`, or Sphinx (`conf.py`). Align directory layout and navigation with Zensical when present.
2. **Map codebase surfaces:** Identify CLI commands, public Python/C++/Fortran APIs, Fortran namelists (`*.nml`), YAML/TOML schemas, workflows, and CI scripts.
3. **Inventory existing docs:** Classify every Markdown file into its dominant quadrant and flag hybrid files or stale `code_refs`.

### 2. `init` - Bootstrap Diataxis Documentation

Never create empty placeholder directories filled with "TODO / Coming soon" stubs. Grow organically from real user needs:

1. **Create `docs/index.md`:** Route readers cleanly by intent ("New here? Start with the Tutorial", "Solving a task? See How-to Guides", "Looking up options? Check Reference", "Want design context? Read Explanation").
2. **Generate high-value seed pages** grounded in real source files (never invent flags, symbols, or outputs):
   - Declare `quadrant: tutorial | how-to | reference | explanation` in YAML front matter.
   - Start with one repeatable **Tutorial**, real operational **How-to Guides**, source-verified **Reference** pages (CLI, API, namelists/schemas), and core **Explanation** pages with Mermaid diagrams.
3. **Wire Zensical acronym tooltips:** Copy `templates/abbreviations.md` to `docs/includes/abbreviations.md`, add `abbr = {}` and `pymdownx.snippets` `auto_append = ["docs/includes/abbreviations.md"]` to `zensical.toml`, and add `includes/**` to `exclude_docs`.
4. **Bootstrap freshness tracking:** Create `docs/.diataxis-index.json` (using `templates/diataxis-index.json` or `python3 scripts/diataxis_check.py init-index`) linking each doc page to its backing source files (`code_refs`).
5. **Wire navigation:** Update `zensical.toml` (or `.nav.yml` for `awesome-nav`) so top-level navigation maps cleanly to populated quadrants.

### Evidence and coverage for audits

Create a review inventory mapping each page to its reader task, dominant purpose, and supporting source or an explicit unverified status. Identify title-only navigation pages, duplicated tables of contents, missing routes, and gaps without treating a mixed audience as proof of a mixed purpose. Record claims checked against code with the revision and exact source locations; separate confirmed drift from unverified claims. A missing freshness manifest means automatic drift coverage is unavailable, not that zero pages are stale. Add source references and baseline hashes only after verifying each relationship; report unmapped pages and never manufacture complete coverage. Rank findings by reader impact and propose a concrete check for each repair.

### 3. `audit` - Four-Check Quality Audit

Run deterministic checks first (`scripts/diataxis_check.py check` and `vale docs/` if configured), then perform semantic review:

1. **Code-to-Doc Accuracy:** Verify CLI flags, namelist keys, signatures, defaults, units, and file paths against current code; check `docs/.diataxis-index.json` for drifted `git_oid` hashes; verify relative links resolve.
2. **Quadrant Purity:** Flag Tutorial bloat (tables/options inside tutorials), Reference narrative (setup walkthroughs inside specs), How-to digressions (theory walls inside recipes), and Explanation runbooks (CLI steps inside conceptual docs).
3. **Writing Craft & Completeness:** Check against `references/writing-craft.md` for tone mismatch, minimizing words, vague examples (`foo`/`bar`), missing verification steps, missing units/defaults, unexpanded acronyms, and untagged code blocks.
4. **Tutorial Cognitive Walkthrough:** Trace every Tutorial from top to bottom assuming a clean shell with *only* the stated Prerequisites—flag hidden `module load`/venv assumptions, implicit `cd`/file state, hardcoded cluster paths (`/scratch`, `/lfs/`, `/home/`), missing expected-output checkpoints, premature branching, and non-idempotent re-runs.

### 4. `review-pr` - PR-Scoped Documentation Impact

Given a git diff, branch comparison, or PR description:

1. Run `python3 scripts/diataxis_check.py check` (if configured) to list every doc page whose mapped `code_refs` changed.
2. Classify all changed public surfaces by quadrant impact:
   - New or changed CLI flags, namelists, config schemas, or public APIs -> **Reference** update required.
   - New or altered operational workflow or deployment steps -> **How-to Guide** update.
   - Changed installation, defaults, or onboarding flow -> **Tutorial** verification.
   - New subsystem, solver behavior, or architectural trade-off -> **Explanation** or ADR update.
3. Output exact file paths, concrete Markdown patches, and any `docs/.diataxis-index.json` re-baseline commands. If the change is internal-only, explicitly confirm zero doc impact.

### 5. `update` - Refactor, Rewrite, and Re-baseline

1. Split hybrid pages into single-quadrant pages with explicit cross-links.
2. Update stale parameters, examples, and prose to pass `references/writing-craft.md`, `scripts/diataxis_check.py check`, and Vale (if enabled).
3. Re-baseline verified `code_refs` in `docs/.diataxis-index.json` (`python3 scripts/diataxis_check.py rebaseline <doc_path>`).
4. Validate the site build (`zensical build`) and internal links (`lychee --offline`) before finishing.

### 6. `setup-ci` - Two-Tier CI & Vale Integration

Copy the templates to enable automated freshness, writing-craft, and prose-lint checks without requiring LLM secrets for core gates:

1. **Tier 1 (Deterministic, zero-LLM, every PR):**
   - Copy `templates/diataxis_check.py` to `scripts/diataxis_check.py`.
   - Copy `templates/diataxis-index.json` to `docs/.diataxis-index.json` (or run `python3 scripts/diataxis_check.py init-index`).
   - Copy `templates/diataxis-ci-tier1.yml` to `.github/workflows/docs-diataxis-check.yml`.
   - Checks git blob SHA freshness (`code_refs`), front-matter quadrants, tutorial cognitive-walkthrough heuristics, and writing lints on every PR.
2. **Optional Vale Prose Linting (auto-activates inside Tier 1 CI):**
   - Copy `templates/vale.ini.txt` to `.vale.ini`.
   - Copy `templates/vale-vocab-accept.txt` and `templates/vale-vocab-reject.txt` into `.github/styles/config/vocabularies/NOAA-EMC/accept.txt` and `reject.txt`.
   - `diataxis-ci-tier1.yml` automatically detects `.vale.ini`, caches `.github/styles`, and runs `vale-cli/vale-action@v3` on added PR lines.
3. **Tier 2 (Opt-in AI PR review, label-gated or scheduled):**
   - Copy `templates/diataxis-ci-tier2-ai.yml` to `.github/workflows/docs-diataxis-ai-review.yml`.
   - Triggers only on maintainer-applied `doc-review` label (safe for fork PRs) or weekly audit schedule, skips cleanly at zero token cost if Tier 1 finds no stale docs, and posts advisory PR comments rather than auto-committing to protected branches.

## Gotchas

- **Empty quadrant scaffolding:** Never create empty `tutorials/`, `how-to/`, `reference/`, `explanation/` folders with "Coming soon" stubs.
- **Exclude `docs/includes/` from Zensical output and Vale:** Add `includes/**` to `exclude_docs` in `zensical.toml` and `docs/includes` to `IgnoredPaths` in `.vale.ini` so `abbreviations.md` is appended cleanly without rendering as a standalone page.
- **README duplication:** Keep root `README.md` concise (what the project does, install, minimal quickstart, link to docs) instead of duplicating the `docs/` tree.
- **Invented APIs or outputs:** Never fabricate CLI flags, namelist defaults, units, or terminal outputs. Inspect source files directly.
- **Silent CI auto-commits:** Never configure Tier 2 AI CI jobs to push directly to `main` or developer PR branches; post advisory PR review comments or open draft PRs for human review.
- **Over-fragmenting small tools:** For a small single-script repository, start with clearly labeled pages per quadrant and introduce subdirectories only when content grows.
