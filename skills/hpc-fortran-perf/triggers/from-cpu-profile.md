# Pattern Triggers: From CPU Profiling Output

Use this file when you have **Linux `perf`** (`perf report`, `perf annotate`, `perf stat`, `perf c2c`), **Intel VTune**, compiler vectorization reports (`-fopt-info-vec-all`, `-Qopt-report`), or **`nsys --sample=cpu`** output for **host Fortran** (serial or OpenMP threads). For GPU-offloaded kernels use `triggers/from-gpu-profile.md` instead.

> **Portability Check**: Before applying any directive pattern below, verify whether the hot subroutine is **host-only Fortran**, an **OpenACC/OpenMP-target kernel** (same source, directives active), or **hybrid** - fixes for loop order and vectorization must keep the host build correct (see `library/portability-guardrails.md`).

## Quick-Match Table

| CPU Profiler Signal (`perf` / `perf c2c` / VTune / vectorization report) | Scope | Pattern | File |
| :--- | :--- | :--- | :--- |
| Hot loop traverses the *last* index innermost on an `a(i,j,k)` array, or compiler reports strided/gather accesses and high LLC misses | Both | Loop Order & Column-Major Layout | `patterns/loop-order-column-major.md` |
| Chained whole-array expressions (`out = a + s*b + tend(:,:,:)`), `WHERE` blocks, or implied temporaries dominate a physics kernel | Host Fortran | Array Temporaries | `patterns/array-temporaries.md` |
| Vectorization report shows "versioned for aliasing", runtime overlap checks, or copy-in/copy-out temporaries around calls with section arguments (`a(:,j)`, `a(i1:i2:2,:)`) | Both | Missing `INTENT`/`CONTIGUOUS` | `patterns/missing-intent-contiguous.md` |
| Scalar FP instructions or narrow SSE in a hot compute loop; report says "not vectorized" for a unit-stride loop with calls/branches inside | Host Fortran | SIMD Vectorization Blockers | `patterns/simd-vectorization-blockers.md` |
| Loop-carried dependency on one accumulator (`sum = sum + a(i)*b(i)`); low IPC with low cache misses | Both | Parallel Accumulator | `patterns/parallel-accumulator.md` |
| Hot samples inside `SUM`/`DOT_PRODUCT`/`MAXVAL`/`MATMUL` intrinsic expansions slower than an explicit loop would be | Host Fortran | Slow Intrinsics | `patterns/slow-intrinsics.md` |
| `perf c2c` shows high Remote/Local HITM on adjacent per-thread array elements written by different OpenMP threads | Both | False Sharing | `patterns/false-sharing.md` |
| High contention on `!$omp atomic` updates or an `!$omp critical` section guarding counters/diagnostics inside a parallel loop | Both | Per-Thread Stats | `patterns/per-thread-stats.md` |
| Elevated `L1-icache-load-misses` with inline `WRITE`/`STOP`/NaN-diagnostic code inside hot loops | Host Fortran | Cold Path Diagnostics | `patterns/cold-path-diagnostics.md` |
| `perf` shows time in allocation (`malloc`/`calloc`) or page faults inside timestep loops; large automatic arrays re-zeroed per call | Host Fortran | Allocate-in-Loop | `patterns/allocate-in-inner-loop.md` |
| Hot loop strides through derived-type components (`grid(i)%temp` over an array of types) or dispatches type-bound procedures per element | Host Fortran | AoS vs SoA | `patterns/aos-vs-soa.md` |
| Hot subroutine is a thin wrapper whose body is a call to a non-inlined helper; vectorization report cites "unknown side effects" of the callee | Host Fortran | Non-Inlined Calls | `patterns/non-inlined-calls.md` |
| Large 2D/3D stencil or physics loop with high LLC misses that fits in L2 when tiled over the first two indices | Host Fortran | Cache Blocking | `patterns/cache-blocking.md` |
| Report/`perf annotate` shows frequent int-to-real conversions, mixed `real`/`real*8` arithmetic, or integer division inside hot loops | Host Fortran | Kind Promotion | `patterns/kind-promotion.md` |
| Dominant DSO in `perf report` is an external `.so` (`libmkl`, `libopenblas`, `libfftw3`, `libhdf5`, `libnetcdff`, `libz`) | Both | Library Version Upgrade (`spack-stack`) | `patterns/library-version-upgrade.md` |

---

## Pattern Confirmations

### Loop Order & Column-Major Layout (`patterns/loop-order-column-major.md`)
`perf stat` reports high LLC misses and the vectorization report shows strided accesses because the innermost loop varies `j` or `k` while the array is declared `a(i,j,k)` (Fortran: `i` is unit-stride). Swapping loop order - or, when the physics layout demands it, transposing the declaration - restores contiguous loads, hardware prefetch, and SIMD vectorization without touching the math.

### Array Temporaries (`patterns/array-temporaries.md`)
Either the profile concentrates in memory traffic of a kernel written as chained whole-array assignments, or source shows expressions like `qout = qin + dt*(flux_in - flux_out)` spanning whole 3D arrays. Each subexpression can materialize a full-size temporary and each assignment is a separate pass over memory; fusing into one explicit loop (or one reused scratch buffer under a `BLOCK`) removes the extra passes.

### Missing `INTENT`/`CONTIGUOUS` (`patterns/missing-intent-contiguous.md`)
The compiler emits a runtime alias/overlap guard or the profile shows bulk copies at subroutine entry/exit. Passing non-contiguous sections to assumed-shape dummies forces copy-in/copy-out temporaries; declaring dummies `contiguous` with explicit `INTENT` and passing whole arrays (or unit-stride slices) lets the compiler drop the checks and the copies.

### SIMD Vectorization Blockers (`patterns/simd-vectorization-blockers.md`)
`perf annotate` shows scalar instructions (`addsd`/`mulsd`) or 128-bit SSE on hardware supporting AVX2/AVX-512, and the vectorization report names the blocker: a function call, a branch/`WHERE` mask, modulo/division, or a non-vector math intrinsic (`exp`, `sin`, `log`) in the loop body. Removing or outlining the blocker, splitting mask computation out of the loop, or adding `!$omp simd` with a vectorizable `PURE` helper unlocks wide vectors.

### Parallel Accumulator (`patterns/parallel-accumulator.md`)
`perf annotate` shows a single register repeatedly read and written across iterations with a latency-bound dependency chain (IPC well below 1.5 despite L1 hits), e.g. `total = total + a(i)*b(i)`. Using 4 independent partial sums - or `!$omp parallel do reduction(+:total)` - hides FP-add latency; confirm rounding via `library/fp-repro-checks.md`, because reassociation is the point.

### Slow Intrinsics (`patterns/slow-intrinsics.md`)
Samples pile up inside the compiler's expansion of `SUM`, `DOT_PRODUCT`, `MAXVAL`, `COUNT`, or `MATMUL` over strided sections, or a library call is made per column where a batched BLAS-3 call would do. An explicit unit-stride loop, a slice-free reduction over the first index, or a single blocked `MATMUL`/`DGEMM` often beats the intrinsic as written.

### False Sharing (`patterns/false-sharing.md`)
`perf c2c report` flags high Local or Remote HITM on different offsets within the same 64-byte cache line (e.g., adjacent elements of a per-thread counter array indexed by `omp_get_thread_num()`). Padding per-thread slots to a full cache line - or shrinking the shared array to once-per-thread stack locals - removes the ping-pong.

### Per-Thread Stats (`patterns/per-thread-stats.md`)
`perf annotate` concentrates samples on atomic updates or an `!$omp critical` block incrementing rejection/convergence counters from every thread. Accumulating into a private scalar inside the parallel region and combining once at region end (or a `reduction` clause) removes serialization; integer counts must still match exactly.

### Cold Path Diagnostics (`patterns/cold-path-diagnostics.md`)
Hot subroutines carry inline `WRITE(unit,*)`/error-`STOP`/`ieee_is_finite` diagnostics that bloat the loop body's instruction footprint. Moving diagnostics into a separate cold subroutine (called only on the error path) keeps the hot loop compact in L1i and costs nothing numerically (`0 ULP`).

### Allocate-in-Loop (`patterns/allocate-in-inner-loop.md`)
`perf` attributes significant time to `malloc`/`calloc` or first-touch page faults inside timestep/subroutine loops, or source shows `allocate(tmp(...))` (or large automatic arrays) created and destroyed per call. Hoisting allocation to initialization - or keeping reused scratch in a module-level allocatable / `BLOCK` with `SAVE` semantics made explicit - removes per-step allocator traffic.

### AoS vs SoA (`patterns/aos-vs-soa.md`)
The hot loop walks an array of derived types touching one component (`cell(i)%temp`), striding by `sizeof(type)` each step, or calls a type-bound procedure per element. Splitting hot components into parallel component arrays (structure-of-arrays) for the kernel - or keeping a packed hot-array mirror - restores unit stride and vectorization.

### Non-Inlined Calls (`patterns/non-inlined-calls.md`)
The vectorization report refuses to vectorize because the loop body calls an external (non-`PURE`, separately compiled) procedure whose side effects are unknown, or the profiler shows the hot symbol is a call wrapper with the real work inlined nowhere. Making the helper `PURE` (and `MODULE` procedure where legal) plus enabling IPO/LTO (`-ipo`/`-flto`) lets the compiler see through the call.

### Cache Blocking (`patterns/cache-blocking.md`)
`perf stat` shows high LLC misses in a 2D/3D stencil loop whose full slice cannot stay in L2. Tiling the first two (fastest) indices into blocks sized to L2 - with a reused local scratch array - cuts DRAM traffic; verify with `perf stat` LLC counters, not hope.

### Kind Promotion (`patterns/kind-promotion.md`)
`perf annotate` or the vectorization report shows conversions dominating an otherwise clean loop: `real*8` variable times a default-`real` literal, `dble(i)` per element, or `i/n` integer division. Using `iso_fortran_env` kinds consistently (`1.0_real64`, real loop bounds) removes per-element conversion instructions (`0 ULP` when values are unchanged).

### Library Version Upgrade (`patterns/library-version-upgrade.md`)
`perf report` shows a large fraction of cycles inside a shared library DSO (`.so`) rather than application Fortran. Check `references/library-versions.md` to confirm whether an outdated `spack-stack` math, compression, or I/O library is missing AVX2/AVX-512 or multi-threaded fast paths.
