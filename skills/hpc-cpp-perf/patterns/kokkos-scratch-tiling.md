# Pattern: Team Scratchpad Memory Tiling

**Scope**: `[Kokkos Portable]` — Applies to CUDA, HIP, SYCL, OpenMP, and Serial backends.

## When to apply

- **GPU profiling signals (`ncu`)**: Kernel is memory-bandwidth bound on the `SpeedOfLight_RooflineChart`, with low L1/L2 cache hit rates and excessive global load/store bytes compared to the minimum algorithmic working set.
- **Source code signals**:
  - A `TeamPolicy` kernel allocates large temporary global `View` arrays (e.g., `tmp_t(ncol, nlev)`, `tmp_q(ncol, nlev)`) solely to pass intermediate results between vertical stages inside the same kernel.
  - Neighboring stencil points or 1D vertical profiles are loaded multiple times from global memory by threads within the same team.

## Why this is slow

Global HBM traffic costs hundreds of cycles and consumes precious memory bandwidth (typically 1–3 TB/s vs. 15–30+ TB/s of on-chip shared memory/L1 bandwidth). Keeping per-team temporaries in global `View`s forces round-trips through L2/HBM and inflates memory footprint. On GPUs, Kokkos Level-0 scratchpad maps directly to on-chip shared memory (`__shared__`); on CPUs, it maps cleanly to thread-private L1/L2-resident cache memory.

## The fix

Allocate a Level-0 `ScratchView` inside the team policy, size it with `set_scratch_size(0, Kokkos::PerTeam(bytes))`, and synchronize team writes with `team.team_barrier()`:

```cpp
using ExecSpace    = Kokkos::DefaultExecutionSpace;
using ScratchSpace = ExecSpace::scratch_memory_space;
using Scratch1D    = Kokkos::View<double*, ScratchSpace,
                                  Kokkos::MemoryTraits<Kokkos::Unmanaged>>;
using Policy       = Kokkos::TeamPolicy<ExecSpace>;
using Member       = Policy::member_type;

const std::size_t scratch_bytes = Scratch1D::shmem_size(nlev);

Policy policy(ncol, Kokkos::AUTO);
policy.set_scratch_size(0, Kokkos::PerTeam(scratch_bytes));

Kokkos::parallel_for("microphys_scratch", policy, KOKKOS_LAMBDA(const Member& team) {
  const int c = team.league_rank();
  Scratch1D tmp(team.team_scratch(0), nlev);

  // Stage 1: Load once from global View into on-chip scratchpad
  Kokkos::parallel_for(Kokkos::TeamThreadRange(team, nlev), [&](const int k) {
    tmp(k) = compute_intermediate(t_in(c, k), q_in(c, k));
  });
  team.team_barrier();

  // Stage 2: Reuse tmp(k-1), tmp(k), tmp(k+1) from fast on-chip SRAM
  Kokkos::parallel_for(Kokkos::TeamThreadRange(team, 1, nlev - 1), [&](const int k) {
    q_out(c, k) = 0.25 * tmp(k - 1) + 0.5 * tmp(k) + 0.25 * tmp(k + 1);
  });
});
```

**Occupancy Sizing Guardrail**:
- Keep Level-0 (`team_scratch(0)`) allocations small—typically **<= 16–32 KB per team** on NVIDIA/AMD GPUs—so multiple teams stay resident per SM/CU.
- If per-team working memory exceeds Level-0 capacity (e.g., dozens of 128-level FP64 fields), use Level-1 scratch (`set_scratch_size(1, Kokkos::PerTeam(bytes))` + `team.team_scratch(1)`) or split the kernel (`patterns/kokkos-register-fusion.md`).

## Verification

- **Numerical**: Must match baseline within **`0 ULP`** (assuming identical arithmetic order; verify per `library/fp-repro-checks.md`).
- **GPU profile (`ncu`)**: Confirm global memory bytes transferred (`dram__bytes.sum`) drops substantially while `LaunchStats` occupancy is not crushed by shared-memory limits (`Block Limit Shared Mem`).
- **Portability**: Run on both CPU (`OpenMP`/`Serial`) and GPU (`CUDA`/`HIP`/`SYCL`).

## Presenting this to the user

Report:
1. Per-team scratch byte calculation (`shmem_size`) and Level-0 vs. Level-1 choice.
2. Reduction in global DRAM bytes (`ncu`) and wall-clock speedup on GPU and CPU.
3. Confirmation of shared-memory occupancy headroom and `0 ULP` verification.
