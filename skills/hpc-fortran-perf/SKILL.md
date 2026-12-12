---
name: hpc-fortran-perf
description: Use when diagnosing or optimizing Fortran (F90-F2018) HPC performance bottlenecks on CPU (OpenMP, serial), GPU offload (OpenACC, OpenMP target, legacy CUDA Fortran), or distributed MPI (halo overlap, MPI-4 persistent/partitioned comms in mpi_f08, collectives, parallel MPI-IO, NetCDF/HDF5 Fortran), from Nsight (nsys/ncu), Score-P/IPM/Darshan, or Linux perf profiles or from source, enforcing column-major layout, IEEE 754 reproducibility, and host/GPU directive portability.
---

# HPC Fortran, OpenMP/OpenACC & MPI Performance Patterns

Unified performance diagnosis and optimization router for OMD scientific Fortran codebases (MOM6, FV3, WW3, ESMF-based models, and host Fortran kernels). Uses three-tier progressive loading: read **only** the trigger or guideline file matching the current context, then demand-load **only** the matched pattern file(s). The workflow follows the three-tier structure of `hpc-cpp-perf` and keeps performance changes in Fortran. Use OpenACC or OpenMP directives where supported and justified by profiling.

## Step 1: Identify Scope & Guardrails (Always Apply)

Before reading any pattern, classify the target code into one or more of three scopes:

1. **Host Fortran / CPU** (serial or OpenMP `parallel do` physics, dynamics, I/O kernels):
   - Fortran storage is **column-major**: the first array index varies fastest. Never suggest a loop order whose innermost loop is not the unit-stride (first) dimension without profiling evidence (see `patterns/loop-order-column-major.md`).
   - **Never** assume whole-array syntax (`out = a + scale*b + tend`) is free: chained array expressions commonly create temporaries and extra memory passes (see `patterns/array-temporaries.md`).
   - Read `library/portability-guardrails.md` whenever editing or authoring directive-based GPU code.
2. **GPU-Offloaded Fortran** (`!$acc parallel` OpenACC, `!$omp target` OpenMP offload, legacy CUDA Fortran `cudafor`):
   - Keep data resident across kernels when lifetimes and dependencies permit. Use an enclosing `!$acc data` or `!$omp target data` region, and transfer data at genuine host/device consumption points (see `patterns/gpu-data-movement.md`).
   - **Never** hand a non-contiguous assumed-shape section or derived-type component array to a device kernel as if it were contiguous (see `patterns/missing-intent-contiguous.md`).
   - One source must still compile and run correctly on the host: directives are comments to a host-only compiler, so kernel code between them must remain valid host Fortran.
3. **Distributed MPI / Hybrid MPI+OpenMP** (halo exchanges, collectives, `mpi_f08` or legacy `mpif.h`):
   - **Never** assume GPU-aware MPI is unconditionally enabled without a compile/runtime toggle and data-integrity check (see `library/mpi-gpu-aware.md`).
   - **Always** complete the async work that produced a device buffer (`acc_wait` / queue sync) before passing its device address to MPI; host code cannot see an unfinished async queue.

**Universal Scientific Guardrail (All Scopes)**:
- **Never** enable `-ffast-math`, `-Ofast`, `-fp-model=fast`, `-fast` (nvfortran shorthand that also relaxes IEEE), `--use_fast_math`, or `-Kieee` off.
- Any transformation that reorders floating-point arithmetic (parallel `reduction(+:)` clauses, multi-accumulator unrolling, `SUM`/`DOT_PRODUCT` intrinsics, `!$omp simd` reductions, or altered `MPI_Allreduce` trees) must follow `library/fp-repro-checks.md`.

## Step 2: Respect MCP, Profiling & Scheduler Boundaries

- **Operational delivery**: For WCOSS or NCO delivery, use the `ee2-standards` skill for the applicable execution, build, restart, and output requirements. Keep performance measurements in approved locations and preserve the delivered workflow. For other targets, follow the project's and site's rules.

- **Scheduler & Cluster Authority**: Agents may edit local source/CMake files and run small local compile/unit/2-4 rank tests, but **must never auto-submit** `sbatch`, `qsub`, or large multi-node `srun` jobs on RDHPCS or WCOSS2 - always propose the exact launcher/job command for the user to review and submit.

- **Profiling evidence**: Use representative measurements from available tools, such as `perf` on the host, `nsys` or `ncu` for GPU kernels, and Score-P or IPM for MPI. Use compiler reports to confirm vectorization or offload decisions. Measure before claiming a speedup.
- **API docs (`omd-mcp`)**: Query `omd-mcp` read-only for ESMF/NUOPC Fortran signatures and verify MPI Fortran bindings (`mpi_f08` types vs legacy `mpif.h` handles) against the installed MPI - do not guess derived-datatype or subarray argument order.

Before starting a performance investigation, present the opening plan from
[optimization reporting](references/optimization-reporting.md). Use its Mermaid
workflow, acceptance criteria, and review cadence for Fortran optimization.

## Step 3: Route to Exactly One Tier-2 File

Choose the entry point matching your primary evidence right now:

| Current Situation | Read This File First |
| :--- | :--- |
| You have **GPU profiling output** (`nsys` GPU timeline/JSON, `ncu` roofline/stall metrics on OpenACC/OpenMP-target kernels, or `nvfortran -Minfo=accel` data-movement reports) | `triggers/from-gpu-profile.md` |
| You have **MPI / multi-node profiling output** (`nsys --trace=mpi`, Score-P, IPM, mpiP, CrayPAT, OSU benchmarks, or strong-scaling wait breakdowns) | `triggers/from-mpi-profile.md` |
| You have **CPU profiling output** (`perf report`/`annotate`/`stat`/`c2c`, Intel VTune, compiler vectorization reports, or `nsys --sample=cpu` on x86/OpenMP) | `triggers/from-cpu-profile.md` |
| You are **reviewing existing Fortran source code** without profiling data | `triggers/from-source.md` |
| You are **writing new performance-sensitive Fortran code** from scratch (or adding OpenACC/OpenMP-target directives) | `guidelines/new-code.md` |

## Step 4: Demand-Load Only Matched Tier-3 Files

1. Use the quick-match table and confirmation paragraph in your Tier-2 file to identify 1-3 candidate patterns.
2. Open **only** the matched `patterns/<name>.md` files (and any `library/*.md` or `references/*.md` they link to).
3. Apply the fix with clear before/after diffs (never dump uncommented standalone rewrites in multi-file repositories unless explicitly requested for an isolated benchmark harness).
4. Run the verification protocol in the pattern file and `library/fp-repro-checks.md` before presenting results.

5. Present the [checkpoint or final report](references/optimization-reporting.md#checkpoint-and-final-report) at the agreed review boundary.
