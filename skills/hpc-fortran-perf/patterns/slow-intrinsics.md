# Pattern: Slow Array Intrinsics in Hot Loops (`SUM`, `DOT_PRODUCT`, `MAXVAL`, `MATMUL`)

**Scope**: `[Host Fortran]` — Intrinsic expansions and small-matrix calls in serial/OpenMP host kernels.

> **IEEE 754 Reassociation Warning**: Replacing an explicit accumulation loop with `SUM`/`DOT_PRODUCT` (or the reverse) changes summation order. Classify it as FP-reordering and verify per `library/fp-repro-checks.md`.

## When to apply

- **CPU profiling signals (`perf report`)**: Significant samples inside the compiler's intrinsic expansion (no separate symbol - time attributed to the calling loop) or inside `ddot_`/`dgemv_`/`dgemm_` invoked per column/per level with tiny matrices.
- **Source code signals**:
  - `SUM(a*b)`, `DOT_PRODUCT(a(:,j), b(:,j))`, `MAXVAL(a, mask=...)` inside loops over columns/levels.
  - `SUM`/`MAXVAL` over strided sections (`a(i1:i2:2, :)`) or with logical masks that materialize mask temporaries.
  - `MATMUL` on small matrices (e.g. 3x3 rotations) inside element loops, where call overhead and temporaries dominate the arithmetic.
  - `COUNT(mask)` / `ANY(mask)` recomputed per timestep over unchanged masks.

## Why this is slow

Intrinsics are *specifications*, not implementations: the compiler is free to pick a poor one. Common failure shapes: `SUM(a*b)` materializes the product array first; masked `MAXVAL`/`COUNT` builds a logical temporary the size of the field; `DOT_PRODUCT` on short vectors pays BLAS call overhead per call and may not vectorize; `MATMUL` on tiny matrices allocates result temporaries and calls the general path. A hand loop over the unit-stride index, accumulating all columns in one pass, routinely beats each of these.

## The fix

### Path A: Explicit Unit-Stride Loop (Reductions over a Field)

```fortran
! BEFORE: SUM(a*b) may materialize a*b; per-column DOT_PRODUCT pays call overhead
do j = 1, nj
  colsum(j) = sum(a(:,j)*b(:,j))          ! temp + intrinsic per column
  mx(j)     = maxval(a(:,j), mask=wet(:,j)) ! mask temp per column
end do

! AFTER: one pass over the field, first index innermost, no temps
colsum = 0.0_real64; mx = -huge(0.0_real64)
do j = 1, nj
  do i = 1, ni
    colsum(j) = colsum(j) + a(i,j)*b(i,j)
    if (wet(i,j)) mx(j) = max(mx(j), a(i,j))
  end do
end do
```

(Variance note: the explicit loop makes the reassociation explicit - document it per `library/fp-repro-checks.md`. If the compiler already generates one fused vectorized pass for the intrinsic form, keep the intrinsic; the report decides.)

### Path B: Batch Small Matrix Work

- Hoist tiny `MATMUL` rotations into explicit scalar arithmetic (a 3x3 rotation is 9 multiplies - write them out), or restructure to operate on all columns at once so a single `DGEMM` replaces `ncol` calls.
- Cache `COUNT(mask)` results when the mask is time-invariant; recompute only when the mask's owning routine changes it.

## Verification

- **Compiler report**: confirm the explicit loop vectorizes (multiple accumulators or `reduction` clause) and no temporaries are created; compare against the intrinsic form's report before/after.
- **Profiling**: `perf record` samples leave the intrinsic expansion / BLAS call overhead; wall-clock drops on the target kernel.
- **Numerical**: reductions are FP-reordering - verify zero `NaN`/`Inf` and Abs/Rel tolerances vs. the intrinsic baseline (`library/fp-repro-checks.md`); integer `COUNT` results must match exactly.

## Presenting this to the user

Report:
1. Which intrinsic(s) were replaced and why the expansion was slow (temporary, call overhead, masked pass).
2. Before/after kernel time and vectorization-report evidence.
3. FP-reassociation note with measured Abs/Rel error (or exact match for integer counts).
