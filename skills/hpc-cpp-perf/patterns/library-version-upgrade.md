# Pattern: Library Version & `spack-stack` Backend Check

**Scope**: `[Both]` — Applies when profiling points inside a third-party DSO (`.so`) rather than OMD application code.

## When to apply

- **CPU profiling signals (`perf report`)**: A high percentage of samples appears in an external `.so` DSO (`libmkl_*`, `libopenblas`, `libfftw3`, `libhdf5`, `libnetcdf`, `libz`, `libzstd`, `libcrypto`).
- **GPU profiling signals (`nsys` / `ncu`)**: Dominant kernel time is inside `cublas`/`cufft`/`rocblas`/`kokkoskernels` rather than user kernels.

## Why this is slow

Before rewriting application code, check whether the active `spack-stack` module or system library is simply missing ISA-specific optimizations (AVX2/AVX-512 microkernels, `zlib-ng`, parallel HDF5/NetCDF-4 chunking, or newer GPU math libraries). Upgrading or switching the linked module often delivers 2–5× speedups with zero application code risk.

## The fix

1. **Identify the hot symbol and DSO** from `perf report` or `nsys stats`.
2. **Look up the symbol** in `references/library-versions.md`.
   - Match found -> proceed to Step 3.
   - No match -> this pattern does not apply; continue profiling inside the caller or library configuration (e.g., NetCDF chunking, FFTW plan flags, BLAS thread count).
3. **Detect the installed version and build features** using the primitives in `references/library-versions.md` (`ldd`, `readlink -f`, `module list`, `nm -D`).
4. **Report the exact gap** (installed version / build flags vs. recommended `spack-stack` minimum) rather than blindly prescribing `apt`/`pip` commands—HPC upgrades depend on RDHPCS/WCOSS2 `spack-stack` module environments.

## Verification

- Re-run `ldd` / `module list` to confirm the updated library is linked.
- Re-run the identical `perf` or `nsys` workload and compare DSO runtime share and wall-clock time.
- Verify numerical output under strict IEEE 754 checks (`library/fp-repro-checks.md`).

## Presenting this to the user

- State the exact gap clearly:
  - `Hot symbol`: `<symbol> (<dso>)`
  - `Installed`: `<detected version / missing ISA flags>`
  - `Recommended`: `<minimum version / build option>`
  - `Why`: `<specific missing optimization>`
- If the installed version already meets or exceeds the minimum, state that explicitly (`Library version check: OK`) and redirect immediately to caller-level profiling (e.g., batching small GEMMs, tuning NetCDF chunk sizes, or eliminating redundant calls).
