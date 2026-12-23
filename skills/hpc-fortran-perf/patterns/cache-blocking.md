# Pattern: Cache Blocking (Tiling Stencil/Physics Loops to L2)

**Scope**: `[Host Fortran]` — Host stencil and physics loops; the device analog (local tiles/`!$acc cache`) is noted under Verification.

## When to apply

- **CPU profiling signals (`perf stat`)**: High LLC-load-misses in a 2D/3D stencil or column-physics loop whose working set per output row far exceeds L2, despite unit-stride access and vectorization.
- **GPU profiling signals (`ncu`)**: Kernel below the HBM roofline with low L1/L2 hit rates; neighboring points/levels reloaded from global memory.
- **Source code signals**: Untiled `do k/j/i` nests over fields of `(ni, nj, nk)` with 5-27 point stencils or multi-stage column physics re-reading the same columns per stage.

## Why this is slow

A stencil point reads its neighbors; without blocking, each row of the field is streamed from DRAM once per vertical level/stage that touches it. Cache-blocking reorders traversal so a tile of (first-index x second-index x few levels) is loaded once, reused from L2/L1 across all its stencils/stages, then evicted - cutting DRAM traffic by the reuse factor. This is a traversal change only: same arithmetic, same order per element.

## The fix

Tile the two fastest indices into blocks sized to fit L2 (typically 32-256 elements in the first index depending on field count), keeping the unit-stride index innermost:

```fortran
! BEFORE: full-field streaming per level/stage
do k = 1, nk
  do j = 1, nj
    do i = 1, ni
      out(i,j,k) = stencil(in, i, j, k)   ! neighbors re-fetched from DRAM
    end do
  end do
end do

! AFTER: blocked over (i,j) tiles; tile stays L2-resident across stages
blk_i = 64; blk_j = 16                    ! tune from perf stat, not folklore
do k = 1, nk
  do jj = 1, nj, blk_j
    do ii = 1, ni, blk_i
      do j = jj, min(jj+blk_j-1, nj)
        do i = ii, min(ii+blk_i-1, ni)     ! i still innermost/unit-stride
          out(i,j,k) = stencil(in, i, j, k)
        end do
      end do
    end do
  end do
end do
```

Notes:

- **Halo overlap between tiles**: stencils reading `i-1`/`i+1` at tile edges still work element-wise; blocking changes *when* lines are loaded, not values. Do not introduce explicit tile copies unless the compiler's own blocking (often `-blocked` style optimizations in ifx reports) proves insufficient - measure first.
- **Choose block size from `perf stat`** (LLC misses vs. tile size sweep), and record it next to the machine it was tuned on.
- **Device**: the analog is staging tiles in local arrays/`!$acc cache(...)` inside the kernel; compiler-managed L1/L2 on modern GPUs often makes explicit staging unnecessary - verify with `ncu` dram bytes before hand-tiling device code.

## Verification

- **Profiling**: `perf stat -e LLC-load-misses,cycles` improves at the chosen tile size; `ncu` shows dram bytes/transferred dropping on device.
- **Numerical**: Pure traversal reordering is **`0 ULP`** identical (`library/fp-repro-checks.md`); any diff indicates a tile-boundary indexing bug.
- **Tuning honesty**: report the tile-size sweep, not a single magic number.

## Presenting this to the user

Report:
1. Working-set arithmetic (tile bytes vs. L2 size) behind the chosen block sizes.
2. Before/after LLC misses (or `ncu` dram bytes) and wall-clock time, with the sweep evidence.
3. `0 ULP` verification including tile-boundary correctness.
