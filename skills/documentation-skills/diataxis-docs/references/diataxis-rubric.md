# Diataxis Quality Rubric & Quadrant Templates

## 1. The Compass Diagnostic (Quick Classification)

Ask two questions about any documentation page or section:

1. **Does it inform action (practical steps) or cognition (theoretical knowledge)?**
2. **Does it serve the user while studying (acquiring skill) or while working (applying skill)?**

- **Action + Studying** = **Tutorial**
- **Action + Working** = **How-to Guide**
- **Cognition + Working** = **Reference**
- **Cognition + Studying** = **Explanation**

---

## 2. Quadrant Page Templates

Always include `quadrant:` in YAML front matter so Tier 1 CI (`scripts/diataxis_check.py`) can validate structure and writing rules automatically.

### Tutorial Template (`docs/tutorials/<lesson>.md`)

- **Goal:** Lead a beginner through a concrete, repeatable, working result.
- **Voice:** Assured, encouraging instructor ("We will...", "Run...", "You should see...").
- **Completeness:** Tested prerequisites, single happy path, expected output after each major step, reset/cleanup note if needed, next-step cross-links.

```markdown
---
title: "Tutorial: Run Your First Simulation"
quadrant: tutorial
---

# Tutorial: Run Your First Simulation

In this tutorial, you will set up a minimal test case, run the model locally, and inspect the NetCDF output. By the end, you will have a verified baseline run.

## Prerequisites

- Python 3.11+ and `uv` installed
- 500 MB free disk space

## 1. Initialize the Workspace

Clone the repository and install dependencies:

```bash
git clone https://github.com/org/project.git
cd project
uv sync
```

## 2. Run the Baseline Case

Execute the bundled sample configuration:

```bash
uv run project-cli run --config examples/minimal.toml
```

You should see output ending with:

```text
[INFO] Timestep 10/10 complete
[INFO] Wrote output/baseline.nc (4.2 MB)
Status: COMPLETED
```

Notice that the solver writes diagnostics to `output/baseline.nc` without modifying files under `examples/`.

## 3. Inspect the Generated Fields

Display the variable summary:

```bash
uv run project-cli inspect output/baseline.nc
```

## Next Steps

- **Configure custom runs:** See How to Configure Parallel MPI Execution (`../how-to/mpi-execution.md`, example path).
- **Look up all options:** Read the Configuration Reference (`../reference/configuration.md`, example path).
- **Understand the design:** Read Architecture and Execution Pipeline (`../explanation/architecture.md`, example path).
```

---

### How-to Guide Template (`docs/how-to/<task>.md`)

- **Goal:** Help a competent user accomplish a specific real-world task.
- **Voice:** Direct, practical, imperative ("Configure...", "Set...", "Verify...").
- **Completeness:** Clear scope and preconditions, concrete commands/configs, verification command, troubleshooting for common failure modes.

```markdown
---
title: "How to Configure Parallel MPI Execution"
quadrant: how-to
---

# How to Configure Parallel MPI Execution

This guide shows how to distribute a run across multiple Message Passing Interface (MPI) ranks and tune domain decomposition.

## Prerequisites

- Working installation with an MPI runtime (`srun` or `mpirun`)
- Grid dimensions (`ni`, `nj`) divisible by your target processor layout

## 1. Set Domain Decomposition in `config.toml`

Set `nx` and `ny` so that `nx * ny` equals your total MPI task count:

```toml
[parallel]
nx = 4
ny = 4
halo_width = 2
```

## 2. Launch the Job

=== "Slurm"

    ```bash
    srun --ntasks=16 project-cli run --config config.toml
    ```

=== "OpenMPI"

    ```bash
    mpirun -np 16 project-cli run --config config.toml
    ```

## 3. Verify Rank Distribution

Confirm all 16 ranks initialized cleanly:

```bash
grep "MPI layout" output/run.log
```

Expected output:

```text
[INFO] MPI layout: 4 x 4 (16 ranks), halo_width=2
```

## Troubleshooting

- **`DomainDecompositionError`:** Verify `nx * ny == ntasks` and confirm `ni % nx == 0` and `nj % ny == 0`.
- **Rank 0 hang on exit:** Set `MPICH_OFI_STARTUP_CONNECT=1` on Slurm clusters if collective teardown stalls.

## Related

- Configuration Reference: `[parallel]` (`../reference/configuration.md#parallel`, example path)
```

---

### Reference Template - CLI & YAML/TOML Schema (`docs/reference/<subject>.md`)

- **Goal:** Provide complete, accurate, neutral technical facts mirroring the code structure.
- **Voice:** Austere, matter-of-fact, present tense ("Sets...", "Returns...").
- **Completeness:** Synopsis, every parameter's type, default, units, valid range, and exit codes/errors.

```markdown
---
title: "Configuration Reference"
quadrant: reference
---

# Configuration Reference

Complete specification for `config.toml`.

## `[parallel]`

Controls MPI domain decomposition and halo exchange.

| Key | Type | Default | Units / Range | Description |
| :--- | :--- | :--- | :--- | :--- |
| `nx` | `integer` | `1` | `>= 1`, divides `grid.ni` | Number of MPI subdomains along the X-axis. |
| `ny` | `integer` | `1` | `>= 1`, divides `grid.nj` | Number of MPI subdomains along the Y-axis. |
| `halo_width` | `integer` | `2` | `1..4` grid cells | Number of ghost cells exchanged across subdomain boundaries. |
```

---

### Reference Template - Fortran Namelist (`docs/reference/namelist-<name>.md`)

Tailored for NOAA-EMC / UFS / scientific modeling repositories (`input.nml`, `model_configure`, etc.):

```markdown
---
title: "Namelist Reference: &fv_core_nml"
quadrant: reference
---

# Namelist Reference: `&fv_core_nml`

Specification for the `&fv_core_nml` group in `input.nml` (defined in `src/fv_control.F90`).

## Minimal Example

```fortran
&fv_core_nml
  layout = 4, 4
  npx = 97
  npy = 97
  npz = 127
  k_split = 2
  n_split = 6
/
```

## Parameters

| Variable | Fortran Type | Default | Units / Valid Values | Description |
| :--- | :--- | :--- | :--- | :--- |
| `layout(2)` | `integer(2)` | `1, 1` | `>= 1` per tile | MPI decomposition `(nx, ny)` per cubed-sphere tile. |
| `npx`, `npy` | `integer` | `0` | Odd integer `>= 13` | Number of cell corners along X/Y per tile (cell count + 1). |
| `npz` | `integer` | `0` | `>= 1` | Number of vertical model layers. |
| `k_split` | `integer` | `1` | `>= 1` | Number of vertical remapping substeps per physics timestep. |
| `n_split` | `integer` | `0` | `0` (auto) or `>= 1` | Number of acoustic substeps per `k_split` substep. |

## Validation Rules & Runtime Errors

- **`FATAL: npx must be odd`:** Raised when `mod(npx, 2) == 0`.
- **Rank mismatch:** Total MPI tasks must equal `6 * layout(1) * layout(2)` for global cubed-sphere runs.
```

---

### Explanation Template (`docs/explanation/<topic>.md`)

- **Goal:** Deepen understanding of why the system works the way it does.
- **Voice:** Discursive, analytical, conceptual.
- **Completeness:** Context/problem, mental model (with diagram), design alternatives considered, explicit trade-offs and limitations.

```markdown
---
title: "Architecture and Execution Pipeline"
quadrant: explanation
---

# Architecture and Execution Pipeline

This document explains how data flows through preprocessing, time-stepping, and diagnostic I/O, and why state mutation is isolated from serialization.

## Context & Problem

Coupled Earth System Models frequently suffer from tight coupling between physics parameterizations and file I/O formats. Writing diagnostics inline inside the solver loop blocks compute ranks on filesystem latency.

## Pipeline Overview

```mermaid
flowchart LR
    A[Config & Namelists] --> B[Grid & State Init]
    B --> C[Time-Stepping Solver]
    C --> D[Halo Exchange]
    D --> C
    C --> E[Async Diagnostic I/O]
```

## Design Trade-offs

- **Memory overhead vs. reproducibility:** Retaining immutable boundary snapshots increases peak resident set size (RSS) by ~12%, but guarantees bit-for-bit restart reproducibility across MPI rank layouts.
- **Async I/O ranks vs. compute ranks:** Dedicating write-quilt tasks removes I/O stalls on compute nodes at the cost of reserving 5-10% of allocated cores.
```

---

## 3. Quadrant Smell-Test & Refactoring Table

| Symptom in Existing Docs | Diagnosis | Remediation |
| :--- | :--- | :--- |
| Single `guide.md` or `usage.md` has install steps, 40-row config table, and architecture notes | "Everything Page" anti-pattern | Split across the 4 quadrants with cross-links |
| Tutorial contains "Alternatively, you can..." or a full CLI flag table | Tutorial polluted by How-to/Reference | Cut alternatives; move table to `docs/reference/` and link out |
| Reference page starts with "First, open your terminal and clone..." | Reference polluted by Tutorial/How-to | Extract setup to `docs/how-to/install.md`; keep Reference declarative |
| How-to guide spends 4 paragraphs on numerical scheme history | How-to polluted by Explanation | Move theory to `docs/explanation/`; replace with a 1-sentence link |
| Explanation page embeds copy-paste production deployment commands | Explanation polluted by How-to | Move runbook to `docs/how-to/deploy.md`; keep Explanation conceptual |
| Doc page exists in `docs/` but is unreachable from `zensical.toml` `nav` | Orphaned doc | Wire into `nav` / `.nav.yml` or remove if obsolete |
