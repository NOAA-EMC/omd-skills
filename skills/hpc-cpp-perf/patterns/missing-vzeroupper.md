# Pattern: Missing `vzeroupper` at AVX ↔ SSE Boundaries

**Scope**: `[Host C++ Only]` — x86_64 only; never emit inside Kokkos portable kernels.

## When to apply

- **CPU profiling signals (`perf stat` / Intel VTune)**: Elevated `OTHER_ASSISTS.ANY` or AVX↔SSE transition penalties when a binary mixes hand-written AVX2/AVX-512 functions (or `-mavx2` translation units) with legacy SSE-compiled libraries (`libc`, `libm`, system `.so`).
- **Source code signals**: Hand-written x86 inline assembly or `[[gnu::target("avx2")]]` / `[[gnu::target("avx512f")]]` intrinsic functions that touch `YMM`/`ZMM` registers without emitting `_mm256_zeroupper()` / `vzeroupper` before calling or returning to SSE code.

## Why this is slow

On x86 microarchitectures, executing legacy non-VEX SSE instructions while the upper 128/384 bits of `YMM0–YMM15` / `ZMM0–ZMM15` are dirty triggers an expensive state save/restore assist (tens to hundreds of cycles per transition).

## The fix

- **In C/C++ intrinsic functions**: Call `_mm256_zeroupper()` immediately before returning (compilers usually emit `vzeroupper` automatically for `[[gnu::target("avx2")]]` functions, but explicit `_mm256_zeroupper()` guarantees it at call boundaries to non-AVX callbacks and makes intent auditable).
- **In inline assembly**: Emit `vzeroupper` at the end of any asm block that writes `YMM`/`ZMM0–15` registers, and annotate with `/* CPUID: AVX */`.

```cpp
[[gnu::target("avx2")]]
void scale_avx2(double* __restrict__ x, double a, std::size_t n) {
  __m256d va = _mm256_set1_pd(a);
  std::size_t i = 0;
  for (; i + 4 <= n; i += 4) {
    _mm256_storeu_pd(x + i, _mm256_mul_pd(_mm256_loadu_pd(x + i), va));
  }
  for (; i < n; ++i) x[i] *= a;
  _mm256_zeroupper(); // Prevent AVX->SSE transition penalty on return
}
```

## Verification

- **Disassembly (`objdump -d`)**: Confirm `vzeroupper` appears before `ret` and before indirect calls into non-AVX code.
- **Profiling (`perf stat`)**: Verify transition assist counters drop and mixed-ISA call latency normalizes.
- **Numerical**: Strictly **`0 ULP`** (B4B-preserving).

## Presenting this to the user

Show the disassembly before/after `vzeroupper` placement and the measured drop in AVX↔SSE transition stalls.
