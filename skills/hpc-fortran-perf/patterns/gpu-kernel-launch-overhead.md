# Pattern: GPU Kernel Launch Overhead, Parallel Mapping & Register Pressure

**Scope**: `[GPU Offload]` — OpenACC and OpenMP-target Fortran kernels. Fortran analog of the sibling skill's hierarchical-teams and register-fusion patterns.

## When to apply

This pattern handles three complementary extremes; identify which signature you have first:

- **Case A - Launch Storm (too many tiny kernels)**:
  - `nsys` shows hundreds/thousands of kernels per timestep, many `<10 us`, often one launch per vertical level or per column from a host loop.
  - `-Minfo=accel` shows `launching ... with gangs` counts far below device capacity, or a host `do k` loop wrapping a `!$acc parallel loop`.
- **Case B - Kernels Too Thin (fuse)**:
  - Back-to-back memory-bound elementwise kernels reading/writing the same global arrays, low register counts, minimal arithmetic intensity.
- **Case C - Kernel Too Fat (split/trim)**:
  - `ncu` `LaunchStats` reports `>64-96` registers/thread, local-memory spills, or occupancy capped by registers in one monolithic routine ported from a large Fortran physics subroutine (hundreds of lines, dozens of captured arrays, big automatic work arrays).

## Why this is slow

- **Launch overhead (A)**: every kernel launch costs ~5-15 us of CPU launch latency plus tail effects; a per-level launch over 100 levels burns milliseconds doing nothing, and tiny grids underfill SMs (a modern GPU needs tens of thousands of active threads to hide latency).
- **Unfused round-trips (B)**: 4 separate elementwise kernels over the same field read/write it 4 times across HBM; 1 fused kernel does all updates in registers in one pass.
- **Register spills (C)**: captured arrays and dynamically-indexed automatic arrays spill to local memory (off-chip), and high register use caps active warps per SM - the classic outcome of mechanically wrapping a 500-line host subroutine in one `!$acc parallel` region.

## The fix

### Case A: Collapse the Nest, Map Columns x Levels Deliberately

```fortran
! BEFORE: one launch per level from a host loop (launch storm, underfilled GPU)
do k = 1, nk
  !$acc parallel loop present(q)
  do i = 1, ni*nj
    q(i,k) = q(i,k) * scale(i,k) + tend(i,k)
  end do
  !$acc end parallel loop
end do

! AFTER: one kernel over the collapsed nest; first index still innermost
!$acc parallel loop collapse(2) present(q, scale, tend) &
!$acc   gang worker vector
do k = 1, nk
  do j = 1, nj
    do i = 1, ni
      q(i,j,k) = q(i,j,k) * scale(i,j,k) + tend(i,j,k)
    end do
  end do
end do
!$acc end parallel loop
```

Mapping guidance (from profiling, never folklore):

- Element = thread: `vector` length follows the unit-stride index (Fortran first index, e.g. `i` or level `k` when storage is `a(k,...)`).
- Column blocks: `gang` over columns, `worker` over levels - mirroring the sibling skill's League/Team/Vector hierarchy with OpenACC nouns. OpenMP target: `teams distribute collapse(2) parallel do simd`.
- **Omit size clauses** (`num_gangs`, `thread_limit`) unless `ncu` occupancy evidence justifies them - hardcoded sizes tuned for one GPU break on others (`library/portability-guardrails.md`).

### Case B: Fuse Elementwise Chains

```fortran
! BEFORE: two HBM passes + two launches per step
!$acc parallel loop present(tmp, a, b) ... tmp = a + b ...
!$acc parallel loop present(out, c)     ... out = tmp * c ...

! AFTER: single pass, tmp in a register (write the fused loop directly)
!$acc parallel loop present(out, a, b, c) collapse(2)
  out(i,j,k) = (a(i,j,k) + b(i,j,k)) * c(i,j,k)
```

> **IEEE 754 Note**: Fusing `a*b + c` shapes can enable FMA contraction the unfused version did not have. Keep strict flags during verification (`library/fp-repro-checks.md`) or explicitly accept and document the epsilon drift.

### Case C: Split Fat Kernels, Shrink Captured State

1. **Split at physical stage boundaries** (thermodynamics -> sedimentation -> flux update) into 2-3 kernels instead of one monolith - accept one extra launch to kill spills.
2. **Trim automatic work arrays**: replace dynamically-indexed local arrays with fixed-size small tiles or explicit device-resident scratch allocated once under the data region (`patterns/gpu-data-movement.md`).
3. **Pass only what the kernel touches**: a `present(...)` list naming forty arrays is a design smell - the captured-state list *is* the register budget conversation; split kernels or pass a packed subset.

## Verification

- **Case A (`nsys`)**: Kernel count per timestep collapses, average kernel duration rises, SM utilization (or `ncu` achieved occupancy) increases; total step time drops.
- **Case B (`nsys`/`ncu`)**: Fewer launches, lower DRAM bytes, shorter end-to-end time.
- **Case C (`ncu`)**: Re-run `cuobjdump`/LaunchStats: registers/thread drop, **local spills to 0**, occupancy rises - and confirm total kernel time actually improved (reducing registers *into* spills can be slower).
- **Numerical**: Pointwise rewrites must match within **`0 ULP`** under strict IEEE flags; fusion enabling FMA contraction is FP-reordering - verify per `library/fp-repro-checks.md`.
- **Portability**: Host fallback build produces identical results (`library/portability-guardrails.md`).

## Presenting this to the user

Highlight:
1. Which case applied (launch storm / thin kernels / fat kernel) and the profiler evidence.
2. Mapping chosen (collapse, gang/worker/vector or teams/distribute) and any size clauses justified by `ncu`.
3. Before/after kernel count, occupancy, DRAM bytes, registers/spills, end-to-end time, and IEEE 754 status.
