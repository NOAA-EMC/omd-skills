# Library: Runtime x86 CPU Dispatch (Host-Only C/C++)

> **Scope Warning**: Use this module **only for host-only x86 C/C++** code (never inside Kokkos device kernels; see `library/portability-guardrails.md`).

Compiling an entire binary with `-march=native` breaks portability across heterogeneous HPC clusters (e.g., compiling on an AVX2 login node and running on AVX-512 compute nodes, or vice versa). Use **runtime CPU dispatch** so one binary selects the widest supported ISA automatically.

## Mechanism A: `target_clones` (Lowest Effort, Auto-Vectorized Loops)

Best when the compiler auto-vectorizes a clean C/C++ loop (paired with `__restrict__`) and you want SSE/AVX2/AVX-512 clones without hand-writing intrinsics:

```cpp
#if defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
__attribute__((target_clones("default", "avx2", "avx512f")))
#endif
void scale_add_host(double* __restrict__ y, const double* __restrict__ x,
                    double a, std::size_t n) {
  for (std::size_t i = 0; i < n; ++i) {
    y[i] += a * x[i];
  }
}
```

- Requires GCC 6+ or Clang 14+ on x86_64 ELF/Linux (uses GNU IFUNC).
- Never combine `target_clones` with `-ffast-math`; keep strict IEEE 754 flags consistent across clones.

## Mechanism B: `__builtin_cpu_supports` + `[[gnu::target(...)]]` (Hand-Written Intrinsics)

Best when you have explicit scalar, AVX2, and AVX-512 implementations (e.g., `simd-upconversion.md` or `parallel-accumulator.md`):

```cpp
#include <cstddef>

using KernelFn = double (*)(const double*, const double*, std::size_t);

static double dot_scalar(const double* __restrict__ a,
                         const double* __restrict__ b, std::size_t n);

#if defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
[[gnu::target("avx2,fma")]]
static double dot_avx2(const double* __restrict__ a,
                       const double* __restrict__ b, std::size_t n);

[[gnu::target("avx512f")]]
static double dot_avx512(const double* __restrict__ a,
                         const double* __restrict__ b, std::size_t n);
#endif

static KernelFn resolve_dot_kernel() {
#if defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
  __builtin_cpu_init();
  if (__builtin_cpu_supports("avx512f")) return &dot_avx512;
  if (__builtin_cpu_supports("avx2") && __builtin_cpu_supports("fma")) return &dot_avx2;
#endif
  return &dot_scalar;
}

double dot_dispatch(const double* a, const double* b, std::size_t n) {
  static const KernelFn fn = resolve_dot_kernel();
  return fn(a, b, n);
}
```

## Dispatch Safety Checklist

1. **Match every target feature**: If a function uses FMA (`_mm256_fmadd_pd`), check **both** `avx2` and `fma` in `__builtin_cpu_supports` and `[[gnu::target("avx2,fma")]]`.
2. **Never leak vector types across target boundaries**: Keep `__m256d`/`__m512d` strictly inside the targeted translation unit or `[[gnu::target]]` function.
3. **Call `_mm256_zeroupper()`** before returning from hand-written AVX/AVX2/AVX-512 assembly or mixed-ISA boundaries (see `patterns/missing-vzeroupper.md`).
4. **Always provide a portable scalar fallback** so non-x86 architectures (ARM Grace/Neoverse, macOS dev laptops) build cleanly.
