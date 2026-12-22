# Pattern: Parallel Accumulator (Breaking FP Dependency Chains)

**Scope**: `[Both]` — Host Fortran loops and OpenACC/OpenMP-target inner reductions.

> **IEEE 754 Reassociation Warning**: Splitting a scalar sum into multiple accumulators or parallel reductions reorders floating-point additions (`(a + b) + c != a + (b + c)`). You **must** document this at the subroutine boundary and verify tolerances per `library/fp-repro-checks.md`.

## When to apply

- **CPU profiling signals (`perf annotate` / vectorization report)**: Hot reduction loop shows low IPC (`< 1.0-1.5`) with low cache misses; report cites "reduction dependence" or the single accumulator register is read/written every iteration (`vaddsd`, `vfmadd*sd`).
- **GPU profiling signals (`ncu`)**: Inner serial reduction inside a kernel shows high instruction-dependency stalls.
- **Source code signals**: Single scalar accumulator in a straight-line hot loop: `sum = sum + a(i)*b(i)`, `total = total + x(i)`, or running `min`/`max` reductions over columns/levels.

## Why this is slow

IEEE 754 FP addition and FMA have a latency of **3-5 cycles** on modern x86 and GPU pipelines, even though the hardware can issue **2 FMAs per cycle** (throughput = 0.5 cycles). A single accumulator forces iteration `i+1` to wait ~4 cycles for iteration `i` - leaving **80-90% of FP execution units idle**.

## The fix

### Level 1: Multi-Accumulator Unrolling (Serial Host Loop)

Use **4 independent partial sums** (enough to saturate a 4-cycle FMA pipeline); combine pairwise at the end:

```fortran
! BEFORE: single loop-carried dependency chain (also see slow-intrinsics)
s = 0.0_real64
do i = 1, n
  s = s + a(i)*b(i)
end do

! AFTER: 4 independent accumulators (reorders FP summation; document epsilon)
s0 = 0.0_real64; s1 = 0.0_real64; s2 = 0.0_real64; s3 = 0.0_real64
do i = 1, n - 3, 4
  s0 = s0 + a(i)  *b(i)
  s1 = s1 + a(i+1)*b(i+1)
  s2 = s2 + a(i+2)*b(i+2)
  s3 = s3 + a(i+3)*b(i+3)
end do
s = (s0 + s1) + (s2 + s3)
do i = 1 + 4*(n/4), n   ! scalar tail: first index not covered by the unrolled loop
  s = s + a(i)*b(i)
end do
```

(For `n < 4` the unrolled loop body never executes and the tail covers every element - no special case needed; verify the tail start formula at `n = 4, 5, 8, 9` when adapting this snippet.)

### Level 2: OpenMP Parallel Reduction

Replace the serial loop with `!$omp parallel do reduction(+:s)` (each thread accumulates privately, combined once at region end) - or `reduction(min:)`/`(max:)` for extrema. Adding `simd` to a reduction clause is an explicit reassociation assertion; use it only after Level 1 reasoning. On device, the equivalent is `!$acc loop reduction(+:s)` / `!$omp target ... reduction(+:s)`.

### Level 3: Let the Vectorizer Reduce

A unit-stride loop with `!$omp simd reduction(+:s)` (or a compiler-proven reduction) vectorizes into multiple vector accumulators automatically - the portable way to reach AVX2/AVX-512 reduction throughput without hand unrolling (see `patterns/simd-vectorization-blockers.md`).

## Verification

- **Numerical (FP-reordering)**: Verify zero `NaN`/`Inf` and check Abs/Rel error against the serial strict IEEE 754 reference (`library/fp-repro-checks.md`; typically `<= 4096 ULP`). For ill-conditioned sums (near-cancellation), use pairwise or Kahan/Neumaier compensated accumulators instead.
- **CPU profile (`perf stat`)**: Confirm IPC increases substantially (`>= 2x` vs. serial) and wall-clock drops (expect ~3-4x for Level 1, more with vectorization).
- **Report**: vectorization report shows the reduction vectorized (no scalar remainder loop dominating); on GPU, `ncu` dependency stalls drop.

## Presenting this to the user

Highlight:
1. Explicit note that FP summation order changed and the measured max Abs/Rel error vs. the serial IEEE 754 reference.
2. Before/after IPC (`perf stat`) or kernel duration (`nsys`/`ncu`).
3. Which level was selected (multi-accumulator, OpenMP reduction, or `simd` reduction) and why.
