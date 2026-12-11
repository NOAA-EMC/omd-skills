# Pattern: Hierarchical Team Parallelism (`TeamPolicy`)

**Scope**: `[Kokkos Portable]` — Applies to CUDA, HIP, SYCL, OpenMP, and Serial backends.

## When to apply

- **GPU profiling signals (`nsys` / `ncu`)**: Many tiny kernel launches in `nsys` (`cuda_gpu_kern_sum` shows <10 µs average kernel duration), low SM/compute occupancy, or poor warp utilization on physics columns / block-structured grids.
- **Source code signals**:
  - A host `for` loop launches a separate `Kokkos::parallel_for` per vertical level or horizontal tile.
  - A flat 1D `RangePolicy` over horizontal columns `(ncol)` executes a long sequential loop over vertical levels `(nlev)` or tracers `(ntrac)` inside each thread, leaving GPU hardware threads underutilized or starving L1 cache.
  - A `TeamPolicy` hardcodes GPU-only team sizes (`TeamPolicy<>(ncol, 128)` or `256`), breaking CPU `OpenMP`/`Serial` portability.

## Why this is slow

Flat `RangePolicy` exposes only one level of parallelism. If `ncol` is modest (e.g., 512–4096 columns in a regional UFS subdomain or SCM test), a flat kernel underfills a modern GPU (which needs tens of thousands of active threads to hide memory latency). Conversely, launching one kernel per vertical level pays ~5–15 µs of launch latency per level and loses register/cache reuse across levels.

Kokkos's three-level hierarchy—**League (`TeamPolicy`) → Team (`TeamThreadRange`) → Vector (`ThreadVectorRange`)**—maps naturally onto GPU blocks/warps/lanes *and* CPU NUMA/cores/SIMD lanes while unlocking team scratchpad memory (`patterns/kokkos-scratch-tiling.md`).

## The fix

Refactor nested work to `Kokkos::TeamPolicy<>` with portable `Kokkos::AUTO` sizing (never hardcoded `128`/`256`):

```cpp
// BEFORE: Flat RangePolicy over columns with serial inner loop over levels/tracers
Kokkos::parallel_for("column_physics_flat", Kokkos::RangePolicy<>(0, ncol),
  KOKKOS_LAMBDA(const int c) {
    for (int k = 0; k < nlev; ++k) {
      q_out(c, k) = q_in(c, k) * scale(c, k) + tend(c, k);
    }
  });

// AFTER: Portable hierarchical TeamPolicy (team = column block or column, threads = levels)
using Policy = Kokkos::TeamPolicy<>;
using Member = Policy::member_type;

Kokkos::parallel_for("column_physics_team", Policy(ncol, Kokkos::AUTO),
  KOKKOS_LAMBDA(const Member& team) {
    const int c = team.league_rank();
    Kokkos::parallel_for(Kokkos::TeamThreadRange(team, nlev), [&](const int k) {
      q_out(c, k) = q_in(c, k) * scale(c, k) + tend(c, k);
    });
    // Optional barrier if next vertical stage reads q_out(c, :)
    team.team_barrier();
  });
```

**Three-level pattern (columns × levels × tracers / vector lanes)**:
- Outer league: `TeamPolicy<>(n_blocks, Kokkos::AUTO, Kokkos::AUTO)` (third argument is vector length).
- Middle level: `Kokkos::TeamThreadRange(team, nlev)`.
- Innermost unit-stride level: `Kokkos::ThreadVectorRange(team, n_vec)` (or `Kokkos::TeamVectorRange(team, n_total)` when no team-level distinction is needed).
- **Kokkos 5.3+ note**: `Kokkos::RangePolicy` can also accept a team handle in place of `ThreadVectorRange` for `parallel_for`.
- **Single-thread work inside a team**: Guard scalar/header updates with `Kokkos::single(Kokkos::PerTeam(team), [&]() { ... });` instead of `if (team.team_rank() == 0)`.

## Verification

- **Portability**: Compile and run on **both** `OpenMP`/`Serial` AND `CUDA`/`HIP`/`SYCL` to confirm `Kokkos::AUTO` executes cleanly on CPU without oversubscription or runtime exceptions.
- **Numerical**: Pointwise team `parallel_for` must match strict IEEE 754 baseline within `0 ULP`. If team-level `parallel_reduce` is introduced, verify against `library/fp-repro-checks.md` (`<= 4096 ULP`).
- **Profiling**: Re-run `nsys` (`cuda_gpu_kern_sum:base`) and `ncu --section LaunchStats` to confirm higher achieved occupancy and fewer/faster kernel launches, and confirm CPU Host `OpenMP` stays `>= 0.80x` parity.

## Presenting this to the user

Highlight:
1. Mapping of domain dimensions to League / Team / Vector levels.
2. Removal of hardcoded team sizes in favor of `Kokkos::AUTO`.
3. Before/after `nsys` kernel count/time, `ncu` achieved occupancy, and CPU `OpenMP` parity + IEEE 754 ULP verification.
