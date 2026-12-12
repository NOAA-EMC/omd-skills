# Library: IEEE 754 & Floating-Point Reproducibility Checks (Fortran)

Scientific optimizations in OMD must never trade numerical validity for speed. Verify the floating-point options for the installed Fortran compiler and record them with the baseline and candidate results.

## 1. Strictly Forbidden Compiler Flags (All Benchmarks & Validation Builds)

Never pass or recommend:
- `-ffast-math`, `-Ofast`, `-funsafe-math-optimizations`, `-ffinite-math-only`, `-fassociative-math`, `-freciprocal-math` (gfortran / ifx)
- `-fp-model=fast` / `-fp-model fast` (note: Intel `ifx` needs an explicit `-fp-model=precise` or `-fp-model=strict` to guarantee strict IEEE semantics; do not rely on compiler defaults)
- `-fast` on nvfortran (PGI/NVIDIA shorthand: also disables IEEE checks, equivalent to fast math)
- `--use_fast_math`, `--ftz=true`, `--prec-div=false`, `--prec-sqrt=false`, and turning IEEE checking **off** (`-Kieee` removed) on nvfortran

Also keep production builds free of runtime-check flags that silently reorder or bypass optimization decisions: `-check all` / `-check bounds` (ifx) and `-fcheck=all` / `-fbounds-check` (gfortran) belong in debug builds only (see `library/compiler-and-vectorization.md`).

## 2. Which Optimizations Preserve Bit-for-Bit (B4B) vs. Reorder FP Arithmetic?

| Category | Expected Numerical Impact | Required Validation |
| :--- | :--- | :--- |
| **B4B-Preserving** (`loop-order-column-major` when only traversal order changes, `missing-intent-contiguous`, `array-temporaries` when the same expression tree is evaluated per element, `false-sharing`, `per-thread-stats` integer counters, `cold-path-diagnostics`, `allocate-in-inner-loop`, `aos-vs-soa`, `non-inlined-calls`, `cache-blocking`, `kind-promotion` when kinds are only made explicit, `gpu-data-movement`, `gpu-kernel-launch-overhead`, `mpi-gpu-aware-staging`, `mpi-halo-overlap`, `mpi-persistent-partitioned`, `mpi-thread-safety-and-placement`, `mpi-mesh-halo-patterns`, `mpi-io-and-rank0-serialization`) | **0 ULP** (bit-for-bit identical under matching strict IEEE 754 flags) | Assert `max_abs_error == 0.0` against baseline; any nonzero diff indicates an indexing/race/copy bug! |
| **FP-Reordering** (`parallel-accumulator`, `slow-intrinsics` when replacing `SUM`/`DOT_PRODUCT` with explicit loops or vice versa, `simd-vectorization-blockers` when enabling `!$omp simd` reductions, `mpi-collective-bottlenecks` changing `MPI_Allreduce` algorithm/rank count, GPU fusion in `gpu-kernel-launch-overhead` that enables FMA contraction) | Rounding-level epsilon drift due to FP non-associativity `(a + b) + c != a + (b + c)` | Verify zero `NaN`/`Inf`, check per-field Abs/Rel tolerances, and document reassociation at the subroutine boundary |

> **Fortran-specific trap**: Whole-array expressions and intrinsics (`SUM`, `DOT_PRODUCT`, `MATMUL`) may evaluate in any order the standard permits and compilers routinely reassociate them under optimization. Replacing an explicit loop with `SUM(a*b)` - or the reverse - is an FP-reordering change even though the source looks equivalent. Classify it, then validate it.

## 3. ULP & Tolerance Guidelines

- **Pointwise loops** (no reductions/atomics, strict IEEE 754 flags with FMA contraction policy matched): `0-16 ULP` (`<= 1e-12` abs error in FP64; ideally `0 ULP`).
- **Reductions** (`reduction(+:)` clauses, multi-accumulator loops, `SUM`/`DOT_PRODUCT`, `!$omp simd` reductions): `<= 4096 ULP` (scales with `sqrt(N)` and condition number; use Kahan/compensated summation if catastrophic cancellation occurs on ill-conditioned atmospheric/ocean integrals).
- **Non-B4B climate/NWP impact check**: When a speed optimization intentionally breaks B4B reproducibility on a coupled or cycling UFS experiment, validate that forecast differences remain within the perturbed initial-condition ensemble envelope before merging.

## 4. Verification Snippet (Zero NaN/Inf + Tolerance Audit)

```fortran
use, intrinsic :: iso_fortran_env, only : real64
use, intrinsic :: ieee_arithmetic, only : ieee_is_finite

subroutine check_close(ref, got, atol, rtol, n_bad, max_abs)
  real(real64), intent(in) :: ref(:), got(:)
  real(real64), intent(in) :: atol, rtol
  integer,      intent(out) :: n_bad
  real(real64), intent(out) :: max_abs
  real(real64) :: abs_error
  integer :: i
  n_bad = 0
  max_abs = 0.0_real64
  do i = 1, min(size(ref), size(got))
    if (.not. ieee_is_finite(got(i)) .or. .not. ieee_is_finite(ref(i))) then
      n_bad = n_bad + 1
    else
      abs_error = abs(got(i) - ref(i))
      max_abs = max(max_abs, abs_error)
      if (abs_error > atol + rtol*abs(ref(i))) n_bad = n_bad + 1
    end if
  end do
  if (size(ref) /= size(got)) n_bad = n_bad + 1
end subroutine check_close
```

For strict ULP audits, compare bit patterns with `transfer(value, 0_int64)` after the signed-magnitude transform used in the sibling C++ skill; tolerance checks like the above are sufficient for most regression gates.

## 5. Distributed MPI Floating-Point Reproducibility Note

- **Halo exchanges (`MPI_Isend`/`MPI_Irecv`, GPU-aware staging, persistent/partitioned comms)**: Pure data movement - must be **strictly `0 ULP` (bit-for-bit identical)** across CPU/GPU and across rank decompositions (as long as local stencil arithmetic order is unchanged). Any nonzero diff indicates a missing async-queue wait, wrong halo index, or buffer race!
- **Global reductions (`MPI_Allreduce` / `MPI_Iallreduce`)**: MPI implementations dynamically select reduction trees (binomial, rabenseifner, recursive doubling, UCC GPU trees) based on rank count and message size. Changing rank count, fusing scalar reductions into a vector `MPI_Allreduce`, or enabling UCC can shift FP64 results by rounding epsilon. If strict B4B across rank decompositions is required (e.g., UFS bit-reproducibility regression tests), use a fixed-order reproducible reduction (e.g., integer fixed-point scaling, `MPI_Gather` + deterministic root sum for small scalars, or ReproBLAS-style binned summation).
- **Fortran binding note**: `mpi_f08` typed handles (`type(MPI_Request)`, `type(MPI_Status)`) do not change reduction semantics, but mixing `mpif.h` integer handles with `mpi_f08` typed handles in one program is a correctness hazard - pick one binding per compilation unit and record it in the build log (see `library/mpi-gpu-aware.md`).
