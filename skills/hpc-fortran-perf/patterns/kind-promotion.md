# Pattern: Kind Promotion & Mixed-Kind Arithmetic in Hot Loops

**Scope**: `[Host Fortran]` — Any host loop (and device kernels, where conversions cost registers).

## When to apply

- **CPU profiling signals (`perf annotate` / vectorization report)**: Conversion instructions (`cvtsi2sd`, `cvtss2sd`, `cvtsd2ss`) dominating an otherwise clean loop; report notes mixed-type operations preventing vectorization.
- **Source code signals**:
  - FP64 variables multiplied by default-`real` literals: `x*0.5`, `y + 1.0e0` on `real(real64)` data (the literal is `real32`; every element pays a conversion).
  - `dble(i)` / `real(i)` casts per element inside loops over integer indices.
  - Integer division in FP context: `scale = i/n` with integer `i, n` (truncates! correctness bug *and* conversion pattern once "fixed" ad hoc).
  - `real*4`/`real*8` extension kinds mixed with `iso_fortran_env` kinds across a routine boundary.
  - Generic intrinsic resolution through default-kind temporaries (`sum` of a `real64` array accumulated into a default-`real` scalar).

## Why this is slow

Every mixed-kind operation inserts a promote-compute-demote sequence per element: extra instructions, register pressure, and frequently a *narrower* vector width (the loop vectorizes at the lesser kind, or not at all). The integer-division variant is worse: it is also wrong, and the "fix" discovered in profiling (`dble(i)/dble(n)` per element) still pays conversions where a hoisted reciprocal would do.

## The fix

Make kinds uniform and explicit, and hoist conversions of loop-invariant quantities out of the loop:

```fortran
! BEFORE: conversions per element + integer-division trap
do i = 1, n
  y(i) = y(i) + x(i)*0.5 + dble(i)/dble(n)   ! real32 literal, per-element casts
end do

! AFTER: uniform real64, invariants hoisted
use iso_fortran_env, only : real64
inv_n = 1.0_real64 / real(n, real64)          ! once, outside the loop
do i = 1, n
  y(i) = y(i) + x(i)*0.5_real64 + real(i, real64)*inv_n
end do
```

Notes:

- **Audit the whole expression**, not just literals: intrinsic results (`sqrt`, `exp`) follow their argument's kind; a single `real32` in a chain down-converts the chain's vector form.
- **Accumulator kinds**: reductions must accumulate in the widest kind present (`sum` with a `real64` seed); a default-`real` accumulator silently returns FP32-precision results from FP64 data - a correctness issue before it is a performance one.
- **Legacy `real*8` code**: migrating extension kinds to `iso_fortran_env` parameters is mechanical (`real*8` -> `real(real64)`); do it module-by-module with the `0 ULP` gate below, not in a tree-wide regex.

## Verification

- **Compiler report / disassembly**: conversion instructions gone from the hot loop; loop vectorizes at full FP64 width.
- **Numerical**: **`0 ULP`** when only literals/casts are made explicit (values unchanged); if an accumulator kind is *widened*, results legitimately change in last bits - re-baseline tolerances per `library/fp-repro-checks.md` and say so.
- **Correctness**: integer-division sites fixed under this pattern must get a targeted unit test (the values were wrong before; flag it, don't bury it).

## Presenting this to the user

Report:
1. The mixed-kind sites found (literals, casts, accumulator kinds, integer division).
2. Before/after disassembly or report evidence (conversions removed, width achieved).
3. `0 ULP` confirmation - or, for widened accumulators/fixed integer division, the explicit re-baselining note.
