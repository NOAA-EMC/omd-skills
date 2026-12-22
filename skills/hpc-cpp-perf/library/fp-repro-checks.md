# Library: IEEE 754 & Floating-Point Reproducibility Checks

Scientific optimizations in OMD must never trade numerical validity for speed. Cross-reference `../../nsight/references/ieee754-compiler-flags.md` for full toolchain flags and CMake presets.

## 1. Strictly Forbidden Compiler Flags (All Benchmarks & Validation Builds)

Never pass or recommend:
- `-ffast-math`, `-Ofast`, `-funsafe-math-optimizations`, `-ffinite-math-only`, `-fassociative-math`, `-freciprocal-math`
- `-fp-model=fast` / `-fp-model fast` (note: Intel `icpx`/`ifx` defaults to fast math unless `-fp-model=precise` or `-fp-model=strict` is set!)
- `--use_fast_math`, `--ftz=true`, `--prec-div=false`, `--prec-sqrt=false`

## 2. Which Optimizations Preserve Bit-for-Bit (B4B) vs. Reorder FP Arithmetic?

| Category | Expected Numerical Impact | Required Validation |
| :--- | :--- | :--- |
| **B4B-Preserving** (`kokkos-view-layout`, `missing-restrict`, `false-sharing`, `ttas`, `mutex-to-rwlock`, `missing-vzeroupper`, `cold-path-annotation`, `kokkos-sync-and-overlap`, `mpi-gpu-aware-staging`, `mpi-halo-overlap`, `mpi-persistent-partitioned`, `mpi-thread-safety-and-placement`, `mpi-mesh-halo-patterns`, `mpi-io-and-rank0-serialization`) | **0 ULP** (bit-for-bit identical under matching strict IEEE 754 flags) | Assert `max_abs_error == 0.0` and `max_ulp_error == 0` against baseline; any nonzero diff indicates an indexing/race bug! |
| **FP-Reordering** (`parallel-accumulator`, `simd-upconversion` reductions, `kokkos-hierarchical-teams` team reductions, `kokkos-register-fusion` changing FMA/order, `mpi-collective-bottlenecks` changing `MPI_Allreduce` algorithm/rank count) | Rounding-level ε drift due to FP non-associativity `(a + b) + c != a + (b + c)` | Verify zero `NaN`/`Inf`, check per-field Abs/Rel/ULP tolerances, and document reassociation at the function boundary |

## 3. ULP & Tolerance Guidelines (Aligned with `chiefport-mcp`)

- **Pointwise `parallel_for` kernels** (no reductions/atomics, strict IEEE 754 flags with FMA disabled): `0–16 ULP` (`<= 1e-12` abs error in FP64; ideally `0 ULP`).
- **Reductions (`parallel_reduce`, multi-accumulator, SIMD horizontal sum)**: `<= 4096 ULP` (scales with `sqrt(N)` and condition number; use Kahan/compensated summation if catastrophic cancellation occurs on ill-conditioned atmospheric/ocean integrals).
- **Non-B4B climate/NWP impact check**: When a speed optimization intentionally breaks B4B reproducibility on a coupled or cycling UFS/JEDI experiment, validate that forecast differences remain within the perturbed initial-condition ensemble envelope before merging.

## 4. Verification Snippet (Zero NaN/Inf + ULP Audit)

```cpp
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

inline uint64_t ulp_diff_f64(double a, double b) {
  if (std::isnan(a) || std::isnan(b)) return std::numeric_limits<uint64_t>::max();
  if (a == b) return 0; // handles +0.0 == -0.0
  int64_t ia, ib;
  std::memcpy(&ia, &a, sizeof(ia));
  std::memcpy(&ib, &b, sizeof(ib));
  if (ia < 0) ia = std::numeric_limits<int64_t>::min() - ia;
  if (ib < 0) ib = std::numeric_limits<int64_t>::min() - ib;
  return static_cast<uint64_t>(ia > ib ? ia - ib : ib - ia);
}
```

## 5. Distributed MPI Floating-Point Reproducibility Note

- **Halo exchanges (`MPI_Isend`/`MPI_Irecv`, GPU-aware staging, persistent/partitioned comms)**: Pure data movement—must be **strictly `0 ULP` (bit-for-bit identical)** across CPU/GPU and across rank decompositions (as long as local stencil arithmetic order is unchanged). Any nonzero diff indicates a missing `exec.fence()`, wrong halo index, or buffer race!
- **Global reductions (`MPI_Allreduce` / `MPI_Iallreduce`)**: MPI implementations dynamically select reduction trees (binomial, rabenseifner, recursive doubling, UCC GPU trees) based on rank count and message size. Changing rank count, fusing scalar reductions into a vector `MPI_Allreduce`, or enabling UCC can shift FP64 results by rounding ε. If strict B4B across rank decompositions is required (e.g., UFS bit-reproducibility regression tests), use a fixed-order reproducible reduction (e.g., integer fixed-point scaling, `MPI_Gather` + deterministic root sum for small scalars, or ReproBLAS-style binned summation).
