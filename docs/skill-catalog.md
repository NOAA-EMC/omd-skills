# Skill catalog

Choose a skill by task. The examples are starting points; adapt them to your project and agent. Some workflows need external tools, access, or a supported client. Review the linked instructions and verify outputs. For installation, see [Getting Started](getting_started.md). Each result is a proposed answer, review, or change appropriate to the request; inspect the linked instructions for exact outputs and tool requirements. Skills that operate on external systems require access and the appropriate authorization. HPC and scientific outputs require verification against current operator guidance and project evidence.

## Language guidance

### bash-guidance

Use when writing, editing, or reviewing Bash and POSIX shell scripts, command-line helpers, or job wrappers. Covers shell compatibility, quoting, status propagation, temporary files, and validation.

**Details:** [Bash and shell guidance](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/bash-guidance/SKILL.md).

### cpp-guidance

Use when writing, editing, or reviewing C and C++ code. Covers project toolchains, ownership, interfaces, Fortran interoperability, parallel code, and build and test checks.

**Details:** [C and C++ guidance](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/cpp-guidance/SKILL.md).

### fortran-guidance

Use when writing, editing, or reviewing Fortran modules, kernels, or model code. Covers modern Fortran, interfaces, precision, OpenMP and OpenACC, numerical validation, and project build conventions.

**Details:** [Fortran guidance](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/fortran-guidance/SKILL.md).

### python-guidance

Use when writing, editing, or reviewing Python tools, scientific workflows, or model code. Covers project environments, eager and lazy data, array contracts, ML backends, and tests.

**Details:** [Python guidance](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/python-guidance/SKILL.md).

## Build and scientific libraries

### make-guidance

Use when writing or reviewing GNU Makefiles and .mk files. Covers dependencies, recipes, variable overrides, parallel builds, portability, and verification.

**Details:** [Make guidance](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/make-guidance/SKILL.md).

### scientific-libraries

Use when working with ESMF coupling, PIO, parallel NetCDF, Zarr, or NCEPLIBS. Covers API and version checks, parallel I/O, chunk ownership, and operational integration.

**Details:** [Scientific library guidance](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/scientific-libraries/SKILL.md).

## Documentation

### doc-maintenance

Use when documentation is missing, stale, hard to navigate, or needs checking against source code, tests, build configuration, model behavior, or workflows in ocean and atmosphere modeling projects.

**Try asking:** “Audit the documentation against the implementation and report evidence-backed gaps.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/doc-maintenance/SKILL.md).

### diataxis-docs

Orchestrate, generate, audit, lint, and maintain project documentation following the Diataxis framework (Tutorials, How-to Guides, Reference, Explanation) with two-tier CI automation and Vale prose linting. Use when initializing project documentation (init), auditing docs for code staleness, quadrant drift, tutorial cognitive walkthroughs, or writing quality (audit), reviewing PR documentation impact (review-pr), refactoring mixed-mode docs (update), setting up CI freshness/Vale gates (setup-ci), or generating Zensical-ready documentation trees.

**Try asking:** “Map these docs to reader tasks and identify missing or mixed content.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/documentation-skills/diataxis-docs/SKILL.md).

### sphinx-to-zensical

Migrate documentation projects from Sphinx (reStructuredText, MyST, Read the Docs, conf.py, BibTeX, Jupyter notebooks) to Zensical (zensical.toml and Python Markdown). Use when converting .rst files to Markdown, translating Sphinx directives/roles (toctree, autodoc, autosummary, breathe, intersphinx, literalinclude, math, cite, bibliography), migrating nbsphinx or myst-nb notebooks, replacing conf.py with zensical.toml, or migrating scientific/HPC Python, C++, or Fortran docs off Sphinx.

**Try asking:** “Inventory this Sphinx site and plan a verified Zensical migration.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/documentation-skills/sphinx-to-zensical/SKILL.md).

### zensical

Configure, author, migrate, and deploy documentation sites with Zensical (the Rust and Python static site generator from the Material for MkDocs team). Use when setting up zensical.toml, scaffolding sites with zensical new, migrating from MkDocs or Material for MkDocs, configuring Python Markdown extensions, admonitions, content tabs, navigation, awesome-nav, mkdocstrings, or GitHub Actions deployments.

**Try asking:** “Help me configure a Zensical site for this repository.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/documentation-skills/zensical/SKILL.md).

### doxygen-zensical

Integrate Doxygen API documentation (Fortran, C, C++) into a Zensical static documentation site. Use when configuring a Doxyfile for XML output, blanking attribute macros and compiler directives that steal a doc comment, converting Doxygen XML into Zensical-ready Markdown reference pages, wiring Fortran/C/C++ API docs into Diataxis Reference sections, or automating Doxygen + Zensical builds in GitHub Actions.

**Try asking:** “Plan API reference generation for this Fortran library with Doxygen and Zensical.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/documentation-skills/doxygen-zensical/SKILL.md).

### zensical-ci-pages

Configure GitHub Pages hosting and GitHub Actions CI/CD pipelines for Zensical documentation sites. Use when setting up automated Zensical builds, PR validation checks, lychee internal and external link checking, uv dependency caching, GitHub Pages artifact deployments, or multi-version documentation with mike.

**Try asking:** “Review the CI needed to build and publish this Zensical site.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/documentation-skills/zensical-ci-pages/SKILL.md).

### mermaid-diagrams

Author, style, validate, and export production-quality Mermaid diagrams for Zensical documentation, GitHub Markdown, and technical notes/PDFs. Use when creating architecture flowcharts, sequence diagrams, state machines, class diagrams, ER diagrams, Gantt timelines, or lightweight XY charts; applying NOAA/Section 508 colorblind-safe dual-theme styling; adding accTitle/accDescr accessibility metadata; debugging Mermaid syntax errors; or configuring mmdc CI validation and SVG/PNG/PDF export.

**Try asking:** “Create an accessible Mermaid diagram of this workflow.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/documentation-skills/mermaid-diagrams/SKILL.md).

## Scientific Python

### dask

Diagnose and optimize Dask-backed Xarray, arrays, DataFrames and distributed scientific workflows. Uses an evidence-driven performance workflow that reruns after each verified change until a complete pass finds no new actionable optimization, optionally delegating independent evidence areas to subagents, with targeted patterns for chunking, task graphs, Python hotspots, I/O, regridding, memory, and HPC worker configuration. Preserve the project’s supported dependencies and validate performance and scientific results.

**Try asking:** “Diagnose the memory and task graph bottlenecks in my Dask-backed Xarray workflow.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/dask/SKILL.md).

## Performance and GPU porting

### chiefport

Plan and carry out ChiefPort-gated Fortran-to-C++/Kokkos ports, with CPU and GPU validation and session reports.

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/chiefport/SKILL.md).

### nsight

Collect CPU and NVIDIA GPU profiles with Nsight Systems and Nsight Compute, or use the ChiefPort-gated Fortran-to-C++/Kokkos workflow. Standalone profiling does not require MCP servers. Gated porting needs compatible ChiefPort tools and evidence; use authoritative Kokkos documentation if OMD documentation is unavailable.

**Try asking:** “Profile this Fortran routine with Nsight and identify the hotspots to investigate.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/nsight/SKILL.md).

### hpc-cpp-perf

Diagnose and optimize existing or new C++, Kokkos, and MPI code using GPU, CPU, or MPI profiles or source inspection. The skill routes to relevant patterns for portability, communication, CPU optimization, and floating-point checks; profiling collection is covered by `nsight` or another appropriate profiler.

**Try asking:** “Review this Kokkos halo exchange and its MPI profile for performance bottlenecks; preserve numerical correctness.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-cpp-perf/SKILL.md).

### hpc-fortran-perf

Diagnose and optimize existing or new Fortran code — host CPU kernels (column-major layout, array temporaries, intrinsics), OpenACC/OpenMP-target GPU offload (data clauses, launch overhead), and distributed MPI (`mpi_f08` halos, collectives, parallel NetCDF-4 I/O) — using GPU, CPU, or MPI profiles or source inspection. The skill follows the `hpc-cpp-perf` workflow to match evidence to Fortran optimization patterns, verify numerical results, and measure changes against a baseline.

**Try asking:** “Review this OpenACC physics kernel and its `nsys` profile for performance bottlenecks; preserve numerical correctness.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-fortran-perf/SKILL.md).

### nsight-port-cpu-to-gpu

Guide an iterative application-level GPU port using Nsight Systems and a flavor for Fortran OpenACC, Fortran OpenMP, C++ CUDA, or C++ Kokkos. Requires an NVIDIA GPU, `nsys`, Git, and a suitable toolchain. This workflow is not intended for tuning a single already-ported kernel.

**Try asking:** “Help me plan a profile-guided GPU port of this Fortran application using OpenACC.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/nsight-port-cpu-to-gpu/SKILL.md).

## HPC and schedulers

### slurm

Slurm workload manager for HPC batch job scheduling, including NOAA RDHPCS fleet policy. Use when submitting jobs with sbatch/salloc/srun, monitoring with squeue/sacct/sreport, cancelling with scancel, writing #SBATCH job scripts, choosing RDHPCS QOS tiers (batch, urgent, debug, long, windfall, gpu, gpuwf), respecting login-node and scratch rules on Hera, Ursa, Orion, Hercules, or Gaea, escalating a pending job's QOS with scontrol update, or checking fair-share and file-system quotas with sacctmgr, sfairshare, saccount_params, or quota.

**Try asking:** “Help me draft a Slurm job with the resources I specify.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-skills/slurm/SKILL.md).

### pbs

PBS/OpenPBS job scheduler for HPC batch job scheduling. Use when submitting batch or interactive jobs with qsub, monitoring with qstat, deleting with qdel, writing #PBS job scripts, specifying resources with the select/ncpus/ mem/ngpus syntax, setting walltime, working with job arrays (-t flag), setting dependencies with -W depend=, checking job accounting, or troubleshooting jobs on any PBS or OpenPBS cluster.

**Try asking:** “Help me draft a PBS job and explain its resource requests.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-skills/pbs/SKILL.md).

### rdhpcs-cloud

NOAA RDHPCS Cloud computing on the Parallel Works platform, plus Parallel Works access to on-prem RDHPCS systems. Use when creating a custom HPC cluster on demand through the NOAA RDHPCS Portal, running Jupyter or VS Code on a Slurm compute node in a cloud cluster, choosing Lustre, bucket or blob, or contrib NFS storage, fixing the $HOME/pw quota warning that Parallel Works triggers on an on-prem system, estimating cost with the PW cost calculator or real-time dashboard, watching the project allocation freeze thresholds, or moving cloud data with Globus and its egress charges.

**Try asking:** “Explain how to choose storage for an RDHPCS cloud workflow.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-skills/rdhpcs-cloud/SKILL.md).

### rdhpcs-gaea

NOAA RDHPCS Gaea system at Oak Ridge National Laboratory's NCCS, a federated Slurm cluster with HPE Cray EX 3000 compute and the Cray Programming Environment. Use when writing Slurm jobs for Gaea, selecting the c5, c6, c7, or es cluster with -M or --clusters, choosing the batch or novel partition or the normal, debug, urgent, windfall, dtn, ppan, hpss, or interactive QOS, targeting C5, C6, or C7 AMD EPYC node generations, using the dtn_f5_f6 partition with --constraint=f5 or --constraint=f6, placing data on the cluster-specific /gpfs/f5, /gpfs/f6, or /gpfs/f7 filesystems or the /ncrc/home[12] and /ncrc/proj NFS areas, or compiling with the cc, CC, and ftn Cray wrappers and PrgEnv modules.

**Try asking:** “Help me prepare a Gaea job for the resources I specify.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-skills/rdhpcs-gaea/SKILL.md).

### rdhpcs-hera

NOAA RDHPCS Hera supercomputer at the NESCC facility in Fairmont West Virginia. Use when writing Slurm job scripts for Hera, choosing a Hera partition (hera, bigmem, novel, service) or QOS (batch, urgent, debug, long, windfall), requesting Intel Skylake 40-core nodes, pairing Intel compilers with IntelMPI or PGI with MVAPICH2, setting I_MPI_EXTRA_FILESYSTEM for MPI-IO on Lustre, placing data on /home, /scratch3-4, or /scratch5, archiving to HPSS, or checking Hera quotas and allocations.

**Try asking:** “Help me prepare a Hera job for the resources I specify.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-skills/rdhpcs-hera/SKILL.md).

### rdhpcs-hercules

NOAA RDHPCS Hercules at the Mississippi State University HPC2 collaboratory. Use when writing Slurm job scripts for Hercules, choosing the hercules or service partition, requesting 80-core Xeon Platinum 8380 nodes with 512 GB of memory, placing data on the work or work2 Lustre scratch filesystems or the 10 GB NFS home, using MSU-HPC accounts separate from RDHPCS accounts, setting up cron on hercules-login-1, or discovering LMOD modules on Hercules.

**Try asking:** “Help me prepare a Hercules job for the resources I specify.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-skills/rdhpcs-hercules/SKILL.md).

### rdhpcs-mercury

NOAA RDHPCS Mercury data-transfer system for moving data to and from collaborators. Use when planning a transfer to or from RDHPCS, deciding between Mercury trusted and untrusted data transfer nodes, placing files in /collab2/data or /collab2/data_untrusted, working out why /home is missing on a DTN, using Mercury CRON or HPSS access, or reaching Mercury through an RDHPCS bastion with a CAC/PIV or YubiKey certificate.

**Try asking:** “Help me plan an RDHPCS data transfer using Mercury.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-skills/rdhpcs-mercury/SKILL.md).

### rdhpcs-orion

NOAA RDHPCS Orion system at the Mississippi State University HPC2 collaboratory. Use when writing Slurm job scripts for Orion, choosing the orion, bigmem, or service partition, requesting Skylake 40-core nodes, working with MSU-HPC account management that is separate from RDHPCS accounts, placing data on the work or work2 Lustre scratch filesystems or the 10 GB NFS home, using cron on orion-login-1, or discovering LMOD compiler and MPI modules on Orion.

**Try asking:** “Help me prepare an Orion job for the resources I specify.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-skills/rdhpcs-orion/SKILL.md).

### rdhpcs-ppan

NOAA RDHPCS PPAN (Pan) post-processing and analysis cluster at GFDL in Princeton. Use when writing Slurm job scripts for PPAN, choosing the batch, stage, workflow, dask, hpetest, or gpu partition, targeting the an* analysis hosts or pp* post-processing hosts across mixed Xeon generations, running post-processing for a Gaea model run, working with the tape-backed /archive and CXFS /work filesystems, using /vftmp, $TMPDIR, /ptmp, /nbhome, or /net storage, checking quotas with homeuse, quotause, or archrpt, recalling tape files with dmget, or transferring files with gcp.

**Try asking:** “Help me plan a post-processing job on PPAN.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-skills/rdhpcs-ppan/SKILL.md).

### rdhpcs-ursa

NOAA RDHPCS Ursa system at NESCC in Fairmont West Virginia, covering both CPU and GPU queues. Use when writing Slurm jobs for Ursa, choosing between the u1-compute CPU partition and the u1-h100, u1-gh, and u1-mi300x GPU partitions, pairing a GPU partition with the gpu or gpuwf QOS, requesting NVIDIA H100, GH200 Grace Hopper, or AMD MI300X accelerators with --gpus=h100:N, --gpus=gh200:N, or --gpus=mi300x:N, deciding whether a gpu- project allocation is required, using --exclusive on shared nodes, or loading Intel oneAPI, nvhpc, AOCC, HPC-X, or ROCm on Ursa.

**Try asking:** “Help me prepare an Ursa job for the CPU or GPU resources I specify.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/hpc-skills/rdhpcs-ursa/SKILL.md).

## Test engineering

### test-engineering

Design, write, or debug pytest, GoogleTest, and CTest suites. Load guides for
property-based tests, scientific tolerances, MPI, and Fortran interop as needed.
Use the bundled templates when the project needs a test harness.

**Try asking:** “Add a pytest regression for this boundary case, then verify
that our required CTest and GoogleTest cases register and run.”

**Details:** [Test engineering skill](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/test-engineering/SKILL.md).

## Code review

### pr-review

Review a pull request against pinned revisions, triage existing comments, and check CI evidence. Preparing a pending GitHub review requires authenticated GitHub tooling; inspect the skill instructions and authorize any external write.

**Try asking:** “Review this pull request against its current base and head, and report evidence-backed findings.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/code-review/pr-review/SKILL.md).

## Git and GitHub

### git-commit

Use this skill when the user wants to make a Git commit or split changes into more than one commit. Also use it when the user types "/commit" or asks for a conventional commit. The skill examines the diff, stages the related files, writes a Conventional Commits message, and runs git commit. Do not use it when the user wants only a commit message and no commit. Do not use it to push, open a pull request, rebase, or change the commit history.

**Try asking:** “Review these changes and prepare a conventional commit.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/git-commit/SKILL.md).

### git-flow-branch-creator

Intelligent Git Flow branch creator that analyzes git status/diff and creates appropriate branches following the nvie Git Flow branching model.

**Try asking:** “Help me choose and create a Git Flow branch for this change.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/git-flow-branch-creator/SKILL.md).

### github-actions-efficiency

Audit GitHub Actions workflow efficiency and recommend fixes to reduce CI minutes and costs.

**Try asking:** “Review this workflow for unnecessary CI time and costs.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/github-actions-efficiency/SKILL.md).

### github-actions-hardening

Security hardening reviewer for GitHub Actions workflow files (.github/workflows/*.yml). Reasons about the Actions threat model that pattern matchers and general code linters miss — untrusted-input script injection, privileged triggers running fork code, mutable action references, and over-scoped tokens. Use this skill when asked to review, audit, harden, or secure a GitHub Actions workflow, when writing a new workflow, or for any request like "is this workflow safe?", "review my CI for security issues", "why is pull_request_target dangerous here?", "pin my actions", or "lock down GITHUB_TOKEN permissions". Covers script injection via ${{ }} interpolation, pull_request_target / workflow_run privilege escalation, SHA-pinning of third-party actions, least-privilege permissions, GITHUB_ENV/GITHUB_OUTPUT injection, secret exposure, OIDC over long-lived credentials, and self-hosted runner exposure on public repositories.

**Try asking:** “Review this GitHub Actions workflow for security risks.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/github-actions-hardening/SKILL.md).

### github-actions-runtime-upgrade-conventions

Upgrade GitHub Actions to supported runtimes by selecting safe action versions, preserving workflow behavior, and validating post-upgrade execution.

**Try asking:** “Plan an action runtime upgrade while preserving workflow behavior.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/github-actions-runtime-upgrade-conventions/SKILL.md).

### github-issues

Create, update, and manage GitHub issues using MCP tools. Use this skill when users want to create bug reports, feature requests, or task issues, update existing issues, add labels/assignees/milestones, manage repository labels, set issue fields (dates, priority, custom fields), set issue types, manage issue workflows, link issues, add dependencies, or track blocked-by/blocking relationships. Triggers on requests like "create an issue", "file a bug", "request a feature", "update issue X", "set the priority", "set the start date", "create a label", "rename a label", "list repo labels", "link issues", "add dependency", "blocked by", "blocking", or any GitHub issue management task.

**Try asking:** “Help me prepare an issue describing this bug.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/github-issues/SKILL.md).

### github-release

Guides IA through releasing a new version of a GitHub library end-to-end. Handles SemVer versioning and Keep a Changelog formatting automatically.

**Try asking:** “Help me prepare a release from these changes.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/github-release/SKILL.md).

## Research and standards

### cmake-hpc

Review or write CMake, ecbuild, and CTest configuration for HPC projects, including dependency discovery, compiler flags, and checks for silently skipped tests.

**Try asking:** “Review this HPC project's CMake and CTest setup for portability and tests that silently skip.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/omd-standards/cmake-hpc/SKILL.md).


### literature-search

Search scientific literature across arXiv, PubMed, Semantic Scholar, Google Scholar, and Earth-system-modeling and geoscience journals. Use when finding papers, reviewing research topics, building bibliographies, or exploring citation networks.

**Try asking:** “Find and summarize relevant literature on ocean data assimilation.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/literature-search/SKILL.md).

### ee2-standards

NCO Environmental Equivalence (EE2) production standards for code, shell scripts, and job delivery on WCOSS. Use when writing or reviewing operational Fortran, C, Python, or Bash for NCO delivery, checking FATAL ERROR and WARNING conventions, restart and cleanup rules, COM directory and file naming, prod_util calls such as err_chk or prep_step, module-driven builds, or release and bugfix branch naming.

**Try asking:** “Review this operational delivery against applicable EE2 requirements.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/omd-standards/ee2-standards/SKILL.md).

### prompt-optimizer

Turn any rough prompt, half-formed idea, or task description into a finished, ready-to-send prompt optimized for any LLM model inside a chat interface — NOT the API. Use this skill whenever the user wants to write, rewrite, optimize, improve, sharpen, or polish a prompt for chat. Trigger phrases include "rewrite this prompt", "make this a better prompt", "optimize this prompt", "turn this into a prompt", "help me prompt this", "draft a prompt that...", "I want to ask...", or whenever the user pastes a draft prompt and asks for improvements. Also trigger when the user describes a task they plan to send to an LLM model and clearly wants a reusable, well-structured prompt rather than a direct answer. The output is always a single, copy-pasteable prompt in a code block that the user sends as-is — never a template with placeholders.

**Try asking:** “Help me clarify and improve this prompt for a chat assistant.”

**Details:** [Skill instructions](https://github.com/NOAA-EMC/omd-skills/blob/develop/skills/prompt-optimizer/SKILL.md).
