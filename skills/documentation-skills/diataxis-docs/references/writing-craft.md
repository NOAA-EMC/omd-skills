# Technical Writing Craft & Quality Guide

Diataxis organizes *what* goes where. This guide governs *how* each page is written so documentation achieves both **functional quality** (objectively accurate, complete, consistent) and **deep quality** (clear flow, appropriate voice, zero friction).

---

## 1. Functional Quality vs. Deep Quality

| Dimension | What It Means | How to Verify |
| :--- | :--- | :--- |
| **Functional Quality** | Accurate, complete, consistent, up-to-date with code | Automated checks (`diataxis_check.py`), Vale prose linting, source code verification, runnable commands, link checks |
| **Deep Quality** | Effortless flow, right tone for the reader's state of mind, anticipates the next question | Quadrant purity review, Tutorial cognitive walkthrough, before/after prose tightening |

Deep quality depends on functional quality: eloquent prose cannot rescue an outdated CLI flag or wrong default unit. Fix functional accuracy first, then refine flow and voice.

---

## 2. Tone & Voice by Quadrant

Never write all four quadrants in the same tone. Match the reader's cognitive state:

| Quadrant | Pronoun & Tense | Rhythm & Style | Avoid |
| :--- | :--- | :--- | :--- |
| **Tutorials** | First-person plural + second person ("We will...", "Run...", "You should see...") | Patient, reassuring, step-by-step with frequent visible checkpoints | Jargon dumps, branching choices ("or you can..."), apologetic caveats |
| **How-to Guides** | Second-person imperative ("Set...", "Run...", "Verify...") | Brisk, scannable, goal-first; front-load prerequisites and failure recovery | Teaching fundamentals, storytelling, long background essays |
| **Reference** | Neutral third-person present tense ("Sets...", "Controls...", "Returns...") | Dense, uniform, dictionary-like; consistent table columns and phrasing | Conversational filler, opinions ("we recommend"), multi-step tutorials |
| **Explanation** | Analytical, conversational third/first person ("The solver separates...", "Why we chose...") | Flowing prose with diagrams, comparisons, and explicit trade-offs | Imperative command lists, exhaustive flag tables |

---

## 3. Language & Style Rules

### Cut Minimizing and Hedging Words

Eliminate words that trivialize difficulty or dilute clarity:

| Avoid | Why It Hurts | Use Instead |
| :--- | :--- | :--- |
| `simply`, `just`, `easily`, `trivial`, `merely` | Makes users feel incompetent when a step fails | Delete the word; state the action directly |
| `obviously`, `clearly`, `of course`, `basically` | Assumes context the reader may not have | State the reason explicitly or omit |
| `please` (in repeated imperative steps) | Adds noise in technical instructions | Use clean, direct imperatives (`Run`, `Edit`, `Save`) |
| `in order to`, `due to the fact that` | Inflates sentence length without adding meaning | `to`, `because` |

### Front-Load Conditions and Actions

Put the condition before the action so readers scanning the page can skip irrelevant branches immediately:

- **Weak:** `Run zensical build --clean if you see stale navigation entries after renaming files.`
- **Strong:** `If stale navigation entries appear after renaming files, run zensical build --clean.`

### Sentence Length, Paragraphs, and Scannability

- Keep Tutorial and How-to sentences under **25-30 words** where possible.
- Keep paragraphs to **2-4 sentences** (roughly 40-75 words).
- Whenever a sentence lists 3 or more options, flags, or prerequisites, convert it into a bulleted list or table.
- Use **active voice** (`The coupler interpolates surface fluxes` instead of `Surface fluxes are interpolated by the coupler`).

### Terminology & Acronym Discipline (Scientific / HPC)

- Pick one canonical term per concept and use it everywhere (do not alternate between `namelist`, `config file`, and `input deck` for `input.nml`).
- Expand every domain acronym on first use per page: `Finite-Volume Cubed-Sphere (FV3)`, `Message Passing Interface (MPI)`, `Unified Forecast System (UFS)`.
- Match exact symbol casing from code inside backticks (`` `dt_atmos` ``, `` `fv_core_nml` ``).
- For Zensical sites, wire `templates/abbreviations.md` into `pymdownx.snippets` `auto_append` (see Section 7) so every acronym automatically renders with an interactive hover tooltip.

### Descriptive Links & Headings

- **Bad link:** `For more details, click [here](../reference/config.md).`
- **Good link:** `See the [Configuration Reference](../reference/config.md) for all solver options.`
- Use parallel grammatical structure in sibling headings (e.g., all verb phrases in a How-to: `1. Create the Config`, `2. Launch the Job`, `3. Verify Output`).

---

## 4. Designing Gold-Standard Examples

Examples are often the first thing readers look at. Make every example count:

1. **Use realistic domain data, never `foo`/`bar`/`baz`:**
   - Weak: `process_data("foo.nc", param=123)`
   - Strong: `regrid_field("gfs_t00z_f006.nc", target_res_deg=0.25)`
2. **Make shell blocks cleanly copy-pasteable:**
   - Never prefix commands with `$` or `>` inside fenced `bash` blocks (breaks copy buttons).
   - Separate commands (` ```bash `) from expected output (` ```text `) so copying the command does not copy terminal output.
3. **Always tag code fences with a language:**
   - Use `bash`, `python`, `fortran`, `cpp`, `toml`, `yaml`, `json`, `text`, or `mermaid` (never bare ```` ``` ````).
4. **Keep snippets minimal and highlight what changed:**
   - Show only the relevant section rather than 100 lines of boilerplate, and use `hl_lines="3-4"` in Zensical to draw the eye to the exact lines being edited.
   - Prefer live file inclusion (`--8<-- "examples/minimal.toml"`) via `pymdownx.snippets` for tested configs so examples cannot drift from working code.
5. **Show realistic failure/edge examples in How-to & Reference:**
   - Document the exact error string users will search for (e.g., `FATAL: npx must be odd`) paired with its root cause and fix.

---

## 5. Completeness Checklists

### Tutorial Completeness
- [ ] States the exact concrete outcome in the first paragraph.
- [ ] Lists exact prerequisites (tool versions, modules, disk/memory needs, sample data).
- [ ] Follows one safe, repeatable path with zero branching choices.
- [ ] Shows expected output or state verification after every major step.
- [ ] Ends with `## Next Steps` linking to How-to Guides, Reference, and Explanation.

### How-to Guide Completeness
- [ ] Title starts with "How to <specific goal>".
- [ ] States assumed preconditions upfront without re-teaching basics.
- [ ] Uses concrete, non-placeholder commands/configs.
- [ ] Includes a clear **Verification** step proving the task succeeded.
- [ ] Includes a brief **Troubleshooting** section for the 1-3 most likely failures.

### Reference Completeness
- [ ] Mirrors the actual code/CLI/namelist hierarchy.
- [ ] Documents **every** public parameter, flag, or namelist variable (no cherry-picking).
- [ ] Specifies **type**, **default**, **units**, and **valid range/constraints** for every parameter.
- [ ] Documents return values, exit codes, or raised exceptions/fatal errors.
- [ ] Contains zero tutorial steps or editorial opinions.

### Explanation Completeness
- [ ] Frames the problem or constraint that drove the design.
- [ ] Provides a clear mental model (diagram or concrete analogy).
- [ ] Discusses alternatives considered and explicit trade-offs/limitations.
- [ ] Contains zero copy-paste operational runbooks (links to How-to Guides instead).

---

## 6. Tutorial Cognitive Walkthrough Protocol (`audit`)

Experts routinely skip setup steps they perform on autopilot. Whenever auditing or writing a **Tutorial**, trace the page from top to bottom assuming a clean shell that has **only** what is explicitly listed in `## Prerequisites`, and check all six failure modes:

1. **Hidden environment assumptions:** Does any command require an unlisted `module load`, `conda activate`, `uv sync`, compiler toolchain, MPI runtime, or HPC batch allocation (compute node vs. login node)?
2. **Implicit working directory or file state:** Does Step 3 assume the reader is still inside a subdirectory from Step 1, or reference an input/namelist file that was never created or downloaded?
3. **Hardcoded machine or user paths:** Do commands contain cluster-specific paths (`/scratch1/NCEPDEV/...`, `/lfs/h2/...`, `/home/jsmith/...`) instead of portable relative paths or explicit `$WORK_DIR` placeholders?
4. **Missing observable checkpoints:** Are two or more consecutive state-mutating commands run with zero expected-output (` ```text `) blocks? A beginner must see confirmation after each milestone so failures surface early.
5. **Premature branching or tuning:** Does the tutorial pause to explain optional flags, alternative schedulers, or edge-case optimizations? Cut them and link to a How-to Guide or Reference page.
6. **Re-runnability & cleanup:** If the learner runs the tutorial a second time, will `mkdir` or existing `output/` files cause a fatal error? Add `-p` or a brief reset note where needed.

---

## 7. Automated Prose Linting (Vale) & Zensical Acronym Tooltips

### Vale Prose Linter + NOAA-EMC Vocabulary

Pair `scripts/diataxis_check.py` with [Vale](https://vale.sh/) for deeper style-guide enforcement (`Google` + `write-good`) tuned per Diataxis quadrant:

1. Copy `templates/vale.ini.txt` -> `.vale.ini`.
2. Copy `templates/vale-vocab-accept.txt` -> `.github/styles/config/vocabularies/NOAA-EMC/accept.txt`.
3. Copy `templates/vale-vocab-reject.txt` -> `.github/styles/config/vocabularies/NOAA-EMC/reject.txt`.
4. Run locally:
   ```bash
   vale sync
   vale docs/
   ```
5. In CI, `templates/diataxis-ci-tier1.yml` automatically detects `.vale.ini`, caches `.github/styles`, and runs `vale-cli/vale-action@v3` on added PR lines (`filter_mode: added`).

### Shared NOAA-EMC / HPC Acronym Tooltips (`abbr` + `pymdownx.snippets`)

Give readers instant hover definitions for scientific and HPC acronyms without cluttering prose:

1. Copy `templates/abbreviations.md` -> `docs/includes/abbreviations.md`.
2. Configure `zensical.toml`:
   ```toml
   [project]
   exclude_docs = """
   includes/**
   """

   [project.markdown_extensions]
   abbr = {}

   [project.markdown_extensions.pymdownx.snippets]
   check_paths = true
   auto_append = ["docs/includes/abbreviations.md"]
   ```
3. Python Markdown automatically attaches `<abbr title="...">` hover tooltips to matching acronyms across all pages while ignoring fenced and inline code blocks.

---

## 8. Before & After Calibration Examples

### Tutorial Rewrite
- **Weak:**
  > In this tutorial, you can easily run the model. First, simply make sure you have Python and all 40 namelist options understood (see table below). Alternatively, if you want to run on Hera with Slurm, modify `layout` to whatever fits your allocation...
- **Strong:**
  > In this tutorial, you will run a 10-timestep global test case on your workstation and inspect the resulting temperature field.
  >
  > Run the bundled baseline case:
  > ```bash
  > uv run model-cli run --config examples/baseline.toml
  > ```
  > You should see `Status: COMPLETED` and a new file at `output/baseline.nc`.

### Reference Rewrite
- **Weak:**
  > `dt_atmos` is obviously one of the most important settings! We recommend starting around 225, and if you want to change it, open `input.nml` in vim and edit line 14.
- **Strong:**
  > | Variable | Type | Default | Units / Range | Description |
  > | :--- | :--- | :--- | :--- | :--- |
  > | `dt_atmos` | `integer` | `225` | seconds (`> 0`) | Atmospheric physics coupling timestep. Must evenly divide `fhout * 3600`. |

### How-to Rewrite
- **Weak:**
  > Restarting a forecast is an interesting capability that dates back to early operational numerical weather prediction systems where hardware faults were common. In order to restart, you should probably check if files exist in `RESTART/` and then simply edit `warm_start`.
- **Strong:**
  > ## 1. Enable Warm Start in `input.nml`
  >
  > Set `warm_start = .true.` in `&fv_core_nml` and verify checkpoint files exist in `RESTART/`:
  >
  > ```bash
  > ls RESTART/*.fv_core.res.nc
  > ```
  >
  > For details on how restart checkpoints preserve bit-for-bit reproducibility, see Restart Architecture (`../explanation/restarts.md`, example path).
