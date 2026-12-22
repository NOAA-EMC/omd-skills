# Design Document: `hpc-cpp-perf`

This document records the architectural conventions for `skills/hpc-cpp-perf/`, adapting the three-tier progressive-loading architecture of `intel/intel-performance-skills` (`performance-patterns`) for OMD's multi-node CPU + GPU scientific HPC workflows.

## Core Goals

1. **Single Unified Entry Point**: Combine x86 CPU C/C++ optimization patterns, portable Kokkos GPU/CPU patterns, and distributed MPI communication patterns under one router so agents never violate the host/device portability boundary, forget device-to-MPI stream synchronization, or bypass IEEE 754 verification.
2. **Minimal Context Load (3-Tier Progressive Loading)**:
   - **Tier 1 (`SKILL.md`)**: Always loaded; routing, scope boundaries, and MCP guardrails only.
   - **Tier 2 (`triggers/*.md`, `guidelines/new-code.md`)**: Loaded once per task based on input type (GPU profile vs. MPI profile vs. CPU profile vs. source review vs. new code). Separating GPU, MPI, and CPU profile triggers keeps token load tightly scoped to the active bottleneck.
   - **Tier 3 (`patterns/*.md`, `library/*.md`, `references/*.md`)**: Demand-loaded only after a pattern matches.
3. **Standardized 5-Section Pattern Anatomy**: Every `patterns/<name>.md` file contains these sections in exact order:
   1. `## When to apply` (with explicit scope badge: `[Kokkos Portable]`, `[MPI Distributed]`, `[MPI + Kokkos]`, `[Host C++ Only]`, or `[Both]`)
   2. `## Why this is slow`
   3. `## The fix`
   4. `## Verification`
   5. `## Presenting this to the user`
4. **Two-File Split Rule**: If a pattern's `## The fix` section grows beyond ~150 lines of templates/edge cases, split into `patterns/<name>.md` (detection + root cause + summary) and `patterns/<name>-impl.md` (full implementation templates).

## Pattern Naming & Upstream Sync Convention

To keep syncing straightforward with upstream `intel/intel-performance-skills`:

- **Kokkos-specific OMD patterns** are prefixed with `kokkos-` (`kokkos-view-layout.md`, `kokkos-hierarchical-teams.md`, `kokkos-scratch-tiling.md`, `kokkos-register-fusion.md`, `kokkos-sync-and-overlap.md`).
- **MPI-specific OMD patterns** are prefixed with `mpi-` (`mpi-gpu-aware-staging.md`, `mpi-halo-overlap.md`, `mpi-mesh-halo-patterns.md`, `mpi-persistent-partitioned.md`, `mpi-collective-bottlenecks.md`, `mpi-io-and-rank0-serialization.md`, `mpi-thread-safety-and-placement.md`).
- **Intel-derived / unified CPU patterns** retain their upstream filenames (`missing-restrict.md`, `parallel-accumulator.md`, `simd-upconversion.md`, `false-sharing.md`, `per-cpu-stats.md`, `ttas.md`, `mutex-to-rwlock.md`, `missing-vzeroupper.md`, `cold-path-annotation.md`, `library-version-upgrade.md`).
- **Shared cross-cutting modules** live in `library/`:
  - `library/portability-guardrails.md` — used by all `kokkos-*` and unified patterns.
  - `library/mpi-gpu-aware.md` — used by all `mpi-*` patterns (stack flags, `nsys --trace=mpi`, OSU checks, rank/GPU binding).
  - `library/fp-repro-checks.md` — used by all patterns that touch arithmetic evaluation order, MPI collective reduction trees, or compiler flags.
  - `library/cpu-dispatch.md` — used by `simd-upconversion.md` and `parallel-accumulator.md` on host-only C++.
- **Data tables that evolve independently** live in `references/`:
  - `references/library-versions.md` — `spack-stack`, MPI/UCX/UCC, and HPC math/I/O library minimums.

When pulling a new upstream pattern from `intel/intel-performance-skills`:
1. Copy/adapt the pattern file into `patterns/<name>.md` with an explicit scope badge and IEEE 754 note.
2. Add one row and confirmation paragraph to `triggers/from-cpu-profile.md` and `triggers/from-source.md` (and `guidelines/new-code.md` if applicable).
3. Update the upstream reference note in `THIRD_PARTY_NOTICES.md`.
