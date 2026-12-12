---
description: NWS Office of Modeling and Development - C++ Guidelines
applyTo: "**/*.{cpp,hpp,c,h,cc,hh,cxx,hxx}"
---

# C and C++ guidance

Follow the project's language standard, supported compilers, dependencies, public interfaces, and build system. Apply the [EE2 review gate](ee2-review-gate.instructions.md) for the deployment target.

## Ownership and interfaces

- Make ownership, lifetimes, bounds, and error handling explicit. Use RAII and const correctness where appropriate in C++. Preserve C compatibility for C interfaces.
- Use the project's available non-owning view types. `std::span` and `std::mdspan` are options when supported. Match Fortran array shapes, strides, and layout across interoperable interfaces. For contiguous column-major arrays, a supported mdspan type with `layout_left` can describe the storage directly.
- For C/Fortran interoperability, verify declarations against `bind(C)` and `iso_c_binding`. Document shape, stride, ownership, and lifetime at the boundary.

## Parallel performance

- Use the project's supported CPU and accelerator models. In Kokkos projects, follow the configured execution and memory spaces and applicable view ownership conventions. See the [C++ performance skill](../../skills/hpc-cpp-perf/SKILL.md) for profile-driven tuning.
- Measure representative performance and validate synchronization, numerical accuracy, and behavior on the supported targets after parallel changes.
- Keep numerical kernels focused on computation. Follow the application conventions for operational logging, output, documentation, and error reporting.

## Build and test

Use the project's documented build, test framework, warning configuration, and numerical tolerances. Verify the affected compiler and backend configurations where available. Report the checks run and any coverage gaps.
