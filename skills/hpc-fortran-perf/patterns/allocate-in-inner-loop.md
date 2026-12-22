# Pattern: Allocate-in-Loop (Heap and Automatic-Array Churn in Kernels)

**Scope**: `[Host Fortran]` — Host kernels; device allocatables route through `patterns/gpu-data-movement.md`.

## When to apply

- **CPU profiling signals (`perf`)**: Significant samples in `malloc`/`calloc`/`free` or first-touch minor page faults attributed to timestep/physics subroutines; syscalls (`brk`/`mmap`) visible under `strace` inside run loops.
- **Source code signals**:
  - `allocate(tmp(...))` / `deallocate(tmp)` pairs inside timestep loops, per-column loops, or per-call in hot subroutines.
  - Large automatic arrays (`real(dp) :: work(ni,nj,nk)`) sized by dummy arguments in hot subroutines - stack allocation plus (for `SAVE`-less automatic arrays) zeroing semantics per call where the compiler must initialize.
  - Allocatable function results allocated per call and copied into a persistent array (`tend = tendency(q)` written in allocate-and-return style).

## Why this is slow

Heap allocation is serialized, lock-protected library work (and a TLB/page-fault lottery) executed *inside* the compute loop, serializing OpenMP threads on the allocator lock; repeated same-size alloc/free also fragments memory and evicts hot data from cache. Automatic arrays avoid the allocator but pay stack probing/zeroing per call and risk silent stack overflow at model resolutions. Either way the cost scales with timesteps x columns, not with useful FLOPs.

## The fix

Allocate workspace **once at initialization**, reuse it every call, and make the lifetime explicit in the type/module structure:

```fortran
! BEFORE: allocate/deallocate per call (per column in the worst case)
subroutine physics_tile(qin, qout, ni, nj)
  real(real64), intent(in)  :: qin(ni,nj)
  real(real64), intent(out) :: qout(ni,nj)
  real(real64), allocatable :: tmp(:,:)
  allocate(tmp(ni,nj))          ! heap traffic + first-touch faults, every call
  ...
  deallocate(tmp)
end subroutine

! AFTER: workspace owned by an explicit state type/module, allocated once
module model_workspace
  real(real64), allocatable :: tmp(:,:)   ! allocated in init_workspace(ni,nj)
contains
  subroutine physics_tile(qin, qout, ni, nj)
    ...
    ! use module tmp(:,:) directly; no allocate/deallocate in the kernel
  end subroutine
end module
```

Notes:

- **Thread safety**: module-owned scratch shared across OpenMP threads must be privatized per thread or sized with a leading thread dimension - prefer an explicit workspace *type* instance per thread/task over module globals when the kernel goes parallel.
- **Small fixed scratch** is fine as automatic arrays when the size is a compile-time constant and small (a few KB); the pattern bites at field-sized or dummy-sized automatic arrays.
- **Allocatable results**: return into a preallocated `intent(out)` dummy (see `patterns/array-temporaries.md`) instead of allocate-and-copy per call.

## Verification

- **Profiling**: `perf record` allocator samples and `strace` allocation syscall counts inside the run loop drop to ~zero; minor-fault counts (`perf stat -e minor-faults`) stabilize after warm-up.
- **Scaling**: OpenMP thread scaling no longer flattens on allocator-lock contention.
- **Numerical**: Strictly **`0 ULP`** (allocation placement does not change arithmetic; `library/fp-repro-checks.md`).

## Presenting this to the user

Report:
1. Where allocation was happening (per call/column/timestep) and what it cost.
2. The new owner/lifetime of the workspace (init-time allocation, per-thread instances where needed).
3. Before/after allocator time and `0 ULP` verification.
