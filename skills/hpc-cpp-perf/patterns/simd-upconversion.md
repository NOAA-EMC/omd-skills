# Pattern: SIMD Upconversion (Host x86 AVX2/AVX-512 & Portable `Kokkos::SIMD`)

**Scope**: `[Both]` — Routes **Kokkos Portable** kernels to `Kokkos::Experimental::simd` / `ThreadVectorRange`, and **Host-Only x86 C++** to AVX2/AVX-512 with runtime CPU dispatch.

## When to apply

- **CPU profiling signals (`perf annotate` / `perf stat`)**: Compute-bound hot loop (low cache misses) executing scalar instructions (`addsd`/`mulsd`) or narrow 128-bit SSE (`addpd`/`mulpd`) on x86 hardware supporting AVX2 (`256-bit`) or AVX-512 (`512-bit`). Check `/proc/cpuinfo` for `avx2`, `fma`, and `avx512f`.
- **Source code signals**:
  - Host-only x86 loop using legacy SSE2 intrinsics (`_mm_*`) or failing to auto-vectorize under strict IEEE 754 flags.
  - Kokkos physics kernel on CPU `OpenMP` backend running scalar per column/level where vector-width packing (`Kokkos::Experimental::simd`) or `ThreadVectorRange` applies.

## Why this is slow

Scalar FP64 processes 1 element per instruction, SSE2 processes 2, AVX2 processes 4, and AVX-512 processes 8. Running scalar or SSE2 on an AVX-512 RDHPCS/WCOSS2 node leaves **75–87.5%** of vector ALU throughput unused.

## The fix

### Path A: Kokkos Portable Code (`Kokkos::Experimental::simd` — Kokkos 4.6+ / 5.x)

**Never** place `<immintrin.h>` inside Kokkos kernels (`library/portability-guardrails.md`). Use `<Kokkos_SIMD.hpp>` (which lowers to AVX2/AVX-512/SVE on CPU and scalar/SIMT lanes on GPU):

```cpp
#include <Kokkos_Core.hpp>
#include <Kokkos_SIMD.hpp>

using simd_t = Kokkos::Experimental::simd<double>;
constexpr std::size_t W = simd_t::size();

// Vectorized over contiguous unit-stride dimension (works on CPU SIMD + GPU SIMT)
Kokkos::parallel_for("scale_simd", Kokkos::RangePolicy<>(0, n / W),
  KOKKOS_LAMBDA(const std::size_t iv) {
    const std::size_t i = iv * W;
    // Kokkos 5.0+: simd_unchecked_load / simd_unchecked_store
    auto vx = Kokkos::Experimental::simd_unchecked_load<simd_t>(
        &x(i), Kokkos::Experimental::simd_flag_default);
    auto vy = Kokkos::Experimental::simd_unchecked_load<simd_t>(
        &y(i), Kokkos::Experimental::simd_flag_default);
    simd_t res = vy + simd_t(alpha) * vx;
    Kokkos::Experimental::simd_unchecked_store(
        res, &y(i), Kokkos::Experimental::simd_flag_default);
  });
// Handle scalar tail for i in [(n / W) * W, n)
```

*(For Kokkos 4.6–4.7 before `simd_unchecked_load`, use `vx.copy_from(&x(i), Kokkos::Experimental::element_aligned_tag{})` and `res.copy_to(...)`. Always verify API against `omd-mcp`.)*

### Path B: Host-Only x86 C/C++ (AVX2 / AVX-512 + Runtime Dispatch)

1. Check first whether `__restrict__` (`patterns/missing-restrict.md`) + `target_clones("default", "avx2", "avx512f")` (`library/cpu-dispatch.md`) lets GCC/Clang/icpx auto-vectorize cleanly.
2. If hand-written intrinsics are required, implement AVX2 (`__m256d`) and AVX-512 (`__m512d`) variants inside `[[gnu::target(...)]]` functions, include a scalar tail for `n % width`, add `_mm256_zeroupper()` at AVX↔SSE boundaries (`patterns/missing-vzeroupper.md`), and wire them via `library/cpu-dispatch.md`:

```cpp
#include <immintrin.h>
#include <cstddef>

[[gnu::target("avx512f")]]
static void saxpy_avx512(double* __restrict__ y, const double* __restrict__ x,
                         double a, std::size_t n) {
  const __m512d va = _mm512_set1_pd(a);
  std::size_t i = 0;
  for (; i + 8 <= n; i += 8) {
    __m512d vx = _mm512_loadu_pd(x + i);
    __m512d vy = _mm512_loadu_pd(y + i);
    // Use separate mul + add if strict no-FMA IEEE 754 is required:
    __m512d vr = _mm512_add_pd(vy, _mm512_mul_pd(va, vx));
    _mm512_storeu_pd(y + i, vr);
  }
  for (; i < n; ++i) y[i] += a * x[i];
  _mm256_zeroupper();
}
```

## Verification

- **ISA check**: Inspect `perf annotate` or `objdump -d` to confirm `ymm` (`vaddpd`/`vmulpd`) or `zmm` instructions execute in the hot loop.
- **IEEE 754 check**: Pointwise SIMD (with matching FMA policy) must match strict IEEE 754 baseline within **`0 ULP`**. Horizontal SIMD reductions reorder summation and must be verified per `library/fp-repro-checks.md`.
- **Portability**: For Path A, compile and run on both CPU (`OpenMP`) and GPU (`CUDA`/`HIP`/`SYCL`). For Path B, test the runtime dispatch fallback on a non-AVX-512 target or verify all `[[gnu::target]]` branches.

## Presenting this to the user

State:
1. Whether Path A (`Kokkos::Experimental::simd`) or Path B (host-only AVX2/AVX-512 + runtime dispatch) was used and why.
2. Vector width upgrade (e.g., scalar -> AVX2 4-wide FP64 or AVX-512 8-wide FP64) and scalar tail handling.
3. Measured speedup, IPC/throughput change, and IEEE 754 ULP verification.
