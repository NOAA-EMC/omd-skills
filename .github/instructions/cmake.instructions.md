---
description: NWS Office of Modeling and Development - CMake, ecbuild, and CTest Standards for HPC
applyTo: "**/CMakeLists.txt, **/*.cmake, **/*.cmake.in, **/CTestConfig.cmake, **/CMakePresets.json"
---

# CMake and ecbuild

For CMake, ecbuild, or CTest changes, use `cmake-hpc`. Follow the project's supported toolchains and keep dependencies and compiler options scoped to their targets. Verify required tests are registered and actually run.
