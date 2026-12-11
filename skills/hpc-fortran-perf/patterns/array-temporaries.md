# Pattern: Array Temporaries from Whole-Array Expressions

**Scope**: `[Host Fortran]` — Applies to serial and OpenMP host kernels; the device analog is implicit copies in `patterns/gpu-data-movement.md`.

## When to apply

- **CPU profiling signals (`perf`)**: A physics/dynamics kernel's time scales with bytes touched far beyond its arithmetic (memory-bound profile despite trivial FLOPs), or allocation traffic appears inside timestep loops.
- **Source code signals**:
  - Chained whole-array assignments over 2D/3D fields: `qout = qin + dt*(fin - fout)`, `tend = -u*dudy - v*dvdy + diff`.
  - `WHERE (mask) ...` blocks and array-valued functions (`tend = tendency(q)`) whose results are consumed once.
  - Array sections in expressions (`a(:,j) = b(:,j) + c(:,j)` inside a `j` loop) that look free but may still materialize per-call temporaries on some compilers.

## Why this is slow

The Fortran standard lets the compiler evaluate `qin + dt*(fin - fout)` with an arbitrary number of full-size temporaries: one for `fin - fout`, one for `dt*(...)`, then the add-store - i.e. 3-4 passes over memory (plus allocator traffic for the temps) for what should be one fused pass. Modern compilers usually fuse simple cases, but multi-term expressions, `WHERE` masks, and array-valued function results routinely defeat that fusion. Each extra pass costs DRAM bandwidth, the scarcest resource in memory-bound kernels.

## The fix

Write the fused explicit loop (same math, one pass, no temps), or - where whole-array readability matters - verify with the optimization report that no temporary is created:

```fortran
! BEFORE: up to 3 full-field temporaries + 3 passes (compiler-dependent)
qout = qin + dt*(fin - fout)

! AFTER: one fused pass, unit-stride i innermost
do k = 1, nk
  do j = 1, nj
    do i = 1, ni
      qout(i,j,k) = qin(i,j,k) + dt*(fin(i,j,k) - fout(i,j,k))
    end do
  end do
end do
```

Edge cases:

- **`WHERE` blocks**: `where (mask) x = f(x)` builds a logical mask array (and often masked temporaries). Compute the mask as a scalar condition inside an explicit loop, or precompute a persistent index list once - see `patterns/simd-vectorization-blockers.md`.
- **Array-valued functions**: `tend = tendency(q)` returns a temporary that is copied into `tend`. Make the result `allocatable` return explicit only after checking the compiler report - modern compilers elide the copy for `result` arrays, older ones do not; an explicit subroutine with an `intent(out)` dummy is unambiguous.
- **Sections**: `a(:,j) = ...` is contiguous in the first index and usually fine; the trap is whole-field expressions spanning several temporaries, not sections per se.

## Verification

- **Compiler report**: recompile with `-fopt-info-vec-all` (gfortran) or `-Qopt-report` (ifx) and confirm the loop vectorizes in one pass with no "temporaries created" notes for the kernel.
- **Profiling**: `perf stat` bytes/LLC misses drop roughly by the pass count removed; wall-clock improves on memory-bound kernels (expect up to ~2-3x on multi-term expressions).
- **Numerical**: Fusing per-element arithmetic preserves evaluation order per element - expect **`0 ULP`** under matched strict flags (confirm no FMA-contraction difference crept in via `library/fp-repro-checks.md`).

## Presenting this to the user

Show:
1. The whole-array expression and the temporaries/passes it implied.
2. Before/after `perf stat` memory traffic and wall-clock time.
3. `0 ULP` confirmation (or the FMA class of any residual difference).
