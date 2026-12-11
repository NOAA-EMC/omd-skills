# Pattern: Test-and-Test-and-Set (TTAS) Spinlock

**Scope**: `[Host C++ Only]` — Never use host spinlocks inside Kokkos device kernels (`library/portability-guardrails.md`).

## When to apply

- **CPU profiling signals (`perf report` / `perf annotate`)**: High CPU time spent in `lock cmpxchg` / `xchg` inside a custom user-space spinlock.
- **Source code signals**: A spin loop directly executes `flag.exchange(true, ...)` or `compare_exchange_weak(...)` on every spin iteration without first polling with a read-only load.

## Why this is slow

A plain Test-and-Set (TAS) loop issues an atomic write on every spin iteration even while the lock is held. Each atomic write broadcasts a Read-For-Ownership (RFO) invalidation across the CPU interconnect, stealing the cache line from the lock holder and slowing down the very thread trying to release the lock.

## The fix

Spin on a relaxed **read** (keeping the cache line in Shared state across waiting cores) with an x86 pause hint (`_mm_pause()`), and issue the atomic write only when the lock appears free:

```cpp
#include <atomic>
#if defined(__x86_64__) || defined(_M_X64)
#include <immintrin.h>
#define OMD_CPU_PAUSE() _mm_pause()
#elif defined(__aarch64__)
#define OMD_CPU_PAUSE() __asm__ volatile("yield" ::: "memory")
#else
#define OMD_CPU_PAUSE() ((void)0)
#endif

struct alignas(64) TTASLock {
  std::atomic<bool> locked{false};

  void lock() noexcept {
    for (;;) {
      if (!locked.exchange(true, std::memory_order_acquire)) return;
      while (locked.load(std::memory_order_relaxed)) {
        OMD_CPU_PAUSE();
      }
    }
  }

  void unlock() noexcept {
    locked.store(false, std::memory_order_release);
  }
};
```

*(Note: For critical sections longer than a few hundred nanoseconds, prefer `std::mutex` or `std::shared_mutex` over spinning to avoid wasting cores under oversubscription.)*

## Verification

- **Profiling (`perf c2c` / `perf annotate`)**: Confirm HITM / RFO bus traffic on the lock cache line drops sharply under contention and throughput scales cleanly.
- **Correctness**: Run ThreadSanitizer (`-fsanitize=thread`) on host unit tests to confirm proper acquire/release memory ordering and zero data races.

## Presenting this to the user

Show:
1. The TAS -> TTAS change (`relaxed` read loop + pause hint + `alignas(64)`).
2. Before/after contention benchmark and `perf` atomic/HITM reduction.
