---
name: fortran-guidance
description: Use when writing, editing, or reviewing Fortran modules, kernels, or model code. Covers modern Fortran, interfaces, precision, OpenMP and OpenACC, numerical validation, and project build conventions.
---

# Fortran guidance

Use the project's supported Fortran standard, compilers, build system, and target platforms. For new code, prefer modern Fortran features supported by that toolchain. Apply NCO EE2 requirements for WCOSS and NCO operational delivery using the `ee2-standards` skill.

---

## 1. Core Principles & Memory Safety
* **Modernize deliberately:** Prefer modules, explicit interfaces, and structured control flow in new code. Preserve existing interfaces and numerical behavior when editing legacy code. Modernize legacy constructs where the change serves the task.
* **Typing and interfaces:** Use `implicit none` in program units and provide explicit interfaces, typically through modules or internal procedures. Declare `intent` for data dummy arguments where applicable and choose the intent that reflects how the procedure uses the argument.
* **Precision:** Reuse the project's kind parameters. Use named kinds from `iso_fortran_env` when appropriate, and use matching kinds for literals. Preserve kinds required by external interfaces, file formats, and numerical baselines.

---

## 2. Parallelism and Performance

* **Supported targets:** Preserve each supported serial, threaded, MPI, or accelerator configuration. Verify the host path when adding GPU directives to code that supports host execution.
* **CPU parallelism:** Use standard Fortran `do concurrent` only when iterations satisfy its independence rules and the toolchain supports the intended use. For OpenMP threading, use constructs such as `!$omp parallel do` when the project supports them. Use `default(none)` on applicable parallel constructs and scope shared, private, and reduction variables explicitly.
* **GPU offload:** Use the project's supported OpenACC or OpenMP target directives when profiling justifies offload. Keep data resident across kernels where dependencies allow and synchronize at host or MPI boundaries.
* **Procedures and loops:** Use `pure` or `elemental` where their semantics fit. Choose clear array syntax or explicit loops. In hot paths, check memory traversal, temporaries, and vectorization with compiler reports and measurements.
* **Numerical behavior:** Compare against a representative baseline. Use the project's reproducibility or tolerance requirements, and validate any change to arithmetic order. See the `hpc-fortran-perf` skill for diagnosis and verification.

---

## 3. Operational Integrity & I/O Boundaries
* **Separate computation and I/O:** Keep numerical kernels focused on computation. Handle operational logging, data output, and error reporting at the application boundary using project conventions.
* **HPC Data Formats:** For intensive model arrays and restarts, utilize parallel-aware structures such as NetCDF or HDF5. Light metadata or static tables may use structured CSV or clean binary layout.
* **No Graphing:** Fortran calculates; Python plots. Do not suggest, include, or attempt to link Fortran-based plotting or graphical libraries.
* **Restart and checkpointing:** Apply the restart requirements and cold-start conventions for the operational delivery target.

---

## 4. Documentation (Doxygen Standard)
* **Doxygen Headers:** EVERY module, derived type, function, and subroutine must feature a detailed docstring utilizing standard Doxygen formatting (`!>`).
* **Mandatory Tags:** Docblocks must explicitly incorporate `@brief`, `@details`, `@param[in]`, `@param[out]`, and `@return` tags where applicable.
* **Interoperability:** Document types, shape, layout, strides, and ownership at language boundaries. Use `bind(C)` and `iso_c_binding` for interoperable interfaces where appropriate.

---

## 5. Build and Test

Use the project's documented build and test commands, supported toolchain, and test framework. For a project without an established build system, choose one that fits its dependencies and deployment.

Run compiler-supported diagnostics such as bounds checks and floating-point traps in a debug build where supported. Validate numerical behavior in the optimized configuration as well. Use analytic cases or trusted baselines as appropriate, and check the supported thread counts, rank decompositions, and accelerator configurations affected by the change. Benchmark with matching workload, hardware, compiler settings, and timing boundaries. Record which checks ran and which configurations remain unverified.
