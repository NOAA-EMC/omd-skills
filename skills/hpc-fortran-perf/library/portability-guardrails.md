# Library: Host + GPU Portability Guardrails (Fortran Directives)

Every OMD Fortran kernel must compile and achieve strong performance as **host code** and, when offloaded, on **GPU** via OpenACC (`!$acc`) or OpenMP target (`!$omp target`). There is no Kokkos in Fortran: portability means *one source, directives ignored by a host-only compiler, correct results everywhere*.

## Hard Prohibitions in Directive-Based Kernels

| Forbidden Construct | Why It Breaks Portability | Portable Replacement |
| :--- | :--- | :--- |
| Assuming a directive-only construct exists on host builds (e.g., device-only intrinsics, `cudafor` kernel launches in code that must also run CPU-only) | Host-only RDHPCS/WCOSS2 CPU nodes and CI runners fail to build | Keep kernel bodies compilable as plain Fortran; guard device-only code with the project's preprocessor switch (e.g., `#ifdef _OPENACC` / `_OPENMP`) |
| Hardcoding gang/team sizes or vector lengths tuned for one GPU (`num_gangs(256)`, `thread_limit(32)`) | Oversubscribes other GPUs and can exceed limits on smaller devices; meaningless on host | Omit size clauses and let the runtime choose, or cap with `num_gangs(...)` only from profiling evidence (`patterns/gpu-kernel-launch-overhead.md`) |
| Passing non-contiguous assumed-shape sections (`a(:, j)`, `a(i1:i2:2, :)`) to device kernels expecting contiguous storage | Implicit copy-in/copy-out temporaries per kernel launch; silent strided copies on device | Declare `contiguous` dummies, pass whole arrays or unit-stride sections, pack explicitly (`patterns/missing-intent-contiguous.md`) |
| `present(...)` on pointers/allocatables whose association the compiler cannot prove, without a host fallback path | Compile errors or runtime "not present" aborts on some compilers | Use `present()` checks or structure code with one outer data region and plain loops inside (`patterns/gpu-data-movement.md`) |
| Global/module variables accessed inside kernels without explicit `copyin`/`firstprivate` (OpenACC) or `defaultmap` discipline (OpenMP target) | Implicit copies every launch, or stale device values | Hoist scalars into the data region once; pass values as dummy arguments |
| `SAVE` variables / global counters updated inside parallel loops without privatization | Data races on host; serialized or wrong results on device | `private`/`firstprivate` locals + one reduction at region end (`patterns/per-thread-stats.md`) |
| Vendor CUDA Fortran (`use cudafor`, `attributes(global)`) in code meant to build with gfortran/ifx host compilers | Fails to compile anywhere except nvfortran | Isolate CUDA Fortran in its own variant module behind a build switch; never mix into portable kernels |

## Host vs. Device Strategy

Directive code must remain *valid sequential Fortran* between directives: a host-only compiler sees the comments and runs the same loops. Therefore:

- Write the loop nest once, correctly ordered for column-major storage; add `!$acc parallel loop` / `!$omp target teams distribute parallel do` around it. Do not write a second, differently-ordered device-only loop nest unless profiling proves the host order is wrong on device (and keep both orders unit-stride in the first index).
- Keep scalar temporaries and loop bounds as plain locals; declare them `private` in the directive where the language requires it instead of relying on compiler defaults.
- Allocation of device-resident state belongs outside timestep loops: one `!$acc data` / `!$omp target data` region (or `enter data` / `target enter data`) around the whole run segment, with `!$acc update self/host` only at genuine host-consumption points.
- Never rely on unified memory to hide missing data clauses in performance-critical loops: page faults and automatic migration masquerade as "GPU is slow" (see `patterns/gpu-data-movement.md`).

## Kinds & Interop Hygiene

- Use `iso_fortran_env` kind parameters (`real32`, `real64`, `int32`, `int64`) everywhere; never hardcode `selected_real_kind(15,307)` or assume `real*8` extensions in portable code.
- Mixed-kind expressions (`real64_value * 3.0`, `dble(i)/n` with integer division) silently insert conversions in hot loops - see `patterns/kind-promotion.md`.
- For C/MPI interop buffers use `iso_c_binding` (`c_loc`, `c_f_pointer`) deliberately; do not pass Fortran array sections to `bind(C)` interfaces expecting contiguous C pointers.

## Verification Rule

Always test every directive optimization on **both** a host-only build (directives ignored or OpenMP CPU threads) **and** the target GPU build before declaring victory. A kernel that is faster on GPU but breaks the CPU fallback is not portable.
