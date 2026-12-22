# Pattern Triggers: From CPU Profiling Output

Use this file when you have **Linux `perf`** (`perf report`, `perf annotate`, `perf stat`, `perf c2c`), **Intel VTune**, or **`nsys --sample=cpu`** output for either **host-only x86 C/C++** or **Kokkos CPU backends (`OpenMP` / `Serial`)**.

> **Portability Check**: Before applying any x86-specific pattern below (`simd-upconversion` AVX intrinsics, `missing-vzeroupper`, `ttas`, `mutex-to-rwlock`), verify whether the hot function is **Host-Only C++** or **Kokkos Portable** (see `library/portability-guardrails.md`).

## Quick-Match Table

| CPU Profiler Signal (`perf` / `perf c2c` / VTune / `nsys`) | Scope | Pattern | File |
| :--- | :--- | :--- | :--- |
| Scalar FP instructions (`addsd`/`mulsd`/`vfmadd*sd`) or narrow SSE/AVX2 in a hot compute loop; low IPC with low cache misses | Both | SIMD Upconversion / `Kokkos::SIMD` | `patterns/simd-upconversion.md` |
| Loop-carried dependency on a single accumulator (`vaddsd`/`vfmadd*sd` writing same `xmm`/`ymm` reg every iteration); low IPC (<1.0) | Both | Parallel Accumulator | `patterns/parallel-accumulator.md` |
| Compiler emits two loop versions (runtime alias overlap check) or stays scalar despite unit stride | Both | Missing `restrict` / `Kokkos::Restrict` | `patterns/missing-restrict.md` |
| `perf c2c` shows high Remote/Local HITM on adjacent struct fields written by different OpenMP/pthreads | Both | False Sharing | `patterns/false-sharing.md` |
| High contention / `lock xadd` / `atomic_fetch_add` on a global counter or diagnostic accumulator across threads | Both | Per-CPU / Per-Thread Stats | `patterns/per-cpu-stats.md` |
| High LLC misses or poor OpenMP scaling on Kokkos `View` loops (`LayoutRight` vs `LayoutLeft` stride mismatch) | Kokkos | View Layout & Coalescing | `patterns/kokkos-view-layout.md` |
| High `perf` samples on `cmpxchg`/`lock` inside a custom spinlock loop | Host C++ | TTAS Spinlock | `patterns/ttas.md` |
| Heavy `pthread_mutex_lock` / `futex` contention on a read-mostly lookup table or metadata registry | Host C++ | Mutex to RWLock | `patterns/mutex-to-rwlock.md` |
| High `OTHER_ASSISTS.ANY` or AVX↔SSE transition stalls at function call/return boundaries in mixed AVX/SSE builds | Host C++ | Missing `vzeroupper` | `patterns/missing-vzeroupper.md` |
| Hot function shows bloated I-cache footprint / `L1-icache-load-misses` with inline error/logging branches mixed into hot blocks | Both | Cold Path Annotation | `patterns/cold-path-annotation.md` |
| Dominant DSO in `perf report` is an external `.so` (`libmkl`, `libopenblas`, `libfftw3`, `libhdf5`, `libz`, `libcrypto`) | Both | Library Version Upgrade (`spack-stack`) | `patterns/library-version-upgrade.md` |

---

## Pattern Confirmations

### SIMD Upconversion / `Kokkos::SIMD` (`patterns/simd-upconversion.md`)
`perf annotate` shows scalar instructions (`addsd`/`mulsd`) or 128-bit SSE (`addpd`/`mulpd`) on hardware that supports AVX2 or AVX-512 (`/proc/cpuinfo` lists `avx2` or `avx512f`), and `perf stat` shows compute-bound execution with low cache misses. For host-only C++, upconvert to AVX2/AVX-512 with runtime dispatch (`library/cpu-dispatch.md`); for portable Kokkos kernels, route to `Kokkos::Experimental::simd` or `ThreadVectorRange` so GPU backends remain intact.

### Parallel Accumulator (`patterns/parallel-accumulator.md`)
`perf annotate` shows a single register (`xmm0`/`ymm0`) repeatedly read and written across consecutive loop iterations with a latency-bound dependency chain (IPC well below 1.5 despite L1 hits). Unrolling into 4–8 independent accumulators hides the 3–5 cycle FP add/FMA latency on modern x86 cores; confirm floating-point rounding tolerances via `library/fp-repro-checks.md`.

### Missing `restrict` / `Kokkos::Restrict` (`patterns/missing-restrict.md`)
`perf annotate` reveals a runtime pointer-overlap branch guarding a vectorized loop, or a completely scalar loop with redundant memory reloads after every store. Declaring non-aliasing pointer arguments with `__restrict__` (or `Kokkos::MemoryTraits<Kokkos::Restrict>` on `Kokkos::View`) eliminates alias checks and unlocks compiler auto-vectorization.

### False Sharing (`patterns/false-sharing.md`)
`perf c2c report` flags high Local or Remote HITM (Hit Modified) events on different offsets within the same 64-byte cache line accessed by multiple OpenMP or C++ threads. Separating per-thread slots with `alignas(64)` (or `std::hardware_destructive_interference_size`) eliminates cache-line ping-pong and restores thread scaling.

### Per-CPU / Per-Thread Stats (`patterns/per-cpu-stats.md`)
`perf annotate` concentrates samples on `lock xadd`, `lock cmpxchg`, or `Kokkos::atomic_add` updating a shared counter, histogram, or diagnostic metric from every thread. Accumulating into thread-local or team-local storage and reducing once at loop/step end removes cache-line ownership bouncing.

### View Layout & Coalescing (`patterns/kokkos-view-layout.md`)
On `Kokkos::OpenMP` or `Serial` builds, `perf stat` reports high L1D/LLC load misses because a multi-dimensional `Kokkos::View` is traversed along a non-unit-stride dimension (e.g., `LayoutLeft` traversed with the rightmost index in the inner loop). Matching loop iteration order to `LayoutLeft`/`LayoutRight` restores spatial locality and CPU auto-vectorization.

### TTAS Spinlock (`patterns/ttas.md`)
`perf report` shows heavy time inside a custom spinlock executing atomic `cmpxchg`/`xchg` on every spin iteration, flooding the interconnect with RFO (Read-For-Ownership) cache invalidations. Reading the lock state with a relaxed atomic load before attempting the atomic acquire keeps waiting cores in shared cache state.

### Mutex to RWLock (`patterns/mutex-to-rwlock.md`)
`perf` shows high contention in `pthread_mutex_lock`/`__lll_lock_wait` or kernel `futex` calls on a lock protecting data that is read frequently by many threads and updated rarely (e.g., observation metadata tables, lookup caches). Replacing `std::mutex` with `std::shared_mutex` lets concurrent readers proceed in parallel.

### Missing `vzeroupper` (`patterns/missing-vzeroupper.md`)
`perf stat` on x86 shows elevated AVX↔SSE transition penalties when hand-written AVX2/AVX-512 inline assembly or intrinsics call into or return to legacy SSE-compiled libraries. Inserting `_mm256_zeroupper()` (or `vzeroupper` in inline asm) clears upper YMM/ZMM state cleanly.

### Cold Path Annotation (`patterns/cold-path-annotation.md`)
`perf stat` shows elevated `L1-icache-load-misses` or taken-branch mispredictions inside hot functions cluttered with inline logging, NaN diagnostics, or exception/abort handlers. Marking error/diagnostic helpers `[[gnu::cold]]` lets GCC/Clang/icpx push cold blocks out of the hot instruction footprint.

### Library Version Upgrade (`patterns/library-version-upgrade.md`)
`perf report` shows a large fraction of cycles inside a shared library DSO (`.so`) rather than application code. Check `references/library-versions.md` to confirm whether an outdated `spack-stack` math, compression, or I/O library is missing AVX2/AVX-512 or multi-threaded fast paths.
