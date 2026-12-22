# Design Document: `hpc-fortran-perf`

This document records the architectural conventions for `skills/hpc-fortran-perf/`, mirroring the three-tier progressive-loading architecture of the sibling `hpc-cpp-perf` skill (itself adapted from `intel/intel-performance-skills`) for OMD's Fortran CPU, GPU, and MPI optimization workflows.

## Core Goals

1. **Single Unified Entry Point**: Combine host Fortran CPU optimization patterns, OpenACC/OpenMP-target GPU offload patterns, and distributed MPI patterns under one router so agents never violate the column-major layout contract, copy data per kernel inside a timestep loop, pass non-contiguous sections to MPI/device kernels as if contiguous, or bypass IEEE 754 verification.
2. **Minimal Context Load (3-Tier Progressive Loading)**:
   - **Tier 1 (`SKILL.md`)**: Always loaded; routing, scope boundaries, and MCP guardrails only.
   - **Tier 2 (`triggers/*.md`, `guidelines/new-code.md`)**: Loaded once per task based on input type (GPU profile vs. MPI profile vs. CPU profile vs. source review vs. new code). Separating GPU, MPI, and CPU profile triggers keeps token load tightly scoped to the active bottleneck.
   - **Tier 3 (`patterns/*.md`, `library/*.md`, `references/*.md`)**: Demand-loaded only after a pattern matches.
3. **Standardized 5-Section Pattern Anatomy**: Every `patterns/<name>.md` file contains these sections in exact order:
   1. `## When to apply` (with explicit scope badge: `[Host Fortran]`, `[GPU Offload]`, `[MPI Distributed]`, `[MPI + GPU]`, `[Both]`, or `[Host Fortran + GPU]`)
   2. `## Why this is slow`
   3. `## The fix`
   4. `## Verification`
   5. `## Presenting this to the user`
4. **Two-File Split Rule**: If a pattern's `## The fix` section grows beyond ~150 lines of templates/edge cases, split into `patterns/<name>.md` (detection + root cause + summary) and `patterns/<name>-impl.md` (full implementation templates).

## Pattern Naming Convention

- **MPI-specific patterns** are prefixed with `mpi-` (as in the sibling skill).
- **GPU-offload-specific patterns** are prefixed with `gpu-` (`gpu-data-movement.md`, `gpu-kernel-launch-overhead.md`).
- **Host Fortran patterns** keep descriptive names, several retaining sibling filenames where the concept transfers directly (`parallel-accumulator.md`, `false-sharing.md`, `library-version-upgrade.md`).
- **Shared cross-cutting modules** live in `library/`:
  - `library/portability-guardrails.md` - used by all `gpu-*` and directive-based patterns.
  - `library/mpi-gpu-aware.md` - used by all `mpi-*` patterns (Fortran binding, stack flags, `nsys --trace=mpi`, OSU checks, rank/GPU binding).
  - `library/fp-repro-checks.md` - used by all patterns that touch arithmetic evaluation order, MPI collective reduction trees, or compiler flags.
  - `library/compiler-and-vectorization.md` - used by `simd-vectorization-blockers.md`, `parallel-accumulator.md`, and `library-version-upgrade.md` (replaces the sibling's `cpu-dispatch.md`; Fortran has no portable runtime ISA dispatch).

When adding a new pattern:

1. Copy/adapt the pattern file into `patterns/<name>.md` with an explicit scope badge and IEEE 754 note.
2. Add one row and confirmation paragraph to the matching `triggers/*.md` file(s) (and `guidelines/new-code.md` if applicable).
3. Run `scripts/validate-skill.py` and `make verify-new-skill` before opening the PR.
