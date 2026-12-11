# Pattern: Mutex to Read-Write Lock (`std::shared_mutex`)

**Scope**: `[Host C++ Only]` — Never use host mutexes inside Kokkos device kernels (`library/portability-guardrails.md`).

## When to apply

- **CPU profiling signals (`perf report`)**: High time in `pthread_mutex_lock`, `__lll_lock_wait`, or kernel `futex` on a lock protecting shared host state (e.g., observation metadata lookup tables, I/O cache indexes, configuration registries).
- **Source code signals**: A `std::mutex` guards a data structure where **>= 90% of accesses are read-only** and writes are infrequent.

## Why this is slow

`std::mutex` grants exclusive access even to read-only callers, forcing all concurrent worker threads into a single-file queue and triggering kernel futex sleeps under load.

## The fix

Replace `std::mutex` with `std::shared_mutex` (C++17), using `std::shared_lock` for readers and `std::unique_lock` for writers:

```cpp
#include <mutex>
#include <shared_mutex>
#include <unordered_map>

class MetadataCache {
  mutable std::shared_mutex rw_mtx_;
  std::unordered_map<int, double> table_;

public:
  bool lookup(int key, double& out) const {
    std::shared_lock<std::shared_mutex> lock(rw_mtx_); // Concurrent readers allowed
    auto it = table_.find(key);
    if (it == table_.end()) return false;
    out = it->second;
    return true;
  }

  void insert(int key, double val) {
    std::unique_lock<std::shared_mutex> lock(rw_mtx_); // Exclusive writer
    table_[key] = val;
  }
};
```

*(Caution: If reads are tiny (<50 ns) and threads are numerous, even `std::shared_mutex`'s internal reader counter can become a cache-line bottleneck—in that case consider immutable copy-on-write snapshots or thread-local caches.)*

## Verification

- **Profiling (`perf report`)**: Confirm `futex` / mutex contention drops and read-heavy multi-thread throughput scales with core count.
- **Correctness**: Run host concurrency tests under `-fsanitize=thread`.

## Presenting this to the user

State:
1. Observed read-to-write ratio justifying `std::shared_mutex`.
2. Before/after `futex`/`pthread_mutex_lock` profile share and throughput gain.
