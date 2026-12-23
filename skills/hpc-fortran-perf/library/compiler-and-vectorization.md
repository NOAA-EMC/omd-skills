# Library: Compiler Flags, Vectorization Reports & Arch Selection (Fortran)

> **Scope Warning**: Fortran has **no portable runtime ISA dispatch** (there is no `target_clones` equivalent in standard Fortran). Arch selection happens at build time; getting it wrong silently costs 2-4x on vectorizable loops. This module replaces the sibling C++ skill's `cpu-dispatch.md`.

Compiling an entire binary with `-march=native` (gfortran) or `-xHost` (ifx) breaks portability across heterogeneous HPC clusters (e.g., compiling on an AVX2 login node and running on AVX-512 compute nodes, or vice versa). Prefer an explicit, recorded target ISA in the build system, and verify with the compiler report that hot loops actually vectorized.

## 1. Vectorization & Offload Reports (Read These Before Optimizing Blind)

| Compiler | Report Flags | What to Look For |
| :--- | :--- | :--- |
| gfortran (GCC) | `-fopt-info-vec-all` (or `-fopt-info-vec-optimized` / `-fopt-info-vec-missed`) | "vectorized loops (versioned for aliasing)" = runtime checks guarding the loop; "not vectorized: dependence reduction" / "unsupported data dependence" = blocked loop |
| Intel ifx | `-Qopt-report=5 -Qopt-report-phase=vec -Qopt-report-file=stderr` | `LOOP WAS VECTORIZED`, `reduction: SUM`, "assumed NO aliasing" vs "runtime alias check"; `VERY HIGH dependency` on reductions |
| nvfortran (PGI/NVIDIA) | `-Minfo=accel,vect` (add `-Minfo=mp`) | `Generating implicit copyin/copy/tofrom for ...` per kernel = data-movement bug (`patterns/gpu-data-movement.md`); `Vectorizing` / `Accelerating` per loop |
| LLVM Flang (flang-new) | `-Rpass=loop-vectorize -Rpass-missed=loop-vectorize` | Same missed-reason vocabulary as Clang |

Rule: **never claim vectorization from source inspection**. Paste the report line for the hot loop into the optimization report (see `references/optimization-reporting.md`).

## 2. Arch Target Selection Without Runtime Dispatch

1. **Record the target explicitly** in CMake/build scripts: gfortran `-march=x86-64-v3`/`-march=native` *only* when build and run machines match; ifx `-xCORE-AVX2` or `-xHost` with the same caveat; nvfortran host-vectorization via `-march=`/target CPU flags understood by the host compiler.
2. **Per-ISA object variants** (when one binary must run on mixed nodes): compile the hot kernel module twice with different arch flags into differently-named objects, select via a generic interface / procedure pointer chosen from a *build-time* or *first-call* capability check (`ieee_arithmetic` cannot query AVX; use the project's existing `cpuid` helper or compile-time macros such as `__AVX2__`). Keep the fallback object list short - maintainability beats micro-selection.
3. **Do not hand-roll intrinsics dispatch**: standard Fortran has no AVX intrinsics; vendor extensions (`vector` types, `!DIR$ SIMD`) are compiler-specific. Prefer letting the compiler vectorize clean unit-stride loops (`patterns/simd-vectorization-blockers.md`) over vendor intrinsics that lock the code to one compiler.

## 3. Production vs. Debug Flag Hygiene

| Flag Family | Debug Builds | Production Builds |
| :--- | :--- | :--- |
| Bounds/array checks: ifx `-check all`, gfortran `-fcheck=all` / `-fbounds-check`, `-fcheck=bounds` | ON | **OFF** - they defeat vectorization and add per-element branches |
| Uninitialized-value checks: ifx `-check uninit`, gfortran `-finit-local-zero` (masks bugs; also zeroes locals every call) | ON (uninit) | OFF; fix the bug instead of paying per-call |
| Traceback/profiling hooks: ifx `-traceback`, gfortran `-pg`, `-finstrument-functions` | OK for profiling runs | OFF in timed production runs unless the profile itself is the deliverable |
| Floating-point strictness (`library/fp-repro-checks.md`) | `-fp-model=precise` (ifx), `-Kieee` (nvfortran), no fast-math (gfortran) | **Identical** - strictness is not a debug-only luxury |

## 4. Linking & Whole-Program Optimization

- **IPO/LTO**: ifx `-ipo`, gfortran `-flto`, nvfortran host side `-Mipa` - enables cross-module inlining of `PURE`/`ELEMENTAL` helpers called from hot loops (`patterns/non-inlined-calls.md`). Verify the final link actually uses LTO objects; a mixed LTO/non-LTO link silently drops the benefit.
- **Math libraries**: ensure SVML (ifx, via `-mkl` or vector-math) or glibc libmvec (gfortran `-ffast-math` is *not* required to link libmvec for `exp`/`sin`/`log` vector forms on modern GCC - check the vectorization report) is available before blaming the loop (`patterns/simd-vectorization-blockers.md`, `patterns/library-version-upgrade.md`).
- **Module consistency**: Fortran `.mod` files are compiler-version-specific. Stale `.mod` files from a different compiler/flags silently produce wrong interfaces - clean build directories when switching toolchains, and never mix objects compiled with different `-march` into one binary without the variant discipline of section 2.
