# Pattern: Cold Path Annotation (`[[gnu::cold]]` / `[[unlikely]]`)

**Scope**: `[Both]` — Applies to Host C++ functions and host-side Kokkos launch/error paths.

## When to apply

- **CPU profiling signals (`perf stat` / `perf annotate`)**: Elevated `L1-icache-load-misses` or branch mispredictions inside hot loops that contain inline error formatting (`fprintf`, `std::ostringstream`, `throw`, `MPI_Abort`), NaN traps, or debug logging.
- **Source code signals**: Fatal/warning/diagnostic helper functions called from hot loops lack `[[gnu::cold]]` on their definitions, causing the compiler to inline cold error code into the middle of hot basic blocks.

## Why this is slow

When error-handling code is inlined into a hot loop, it bloats the loop's machine-code footprint, evicts hot instructions from the L1 instruction cache (L1i) and decoded µop cache, increases register pressure, and pollutes static branch prediction.

## The fix

Annotate error/logging/abort helper **definitions** with `[[gnu::cold]]` (and `[[gnu::noinline]]`), and mark rare branches inside hot loops with C++20 `[[unlikely]]`:

```cpp
// Apply to the DEFINITION, not just the declaration
#if defined(__GNUC__) || defined(__clang__)
#define OMD_COLD_NOINLINE [[gnu::cold, gnu::noinline]]
#else
#define OMD_COLD_NOINLINE
#endif

OMD_COLD_NOINLINE void report_nan_abort(const char* field, int idx, double val) {
  std::fprintf(stderr, "FATAL: non-finite value in %s[%d] = %g\n", field, idx, val);
  std::abort();
}

// Hot loop stays tight in L1i / uop cache
void check_and_scale(double* __restrict__ q, double scale, std::size_t n) {
  for (std::size_t i = 0; i < n; ++i) {
    if (!std::isfinite(q[i])) [[unlikely]] {
      report_nan_abort("q", static_cast<int>(i), q[i]);
    }
    q[i] *= scale;
  }
}
```

## Verification

- **Disassembly (`objdump -d`)**: Confirm `report_nan_abort` is not inlined and the hot loop falls through cleanly without jumping over error-formatting blocks.
- **Profiling (`perf stat`)**: Confirm lower `L1-icache-load-misses` and improved loop throughput.
- **Numerical**: Strictly **`0 ULP`** (B4B-preserving).

## Presenting this to the user

Show the hot-loop code-size reduction, L1i miss improvement, and confirmation that error checking semantics remain intact.
