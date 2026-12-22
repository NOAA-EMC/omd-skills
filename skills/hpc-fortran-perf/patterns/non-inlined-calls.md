# Pattern: Non-Inlined Calls Blocking Vectorization (Separate Compilation & Module Cycles)

**Scope**: `[Host Fortran]` — Host kernels; device kernels additionally need the callee to be visible to the offload compiler (`patterns/gpu-kernel-launch-overhead.md`).

## When to apply

- **CPU profiling signals (vectorization report)**: Loop refused vectorization with "unsupported data dependence: call to subroutine with unknown side effects", or the report shows the loop body is a single opaque call.
- **Profiling signals (`perf`)**: Hot symbol is a thin wrapper subroutine whose real work happens in a callee that is never inlined (call overhead + lost vectorization across the boundary).
- **Source code signals**:
  - Hot loops call external (non-module, non-`PURE`) subroutines/functions whose bodies the compiler cannot see in the same compilation unit.
  - Circular `USE` associations forcing helpers into a low-level module that cannot be inlined upward, or helper procedures declared without `PURE` despite having no side effects.
  - Type-bound procedures / procedure pointers / `SELECT TYPE` dispatch inside element loops.

## Why this is slow

A loop body the compiler cannot see through is a black box: it must assume the call reads/writes any memory, so it cannot vectorize, cannot hoist invariants, cannot keep values in registers across the call, and pays call/return overhead per element (or per column). The arithmetic inside the callee may be perfect - the boundary is the pessimization.

## The fix

Make the dependency visible and legal to exploit, in escalating order:

1. **`PURE` (and `ELEMENTAL` where applicable)**: a `PURE` function/subroutine promises no side effects beyond its dummies - the compiler may inline it and vectorize around it. Most math helpers (tendencies, limiters, equation-of-state evaluations) qualify once accidental `SAVE`/file-I/O/module writes are removed.
2. **Module procedures**: implement helpers as `CONTAINS` procedures of the using module (or a dependency-free utility module) so the body is visible in the same compilation. Break `USE` cycles by moving shared helpers *down* into a leaf module both sides can `USE`.
3. **IPO/LTO at link**: if the structure cannot change, enable whole-program optimization (`ifx -ipo`, `gfortran -flto`) so cross-module inlining happens anyway (`library/compiler-and-vectorization.md`).
4. **Hoist the call**: if the helper truly must stay opaque (vendor library), call it once per column/field with arrays, not once per element - the call boundary then amortizes.

```fortran
! BEFORE: opaque external call per element blocks vectorization
do i = 1, n
  y(i) = saturation_adjust(x(i), q(i))   ! external, side effects unknown
end do

! AFTER: PURE module function - inlinable, vectorizable
module physics_kernels
contains
  pure elemental real(real64) function saturation_adjust(x, q)
    real(real64), intent(in) :: x, q
    saturation_adjust = x - 0.5_real64*q*q
  end function
end module
```

## Verification

- **Compiler report**: loop now vectorizes; report explicitly lists the inlined callee or drops the "unknown side effects" diagnostic.
- **Disassembly (`objdump -d`)**: callee body present inline in the loop (no `call` in the innermost body), vector registers used.
- **Numerical**: inlining alone is **`0 ULP`**; if the restructured helper also reassociates arithmetic, verify per `library/fp-repro-checks.md`.

## Presenting this to the user

Report:
1. The call boundary that blocked optimization (species: external/non-PURE/module cycle).
2. The fix level chosen (PURE+ELEMENTAL, module relocation, IPO/LTO, or hoisting).
3. Before/after vectorization-report evidence, call overhead removal, and `0 ULP` verification.
