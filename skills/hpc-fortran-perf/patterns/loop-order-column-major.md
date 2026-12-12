# Pattern: Loop Order & Column-Major Layout

**Scope**: `[Both]` — Host Fortran loops and OpenACC/OpenMP-target kernels; the single most common Fortran performance bug.

## When to apply

- **CPU profiling signals (`perf stat` / vectorization report)**: High LLC misses in a stencil/physics loop, or the report shows strided accesses / gather instructions in a loop the author believed was contiguous.
- **GPU profiling signals (`ncu`)**: Low global load/store coalescing efficiency (many sectors per request) in an offloaded kernel whose host version "ran fine".
- **Source code signals**:
  - Array declared `a(ni, nj, nk)` (Fortran column-major: `i` unit-stride) but loops nest `do i ... do j ... do k ... end` with `k` innermost - each step jumps `ni*nj` elements.
  - C-style nest transliterated into Fortran without swapping loop order (C is row-major; Fortran is the mirror image).
  - Declaration and traversal disagree after a layout change: e.g. storage changed to `a(k, i, j)` for column physics but an old kernel still loops `i` innermost.

## Why this is slow

Fortran lays out `a(i,j,k)` with consecutive `i` adjacent in memory. Traversing any other index innermost strides by a full plane per element: the hardware prefetcher cannot help, every cache line is used for one element before eviction, SIMD loads become gathers, and GPU warps fetch one 32-byte sector per thread instead of sharing lines. Bandwidth waste of 4-16x is routine; the math is identical.

## The fix

Match loop nest order to declaration order - **first index innermost** - on host and device from the same source:

```fortran
! BEFORE: k innermost strides by ni*nj elements on a(i,j,k)
do i = 1, ni
  do j = 1, nj
    do k = 1, nk
      out(i,j,k) = in(i,j,k) + flux(i,j,k)
    end do
  end do
end do

! AFTER: i innermost -> unit stride, prefetcher + SIMD + GPU coalescing
do k = 1, nk
  do j = 1, nj
    do i = 1, ni
      out(i,j,k) = in(i,j,k) + flux(i,j,k)
    end do
  end do
end do
```

Rules and edge cases:

- **Column physics convention**: if storage is `a(nlev, ncol)` (levels first, unit-stride in `k`), the correct nest is `do ncol ... do k` - levels innermost. Do not "fix" this to `i`-innermost; match the declaration.
- **Interchange, don't transpose, first**: loop interchange is a pure traversal change (B4B-preserving). Transposing a declaration (`a(i,j)` -> `a(j,i)`) touches every index expression in the codebase - only do it when a whole data structure is being redesigned, and re-audit every kernel.
- **OpenMP/OpenACC**: put `collapse` only over nests whose combined innermost index stays the unit-stride one; never collapse a nest whose innermost loop is the wrong index (you parallelize the stride bug).

## Verification

- **Vectorization report**: confirm the loop now vectorizes without gather/strided diagnostics (`-fopt-info-vec-all`, `-Qopt-report`; see `library/compiler-and-vectorization.md`).
- **Profiling**: `perf stat` LLC-load-misses drop; on GPU, `ncu` sectors-per-request approaches ideal (4 for FP64 / 2 for FP32 per 32-thread warp).
- **Numerical**: Pure interchange is **`0 ULP`** identical - any diff means an index was swapped incorrectly (`library/fp-repro-checks.md`).

## Presenting this to the user

Show:
1. Declaration order vs. old loop order mismatch (which index was striding).
2. Before/after LLC misses or `ncu` sectors-per-request and wall-clock speedup.
3. Confirmation of `0 ULP` exact numerical equivalence.
