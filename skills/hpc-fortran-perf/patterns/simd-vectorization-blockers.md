# Pattern: SIMD Vectorization Blockers (Scalar Loop on Vector Hardware)

**Scope**: `[Host Fortran]` — Host CPU loops; device kernels route the same diagnosis through `patterns/gpu-kernel-launch-overhead.md` and `patterns/loop-order-column-major.md`.

## When to apply

- **CPU profiling signals (`perf annotate` / compiler report)**: Compute-bound hot loop executing scalar instructions (`addsd`/`mulsd`) or narrow 128-bit SSE on hardware supporting AVX2 (4x FP64) or AVX-512 (8x FP64), with low cache misses - the report says "not vectorized" and names a reason.
- **Source code signals** (the usual blockers, roughly in frequency order):
  - A procedure call in the loop body to a non-`PURE`, separately compiled subroutine (see `patterns/non-inlined-calls.md`).
  - A data-dependent branch or `WHERE` mask evaluated per element (see `patterns/array-temporaries.md`).
  - Non-vectorizable math intrinsics (`exp`, `sin`, `log`, `**` with real exponent) without a vector math library linked.
  - `mod`/`modulo` or division by a loop-varying divisor in the innermost body.
  - Loop-carried dependence through a single accumulator (see `patterns/parallel-accumulator.md`) or through a derived-type component (see `patterns/aos-vs-soa.md`).
  - Non-unit-stride access (see `patterns/loop-order-column-major.md`).

## Why this is slow

Scalar FP64 retires 1 element per instruction; AVX2 retires 4, AVX-512 retires 8, each with FMA doubling throughput. A scalar loop on AVX-512 hardware leaves 75-87.5% of vector ALU throughput unused - typically a 3-6x deficit on compute-bound kernels, invisible in source review because the Fortran "looks fine".

## The fix

Remove the named blocker first (report-driven, one change at a time); use directives only to assert what the restructured code already guarantees:

```fortran
! BEFORE: call + branch inside the loop block the vectorizer
do i = 1, n
  if (q(i) > 0.0_real64) then
    y(i) = y(i) + a*exp(q(i))        ! non-vector math call per element
  end if
  call check_finite(y(i))           ! opaque call: assumed side effects
end do

! AFTER: branchless blend, cold check hoisted out, vectorizable body
do i = 1, n
  y(i) = y(i) + merge(a*exp(q(i)), 0.0_real64, q(i) > 0.0_real64)
end do
! ... finiteness diagnosed once per field after the loop (cold path) ...
```

- **Math intrinsics**: confirm a vector math library is linked (SVML with ifx/oneMKL; libmvec with modern gfortran) via the report's "vectorized using *simd-math" note - do not enable fast-math to get it (`library/fp-repro-checks.md`).
- **`!$omp simd`**: after restructuring, `!$omp simd` (with `aligned(x:64)` when justified) asserts independence the compiler could not prove. On a reduction it implies reassociation - document it (`library/fp-repro-checks.md`).
- **Masks**: prefer arithmetic blends (`merge`, `min`/`max` formulations of clamp) over `WHERE`; where the masked-off branch is genuinely rare, split into two loops instead of masking every element.

## Verification

- **ISA check**: compiler report shows `vectorized` with AVX2/AVX-512 instruction names; `perf annotate` shows `vaddpd`/`vmulpd`/`vfmadd*pd` in the hot loop.
- **Numerical**: pointwise vectorization with matched FMA policy must match the strict IEEE baseline within **`0 ULP`**; any `!$omp simd reduction` must pass the reordering checks in `library/fp-repro-checks.md`.
- **Portability**: confirm the binary still runs on a non-AVX-512 target or that the build's arch target is recorded (`library/compiler-and-vectorization.md`) - vectorization directives must not break the scalar fallback.

## Presenting this to the user

State:
1. The exact blocker named by the compiler report and how it was removed.
2. Vector width achieved (scalar -> AVX2 4-wide or AVX-512 8-wide FP64) and any restructure (blend, split loop, inlined helper).
3. Measured speedup, IPC/throughput change, and IEEE 754 ULP verification.
