---
description: NOAA-OMD scientific, HPC, and R2O engineering review baseline.
applyTo: "**"
---

# NOAA-OMD Scientific, HPC, and R2O Engineering Baseline

Review changes against the project requirements and report evidence, impact,
and actionable fixes. Respect documented numerical tolerances and operational
constraints; do not assume bitwise equivalence where it is not required.

## Numerical and parallel integrity

- Check rank-layout invariance across representative MPI decompositions.
- Review OpenMP variable scoping, synchronization, reductions, and data races.
- Verify restart bit-for-bit reproducibility when the application requires it.
- Specify floating-point kinds explicitly in Fortran and C++ interfaces.
- Check units, boundaries, conservation, positivity, and NaN handling.
- Compare CPU and accelerator results using justified tolerances.
- Test optimized and debug builds; document floating-point compiler choices.

## Memory layout and parallel I/O

- Traverse Fortran arrays with the first index contiguous; account for
  row-major C++ and Python layouts and the selected Kokkos layout.
- Check ownership, bounds, allocation failures, and array shape interfaces.
- Avoid rank-0 I/O and gather bottlenecks where scalable parallel I/O is available.
- Choose NetCDF/HDF5 chunking for the access pattern and benchmark it.
- Minimize host-device transfers and synchronization in accelerator loops.

## Build and test determinism

- Pin and document compiler, MPI, library, and module dependencies.
- Missing required test fixtures must fail explicitly; do not silently skip
  tests through CMake `if(EXISTS ...)` checks.
- Exercise multiple ranks and threads, restart paths, and error handling.
- Record test commands, input provenance, tolerances, and results.

## Operational readiness

- Avoid hardcoded personal paths, dates, and thread counts; use configuration.
- Check return codes and propagate failures with actionable diagnostics.
- For WCOSS2 delivery, review NCO EE2 vertical structure and J-job/ex-script
  responsibilities against the current project and operator guidance.
- Verify resource requests, launch configuration, and restart/cleanup behavior.

## Documentation and CI hygiene

- Use Zensical and Diataxis for project documentation and navigation.
- Pin GitHub Actions to verified full commit SHAs with version comments.
- Do not commit secrets, internal IP addresses, or unredacted personal paths.
- Keep documentation, tests, and CI checks aligned with implementation changes.
