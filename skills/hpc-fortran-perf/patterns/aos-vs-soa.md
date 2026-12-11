# Pattern: Array-of-Types (AoS) vs Structure-of-Arrays (SoA) in Hot Loops

**Scope**: `[Host Fortran]` — Host kernels over derived-type arrays; device kernels inherit the same stride problem amplified by coalescing rules.

## When to apply

- **CPU profiling signals (`perf annotate` / vectorization report)**: Hot loop strides by `sizeof(type)` per element touching one component (`grid(i)%temp`), report shows strided/gather accesses or "not vectorized" with dependence through components.
- **Source code signals**:
  - Arrays of types (`type(cell) :: grid(ncells)`) where kernels touch 1-3 hot components but each element's record is hundreds of bytes.
  - Type-bound procedure calls (`call grid(i)%advance()`) or `CLASS` polymorphic dummies inside element loops (see also `patterns/non-inlined-calls.md`).
  - Component access through pointers (`ptr%field`) where the compiler cannot prove unit stride.

## Why this is slow

In an array-of-types, consecutive hot values (`grid(1)%temp`, `grid(2)%temp`, ...) are separated by the full record size. Every cache line fetched delivers one useful value; SIMD loads become gathers; GPU warps fetch one sector per thread. A structure-of-arrays (`temp(ncells)` as its own array) makes hot values adjacent: full cache-line utilization, unit-stride vector loads, coalesced device accesses - typically several-fold on memory-bound kernels, before any algorithmic change.

## The fix

Keep the AoS as the *ownership* structure if the model needs it, but give hot kernels a SoA view - either by redesigning the storage or by maintaining packed hot-component arrays updated at the same synchronization points as halos:

```fortran
! BEFORE: AoS - temp values stride by sizeof(cell)
type :: cell_t
  real(real64) :: temp, press, humid          ! ... 40 more components ...
  real(real64) :: work(128)
end type cell_t
type(cell_t) :: grid(ncells)
do i = 1, ncells
  grid(i)%temp = grid(i)%press * grid(i)%humid  ! stride = sizeof(cell_t)
end do

! AFTER: SoA hot arrays (structure-of-arrays)
real(real64), allocatable :: temp(:), press(:), humid(:)
do i = 1, ncells
  temp(i) = press(i) * humid(i)                 ! unit stride, vectorizes
end do
```

Notes:

- **Hybrid layouts are legitimate**: keep cold/metadata components in the type, extract the 2-5 hot fields into component arrays owned by the same module/type, and update both at halo-exchange points. Document which copy is authoritative inside kernels.
- **Polymorphism**: a `CLASS(cell_t)` dummy or type-bound call per element imposes dynamic dispatch the vectorizer cannot see through - pass concrete component arrays into kernels, keep the polymorphic layer at the call-graph level above the loop.
- **Component pointers**: if components are `pointer`s, the stride is unknowable at compile time; the SoA fix (owned allocatables) removes the question.

## Verification

- **Compiler report**: hot loop vectorizes with unit-stride loads (no gathers).
- **Profiling**: `perf stat` LLC misses / bytes-per-element drop sharply; on GPU, `ncu` sectors-per-request approaches ideal.
- **Numerical**: Pure layout change is **`0 ULP`** (same arithmetic, same order) - any diff points at stale-cache bugs between AoS and SoA copies (`library/fp-repro-checks.md`).

## Presenting this to the user

Report:
1. The AoS stride (`sizeof(type)` bytes per hot value) vs. unit-stride SoA.
2. Whether storage was redesigned or a packed hot-array mirror is maintained (and its sync points).
3. Before/after memory traffic, vectorization status, and `0 ULP` verification.
