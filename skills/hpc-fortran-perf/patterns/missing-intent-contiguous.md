# Pattern: Missing `INTENT`/`CONTIGUOUS` - Copy-In/Copy-Out and Runtime Guards

**Scope**: `[Both]` — Host Fortran subroutines and OpenACC/OpenMP-target kernels. Fortran analog of the sibling skill's `restrict` pattern: Fortran's aliasing rules help the compiler, but only if the dummy's shape/contiguity contract tells it so.

## When to apply

- **CPU profiling signals (vectorization report)**: "versioned for aliasing" with a runtime overlap check around the loop, "not vectorized" due to assumed aliasing between dummy and module data, or bulk copies attributed to subroutine entry/exit.
- **GPU signals (`-Minfo=accel`)**: Implicit `copyin`/`copyout` of assumed-shape dummies or section arguments at every kernel launch.
- **Source code signals**:
  - Assumed-shape dummies declared without `CONTIGUOUS` but always called with whole arrays (compiler must still handle the general strided case).
  - Strided section arguments (`a(:, j)`, `a(i1:i2:2, :)`, `a(1:ni)` column slices of a larger array) passed to hot subroutines.
  - Pointer dummies or default-`INTENT` dummies where the compiler cannot prove read-only vs. written state.

## Why this is slow

An assumed-shape dummy `real :: x(:)` may be non-contiguous when the actual argument is a section. If any call passes a strided section, the compiler must generate copy-in/copy-out temporaries at every call - or, fearing that case, insert runtime alias/contiguity guards around every loop and refuse to vectorize. `INTENT` alone does not fix this: it declares direction, not storage. The compiler needs the *contiguity guarantee* to emit unit-stride code with no copies.

## The fix

Declare the contract the hot paths actually use - `CONTIGUOUS` + explicit `INTENT` - and pass whole arrays (or provably unit-stride sections):

```fortran
! BEFORE: may copy-in/out per call; runtime guards in every loop
subroutine scale_add(y, x, a, n)
  real(real64), intent(inout) :: y(n)   ! explicit-shape: no contiguity info for vectorizer
  real(real64), intent(in)    :: x(n)
  ...
end subroutine

! AFTER: contiguous contract, no copies, no guards (F2008 CONTIGUOUS)
subroutine scale_add(y, x, a)
  use iso_fortran_env, only : real64
  real(real64), contiguous, intent(inout) :: y(:)
  real(real64), contiguous, intent(in)    :: x(:)
  real(real64), intent(in) :: a
  integer :: i
  do i = 1, size(x)
    y(i) = y(i) + a*x(i)
  end do
end subroutine
```

Rules and edge cases:

- **`CONTIGUOUS` is a promise at every call site**: if any caller passes a strided section to a `contiguous` dummy, the compiler inserts a copy anyway (correct, but slow). Audit call sites; pass whole arrays or pack explicitly once.
- **Column slices are fine**: `a(:, j)` on `a(ni, nj)` is contiguous in its (only) dimension - the killer sections are strided in the first index (`a(i1:i2:2, :)`, `a(:, ::2)` transposes).
- **Scalar dummies**: pass hot scalars by reference (default) is fine; `VALUE` only helps such if the compiler proves no aliasing with module arrays the routine also writes - it is not a vectorization switch by itself.
- **Pointer dummies** (`real, pointer :: x(:)`) defeat contiguity knowledge unless the target is known contiguous at the call; prefer assumed-shape `contiguous` dummies in hot interfaces.

## Verification

- **Compiler report**: confirm the runtime alias/contiguity guard disappears and no copy-in/copy-out temporaries are listed around the call (`library/compiler-and-vectorization.md`).
- **Profiling**: `perf annotate` shows vector instructions in the loop; call-site copies vanish from `perf record`.
- **Correctness (B4B-preserving)**: assert **`0 ULP`** under strict IEEE flags AND audit call sites that any strided section passed to a `contiguous` dummy is an intentional, measured copy (`library/fp-repro-checks.md`).

## Presenting this to the user

State:
1. Which dummies gained `CONTIGUOUS`/`INTENT` and which call sites changed from sections to whole arrays.
2. Confirmation that remaining strided-section calls are deliberate and measured.
3. Compiler-report change (guard removed), measured speedup, and `0 ULP` verification.
