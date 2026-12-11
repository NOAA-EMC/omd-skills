# Use a skill

## Choose a capability

Browse the [skill catalog](skill-catalog.md), or list names from the repository checkout:

```bash
./install.sh --list
```

For search by description, use the separate [skill-search helper](https://github.com/NOAA-EMC/omd-skills/tree/develop/skill-search). Skill selection and explicit invocation vary by agent client. A skill is guidance for the agent, not a guarantee that the client has the tools or permissions it needs.

## Ask for a concrete outcome

Give the agent the repository or files, your goal, and constraints such as the target machine or whether you want a review or an edit. For example:

> Review this repository's documentation against the code and report gaps with evidence. Do not edit files.

Or:

> Help me draft a Slurm job for Hera. Ask me for missing resource requirements and explain what I should verify before submitting it.

The [catalog](skill-catalog.md) includes an example request for each skill. Adjust the request and check the relevant `SKILL.md` for current details. Explicitly authorize external changes such as issue creation or publishing when you want them.

## Choose a performance workflow

| Goal | Skill | What to provide |
| --- | --- | --- |
| Collect CPU or NVIDIA GPU profiles; optionally use a gated Fortran-to-Kokkos port | `nsight` | Application, representative inputs, compiler and hardware; available Nsight and MCP tools |
| Diagnose or optimize C++, Kokkos, or MPI | `hpc-cpp-perf` | Source, target CPU/GPU and MPI environment, and profiles if available |
| Diagnose or optimize Fortran, OpenACC/OpenMP-target, or MPI-Fortran | `hpc-fortran-perf` | Source, compiler and flags, target CPU/GPU and MPI environment (`mpi_f08` vs `mpif.h`), and profiles if available |
| Port an application to GPU in iterative rounds | `nsight-port-cpu-to-gpu` | Application, GPU and toolchain, representative workload, and intended target framework |
| Diagnose Dask-backed Xarray and other Python workflows | `dask` | Dataset layout, file backend, chunking, environment, worker configuration, and representative workload |

The [catalog](skill-catalog.md) links to each skill’s full instructions. Nsight profiling requires the relevant NVIDIA tools; standalone profiling does not require MCP. ChiefPort-gated porting depends on compatible tools and accepted evidence. The application porting skill requires an NVIDIA GPU and a supported flavor toolchain. For HPC runs, check site policies and resource limits before submitting work.

The `dask` skill routes profile evidence, source review, or a new pipeline design to targeted optimization patterns and scientific verification. For performance tasks, ask for a measured baseline and an explanation of what was actually tested. For scientific workloads, supply expected units, masks, numerical tolerances and reference results when available. A profile or proposed change alone does not establish a speedup or numerical equivalence.

## Check the result

1. Confirm the agent worked on the intended project and understood the scope.
2. Review its cited source files, assumptions, prerequisites, and any proposed changes.
3. Check what it actually tested and what remains unverified. A successful script or test does not establish scientific validity.
4. For HPC and operational work, verify current system policies, accounts, queues, and resource requests with authoritative operator guidance before submitting work.

If the agent does not see an installed skill, verify the destination in the [installer reference](agent-install.md), then follow your client's refresh instructions. Client behavior is not tested by `install.sh`.
