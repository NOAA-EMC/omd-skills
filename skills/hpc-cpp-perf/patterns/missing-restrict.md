# Pattern: Missing `restrict` / `Kokkos::MemoryTraits<Kokkos::Restrict>`

**Scope**: `[Both]` — Unified pattern for Host C/C++ pointers AND Portable Kokkos `View`s.

## When to apply

- **CPU profiling signals (`perf annotate`)**: Compiler emits two versions of the hot loop (one vectorized, one scalar behind a runtime pointer-overlap check), or abandons vectorization completely despite unit-stride array access.
- **GPU profiling signals (`ncu`)**: SASS/PTX repeatedly reloads read-only `View` values from global/L1 memory inside an inner loop after writes to an output `View`.
- **Source code signals**:
  - C/C++ functions take separate input and output raw pointers (`double* out, const double* in`) without `__restrict__`.
  - Kokkos kernels read from `View<double*>` and write to another `View<double*>` without `const` value types or `Kokkos::MemoryTraits<Kokkos::Restrict>`.

## Why this is slow

In C and C++, two pointers (or two `Kokkos::View`s) of compatible types are legally allowed to alias the same memory. Whenever the loop writes through `out[i]`, the compiler must assume `in[i]` could have been modified—forcing it to reload `in[i]` from memory on every iteration, insert runtime alias checks, or drop SIMD vectorization entirely.

## The fix

### Path A: Portable Kokkos `View`s

Mark read-only views with `const` data types and add `Kokkos::MemoryTraits<Kokkos::Restrict>` when callers guarantee non-overlapping buffers:

```cpp
// BEFORE: Compiler must assume out and in may alias
void axpy_kokkos(Kokkos::View<double*> out, Kokkos::View<double*> in, double a) {
  Kokkos::parallel_for("axpy", out.extent(0), KOKKOS_LAMBDA(const int i) {
    out(i) += a * in(i);
  });
}

// AFTER: Const input + Restrict trait enables register caching & vectorization
using RestrictOut = Kokkos::View<double*, Kokkos::MemoryTraits<Kokkos::Restrict>>;
using RestrictIn  = Kokkos::View<const double*, Kokkos::MemoryTraits<Kokkos::Restrict>>;

void axpy_kokkos(RestrictOut out, RestrictIn in, double a) {
  Kokkos::parallel_for("axpy", out.extent(0), KOKKOS_LAMBDA(const int i) {
    out(i) += a * in(i);
  });
}
```

*(Note: Kokkos automatically converts an unmanaged/default `View<double*>` into `View<const double*, MemoryTraits<Restrict>>` at the function boundary—zero copy overhead. Only apply `Restrict` when `out` and `in` truly never alias!)*

### Path B: Host-Only C / C++ Functions

```cpp
// BEFORE
void update_host(double* out, const double* a, const double* b, std::size_t n);

// AFTER: Use restrict (C99+) or __restrict__ (GCC/Clang/icpx/NVCC C++)
void update_host(double* __restrict__ out,
                 const double* __restrict__ a,
                 const double* __restrict__ b,
                 std::size_t n) {
  for (std::size_t i = 0; i < n; ++i) {
    out[i] = a[i] + b[i];
  }
}
```

## Verification

- **Compiler optimization report**: Compile with `-fopt-info-vec-optimized` (GCC) or `-Rpass=loop-vectorize` (Clang/icpx) to confirm the loop vectorizes cleanly without runtime alias checks.
- **Correctness (B4B-preserving)**: Assert **`0 ULP`** match under strict IEEE 754 flags (`library/fp-repro-checks.md`) AND verify at all call sites that input/output pointers or views are never passed the same buffer (aliasing a `restrict` pointer is Undefined Behavior!).
- **Profiling**: Re-run `perf stat`/`perf annotate` (CPU) or `ncu` (GPU) to confirm vector instructions and reduced loads.

## Presenting this to the user

State:
1. Which parameters/views received `__restrict__` or `Kokkos::MemoryTraits<Kokkos::Restrict>`.
2. Confirmation that callers never pass overlapping/aliased buffers.
3. Compiler vectorization report change, measured speedup, and `0 ULP` verification.
