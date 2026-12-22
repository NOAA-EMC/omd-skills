# Pattern: Parallel Accumulator (Breaking FP Dependency Chains)

**Scope**: `[Both]` — Host C/C++ loops AND Kokkos CPU/team inner reductions.

> **IEEE 754 Reassociation Warning**: Splitting a scalar sum into multiple accumulators or parallel reductions reorders floating-point additions (`(a + b) + c != a + (b + c)`). You **must** document this at the function boundary and verify ULP/relative tolerances per `library/fp-repro-checks.md`.

## When to apply

- **CPU profiling signals (`perf annotate` / `perf stat`)**: Hot reduction loop shows low IPC (`< 1.0–1.5`) with low cache misses, and a single FP register (`xmm0`/`ymm0`) is read and written on every iteration (`vaddsd`, `vfmadd231sd`).
- **GPU profiling signals (`ncu`)**: Inner serial reduction inside a `TeamPolicy` or `RangePolicy` kernel shows high instruction-dependency stalls (`Stall Short Scoreboard` / math latency chain).
- **Source code signals**: Single scalar accumulator in a straight-line hot loop: `sum += a[i] * b[i]`, `total += x[i]`, or running `min`/`max`.

## Why this is slow

IEEE 754 FP addition and FMA have a latency of **3–5 cycles** on modern x86 and GPU pipelines, even though the hardware can issue **2 FMAs per cycle** (throughput = 0.5 cycles). A single accumulator forces iteration `i+1` to wait 4 cycles for iteration `i` to finish—leaving **80–90% of FP execution units idle**.

## The fix

### Level 1: Portable Multi-Accumulator Unrolling (Host C++ or Kokkos Inner Loop)

Use **4 independent accumulators** (enough to saturate a 4-cycle FMA pipeline with 2 ports on CPU or improve ILP inside a thread):

```cpp
// BEFORE: Single loop-carried dependency chain
double dot_serial(const double* __restrict__ a, const double* __restrict__ b, std::size_t n) {
  double sum = 0.0;
  for (std::size_t i = 0; i < n; ++i) {
    sum += a[i] * b[i];
  }
  return sum;
}

// AFTER: 4 independent accumulators (reorders FP summation; document rounding eps)
double dot_unrolled(const double* __restrict__ a, const double* __restrict__ b, std::size_t n) {
  double s0 = 0.0, s1 = 0.0, s2 = 0.0, s3 = 0.0;
  std::size_t i = 0;
  for (; i + 3 < n; i += 4) {
    s0 += a[i]     * b[i];
    s1 += a[i + 1] * b[i + 1];
    s2 += a[i + 2] * b[i + 2];
    s3 += a[i + 3] * b[i + 3];
  }
  double sum = (s0 + s1) + (s2 + s3);
  for (; i < n; ++i) sum += a[i] * b[i];
  return sum;
}
```

### Level 2 (Kokkos Portable): `Kokkos::parallel_reduce`

Inside Kokkos, replace serial host/team sums with `Kokkos::parallel_reduce` (or `Kokkos::parallel_reduce(Kokkos::ThreadVectorRange(team, n), ...)` inside a team kernel), which builds a portable parallel reduction tree across CUDA, HIP, SYCL, and OpenMP.

### Level 3 (Host-Only x86 C++): SIMD Multi-Accumulator + Runtime Dispatch

For peak x86 host throughput (8–15× over scalar), combine 4 independent `AVX2`/`AVX-512` vector accumulators (`__m256d`/`__m512d`) wired through `library/cpu-dispatch.md` (see `patterns/simd-upconversion.md`).

## Verification

- **Numerical (FP-reordering)**: Verify zero `NaN`/`Inf` and check Abs/Rel/ULP difference against the serial strict IEEE 754 reference (`library/fp-repro-checks.md`; typically `<= 4096 ULP`). If the sum is ill-conditioned (near-cancellation), use pairwise or Kahan/Neumaier compensated accumulators.
- **CPU profile (`perf stat`)**: Confirm IPC increases substantially (`>= 2x` vs. serial) and wall-clock time drops (expect ~3–4× for Level 1 scalar unrolling, 8–15× for Level 3 AVX2/AVX-512).
- **Kokkos**: Verify `has_parallel_reductions: true` in `chiefport-mcp` Stage 5 evidence if applicable.

## Presenting this to the user

Highlight:
1. Explicit note that FP summation order changed and the measured max Abs/Rel/ULP error vs. serial IEEE 754 reference.
2. Before/after IPC (`perf stat`) or kernel duration (`nsys`/`ncu`).
3. Whether Level 1 (portable), Level 2 (Kokkos reduction), or Level 3 (host-only SIMD + runtime dispatch) was selected.
