# Pattern: GPU Data Movement (Data Clauses and Async Queues)

**Scope**: `[GPU Offload]` — OpenACC (`!$acc`) and OpenMP target (`!$omp target`) Fortran kernels. Fortran analog of the sibling skill's sync/overlap pattern.

## When to apply

- **GPU profiling signals (`nsys` / `-Minfo=accel`)**:
  - `cuda_gpu_mem_time_sum` shows H2D/D2H transfers exceeding **25%** of total GPU runtime while kernels are short.
  - `nvfortran -Minfo=accel` prints `Generating implicit copyin/copyout/tofrom for ...` on most kernels in the timestep loop.
  - Timeline shows large idle gaps between kernels (copies serialized between them) or unified-memory page-fault storms on first-touch iterations.
- **Source code signals**:
  - `copyin`/`copyout`/`tofrom` (OpenACC) or `map(tofrom:...)` (OpenMP target) clauses on kernels inside timestep loops.
  - `!$acc update self/host(...)` calls every timestep for fields never consumed on host until output time.
  - No outer data region: every kernel re-declares its data movement.

## Why this is slow

PCIe/NVLink host-device transfers run 10-50x slower than GPU HBM bandwidth. A `tofrom` clause on every kernel copies each field to the device **and back** per launch - 2 crossings per kernel per timestep - plus allocation/free overhead if the runtime cannot reuse device allocations. The compute may be 10 us while its data movement is 200 us.

## The fix

### 1. One Outer Data Region, `present` Kernels Inside

```fortran
! BEFORE: data clauses on every kernel -> full H2D+D2H copies per kernel per step
do step = 1, nsteps
  !$acc parallel loop copyin(q, tend) copyout(q)
  do k = 1, nk
    do i = 1, ni
      q(i,k) = q(i,k) + dt*tend(i,k)
    end do
  end do
  !$acc end parallel loop
  !$acc update host(q)          ! diagnostics read q every step "just in case"
end do

! AFTER: one data region for the whole run segment; kernels present-only
!$acc data copy(q, tend, flux) copyin(dt)
do step = 1, nsteps
  !$acc parallel loop present(q, tend)
    ...
  !$acc end parallel loop
  !$acc parallel loop present(q, flux) async(1)
    ...
  !$acc end parallel loop
  !$acc wait(1)                  ! queue drained only where ordering matters
end do
!$acc update self(q)             ! host sees q once, at output/finalize time
!$acc end data
```

OpenMP target equivalent: one `!$omp target data map(tofrom:q) map(to:tend)` region enclosing the loop; kernels become `!$omp target teams distribute parallel do` with `use_device_addr` where MPI needs the pointer (see `patterns/mpi-gpu-aware-staging.md`); `!$omp target update to/from(...)` only at genuine host-consumption points.

### 2. Overlap Copies and Kernels on Async Queues

- Producer/consumer chains that must stay ordered on one queue need no `wait` between kernels - delete defensive waits.
- Independent chains (halo pack vs. interior compute) go on different queues: `async(1)` for halo work while interior runs on the default queue; `!$acc wait(1)` only before MPI/host consumption. MPI interplay is in `patterns/mpi-gpu-aware-staging.md`.
- Scalar results consumed on host every step (convergence norms) force a sync per step by nature; compute the norm on the device and transfer only the scalar. Preserve the convergence check cadence unless the project explicitly accepts and validates a change to the stopping rule.

### Unified Memory Caveat

Managed/unified memory hides missing clauses by faulting pages across PCIe on first touch - correct but slow, and the fault cost lands on whichever kernel touches first. Prefer explicit data regions; treat "it runs slower without `-gpu=unified`" as a data-clause bug report, not a tuning result.

## Verification

- **Timeline (`nsys`)**: Re-run `nsys profile --trace=cuda,nvtx,osrt`; verify PCIe H2D/D2H share drops below **25%** (ideally `<5%` inside compute loops), no per-kernel implicit copies in `-Minfo=accel` output, and kernels back-to-back without copy gaps.
- **Profiling**: Confirm end-to-end timestep wall time drops (not just kernel time - copies were the kernel's hidden cost).
- **Numerical**: Strictly **B4B-preserving (`0 ULP`)** - any difference indicates a missing `update` at a genuine host-consumption point (stale host copy read by diagnostics) or a removed queue wait that was load-bearing. Check both!

## Presenting this to the user

Report:
1. Specific copy traps removed (per-kernel clauses, per-step `update`, defensive waits).
2. Before/after `cuda_gpu_mem_time_sum` percentage and end-to-end timestep speedup.
3. Confirmation of `0 ULP` verification on host-fallback and GPU builds.
