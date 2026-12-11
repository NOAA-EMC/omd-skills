# Library: CPU + GPU Portability Guardrails (Kokkos)

Every OMD Kokkos kernel must compile and achieve strong performance across **both** CPU host backends (`Serial`, `OpenMP`) and GPU device backends (`CUDA`, `HIP`, `SYCL`).

## Hard Prohibitions Inside Kokkos Kernels

| Forbidden Construct | Why It Breaks Portability | Portable Replacement |
| :--- | :--- | :--- |
| `Kokkos::Cuda`, `Kokkos::CudaSpace`, `Kokkos::HipSpace` hardcoded in algorithms | Fails to compile on CPU-only RDHPCS/WCOSS2 nodes or alternate GPU vendors | `Kokkos::DefaultExecutionSpace`, `Kokkos::DefaultExecutionSpace::memory_space` (`Kokkos::DefaultMemorySpace` in 5.3+) |
| Fixed team sizes like `TeamPolicy<>(N, 256)` | Crashes or massively oversubscribes `OpenMP`/`Serial` (where max team size may be 1 or core count) | `Kokkos::TeamPolicy<>(N, Kokkos::AUTO)` or query `policy.team_size_max(functor, Kokkos::ParallelForTag())` |
| `<immintrin.h>`, `_mm256_*`, `_mm512_*`, `vzeroupper` inside `KOKKOS_LAMBDA` | Breaks `nvcc`, `hipcc`, `icpx -fsycl`, and ARM/Power builds | `Kokkos::Experimental::simd<T>` (`<Kokkos_SIMD.hpp>`) or `ThreadVectorRange` |
| `std::isnan`, `std::isfinite`, `std::min`, `std::max` inside device lambdas | Host-only `std::` overloads fail or emit warnings in CUDA/HIP/SYCL device passes | `Kokkos::isnan`, `Kokkos::isfinite`, `Kokkos::min`, `Kokkos::max` (`<Kokkos_MathematicalFunctions.hpp>`) |
| `__syncthreads()`, `__shared__`, `threadIdx.x` | CUDA/HIP-only primitives | `team.team_barrier()`, `team.team_scratch(0)`, `team.team_rank()` |
| `std::mutex`, `pthread_*`, `std::atomic` inside device kernels | Undefined or unsupported in GPU device execution spaces | `Kokkos::atomic_add` / `Kokkos::parallel_reduce` (or eliminate atomics via `per-cpu-stats` pattern) |

## Host vs. Device Dispatch Pattern

If a hot routine genuinely requires a distinct CPU vs. GPU strategy (e.g., tile sizes or SIMD packing vs. SIMT coalescing), specialize cleanly via `if constexpr` on execution-space traits—never with `#ifdef __CUDA_ARCH__` scattered through physics math:

```cpp
#include <Kokkos_Core.hpp>
#include <type_traits>

template <class ExecSpace>
constexpr bool is_gpu_space_v =
#if defined(KOKKOS_ENABLE_CUDA)
    std::is_same_v<ExecSpace, Kokkos::Cuda> ||
#endif
#if defined(KOKKOS_ENABLE_HIP)
    std::is_same_v<ExecSpace, Kokkos::HIP> ||
#endif
#if defined(KOKKOS_ENABLE_SYCL)
    std::is_same_v<ExecSpace, Kokkos::SYCL> ||
#endif
    false;
```

## Kokkos 4.6+ / 5.x Modernization Notes

- Prefer `Kokkos::MemoryTraits<>` over the deprecated/removed `Kokkos::MemoryManaged` alias.
- Prefer `Kokkos::Experimental::simd<T>` and `simd_unchecked_load` / `simd_partial_load` (Kokkos 5.0+) over deprecated `native_simd` and `copy_from`/`copy_to`.
- `Kokkos::LaunchBounds<MaxThreads, MinBlocks>` is safe in portable code: it lowers to `__launch_bounds__` on CUDA/HIP and is ignored on CPU backends.
- Always test every optimization on **at least one Host backend (`Serial` or `OpenMP`) AND at least one Device backend (`CUDA`, `HIP`, or `SYCL`)** before declaring victory.
