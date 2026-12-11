---
name: hpc-cpp-perf
description: Use when diagnosing or optimizing C++, Kokkos, or MPI HPC performance bottlenecks on GPU (CUDA, HIP, SYCL), distributed MPI (GPU-aware MPI, halo overlap, MPI-4 persistent/partitioned comms, collectives, parallel MPI-IO), or CPU (OpenMP, Serial, x86 SIMD), from Nsight (nsys/ncu), Score-P/IPM/Darshan, Kokkos-Tools, or Linux perf/perf c2c profiles or from source, enforcing CPU+GPU portability and strict IEEE 754 reproducibility.
---

# HPC C++, Kokkos & MPI Performance Patterns

Unified performance diagnosis and optimization router for OMD scientific C++, Kokkos, and distributed MPI codebases. Uses three-tier progressive loading: read **only** the trigger or guideline file matching the current context, then demand-load **only** the matched pattern file(s).

## Step 1: Identify Scope & Guardrails (Always Apply)

Before reading any pattern, classify the target code into one or more of three scopes:

1. **Kokkos / Portable Code** (kernels using `Kokkos::View`, `parallel_for`/`reduce`/`scan`, `KOKKOS_LAMBDA`, `KOKKOS_INLINE_FUNCTION`, targeting `CUDA`/`HIP`/`SYCL` + `OpenMP`/`Serial`):
   - **Never** emit raw x86 intrinsics (`<immintrin.h>`, AVX2/AVX-512, `vzeroupper`) or POSIX/host locks inside portable device kernels.
   - **Never** hardcode `Kokkos::Cuda`, `Kokkos::CudaSpace`, or fixed GPU team sizes (`128`, `256`); use `Kokkos::DefaultExecutionSpace`, `Kokkos::AUTO`, and `DualView` / `create_mirror_view_and_copy`.
   - Read `library/portability-guardrails.md` whenever editing or authoring Kokkos code.
2. **Distributed MPI / Multi-Node Communication** (halo exchanges, collectives, MPI+Kokkos / MPI+OpenMP):
   - **Never** assume GPU-aware MPI is unconditionally enabled without a compile/runtime toggle and data-integrity check (see `library/mpi-gpu-aware.md`).
   - **Always** fence the producing execution-space instance before passing a device `View.data()` pointer into an MPI call.
3. **Host-Only C / C++** (CPU-only operators, JEDI/OOPS/IODA utilities, I/O managers, host-side schedulers):
   - Full CPU SIMD (`AVX2`/`AVX-512` with runtime dispatch via `library/cpu-dispatch.md`), cache-line alignment, lock-free/RW-lock concurrency, and `spack-stack` DSO checks apply.

**Universal Scientific Guardrail (All Scopes)**:
- **Never** enable `-ffast-math`, `-Ofast`, `-fp-model=fast`, `--use_fast_math`, or `--ftz=true`.
- Any transformation that reorders floating-point arithmetic (parallel accumulators, SIMD reductions, `parallel_reduce`, or altered `MPI_Allreduce` reduction trees) must follow `library/fp-repro-checks.md` (cross-linked to `../nsight/references/ieee754-compiler-flags.md`).

## Step 2: Respect MCP, Profiling & Scheduler Boundaries

- **Scheduler & Cluster Authority**: Agents may edit local source/CMake files and run small local compile/unit/2–4 rank tests, but **must never auto-submit** `sbatch`, `qsub`, or large multi-node `srun` jobs on RDHPCS or WCOSS2—always propose the exact launcher/job command for the user to review and submit.

- **Profiling collection** stays in the sibling `nsight` skill (`nsys`, `ncu`), `linux-perf` (`perf record`/`stat`/`c2c`), or MPI profilers (`nsys --trace=mpi`, Score-P, IPM, CrayPAT). Do not invent metrics; request or collect a profile before claiming speedup.
- **ChiefPort sessions (`chiefport-mcp`)**: If operating inside an active Fortran-to-Kokkos porting session, **never** edit C++/Kokkos source files before Stage 4 (`translation`), and log validated optimization wins with `chiefport-mcp:log_finding(category="perf_tip", ...)`.
- **Kokkos API docs (`omd-mcp`)**: Query `omd-mcp` strictly read-only for Kokkos API signatures (`View`, `DualView`, `OffsetView`, `TeamPolicy`, `LaunchBounds`, `Kokkos::Experimental::simd`, `partition_space`).

Before starting a performance investigation, present the opening plan from
[optimization reporting](references/optimization-reporting.md). Use its Mermaid
workflow, acceptance criteria, and review cadence for both local optimization
and ChiefPort-backed work.

## Step 3: Route to Exactly One Tier-2 File

Choose the entry point matching your primary evidence right now:

| Current Situation | Read This File First |
| :--- | :--- |
| You have **GPU profiling output** (`nsys` GPU timeline/JSON, `ncu` roofline/stall metrics, or `kokkos-tools` kernel traces) | `triggers/from-gpu-profile.md` |
| You have **MPI / multi-node profiling output** (`nsys --trace=mpi`, Score-P, IPM, mpiP, CrayPAT, OSU benchmarks, or strong-scaling wait breakdowns) | `triggers/from-mpi-profile.md` |
| You have **CPU profiling output** (`perf report`/`annotate`/`stat`/`c2c`, Intel VTune, or `nsys --sample=cpu` on x86/OpenMP) | `triggers/from-cpu-profile.md` |
| You are **reviewing existing C++, Kokkos, or MPI source code** without profiling data | `triggers/from-source.md` |
| You are **writing new performance-sensitive C++, Kokkos, or MPI code** from scratch (or Stage 4 `translation`) | `guidelines/new-code.md` |

## Step 4: Demand-Load Only Matched Tier-3 Files

1. Use the quick-match table and confirmation paragraph in your Tier-2 file to identify 1–3 candidate patterns.
2. Open **only** the matched `patterns/<name>.md` files (and any `library/*.md` or `references/*.md` they link to).
3. Apply the fix with clear before/after diffs (never dump uncommented standalone rewrites in multi-file repositories unless explicitly requested for an isolated benchmark harness).
4. Run the verification protocol in the pattern file and `library/fp-repro-checks.md` before presenting results.

5. Present the [checkpoint or final report](references/optimization-reporting.md#checkpoint-and-final-report) at the agreed review boundary.
