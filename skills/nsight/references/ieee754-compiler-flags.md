# IEEE 754 Compiler, CMake & Kokkos Verification Guide

## 1. Strict IEEE 754 Verification Flags (`ieee_strict_mode = true`)

Compilers fuse `a * b + c` into single-rounding FMA instructions by default at `-O2`/`-O3`, and Intel compilers default to value-unsafe `-fp-model=fast`. Always pass explicit IEEE 754 flags during `baseline` and `correctness`:

| Toolchain | Strict IEEE 754 Flags (FMA Off, Subnormals Preserved, Exact Div/Sqrt) |
| :--- | :--- |
| **GCC (`gfortran` / `g++`)** | `-O2 -fno-fast-math -ffp-contract=off -fno-unsafe-math-optimizations -fno-associative-math` |
| **Clang / LLVM (`flang-new` / `clang++`)** | `-O2 -fno-fast-math -ffp-contract=off -fno-unsafe-math-optimizations` |
| **Intel (`ifx` / `icpx`)** | `-O2 -fp-model=strict -fimf-arch-consistency=true` |
| **NVIDIA CUDA (`nvcc` / `nvcc_wrapper`)** | `-O2 --fmad=false --prec-div=true --prec-sqrt=true --ftz=false` |
| **AMD ROCm (`hipcc`)** | `-O2 -fno-fast-math -ffp-contract=off -munsafe-fp-atomics=false` |

## 2. CMake Preset Pattern for Dual-Target IEEE 754 Verification

```cmake
option(CHIEFPORT_IEEE_STRICT "Enforce strict IEEE 754 verification flags" ON)

if(CHIEFPORT_IEEE_STRICT)
  foreach(lang IN ITEMS CXX Fortran)
    if(CMAKE_${lang}_COMPILER_ID MATCHES "^(GNU|Clang|LLVMFlang)$")
      add_compile_options(
        "$<$<COMPILE_LANGUAGE:${lang}>:-fno-fast-math>"
        "$<$<COMPILE_LANGUAGE:${lang}>:-ffp-contract=off>"
        "$<$<COMPILE_LANGUAGE:${lang}>:-fno-unsafe-math-optimizations>")
    elseif(CMAKE_${lang}_COMPILER_ID STREQUAL "IntelLLVM")
      add_compile_options("$<$<COMPILE_LANGUAGE:${lang}>:-fp-model=strict>")
    endif()
  endforeach()
  if(CMAKE_CUDA_COMPILER_ID STREQUAL "NVIDIA")
    add_compile_options(
      "$<$<COMPILE_LANGUAGE:CUDA>:--fmad=false>"
      "$<$<COMPILE_LANGUAGE:CUDA>:--prec-div=true>"
      "$<$<COMPILE_LANGUAGE:CUDA>:--prec-sqrt=true>"
      "$<$<COMPILE_LANGUAGE:CUDA>:--ftz=false>")
  endif()
endif()
```

The CUDA options above apply to files compiled as CMake CUDA language. If Kokkos uses `nvcc_wrapper` as the C++ compiler, configure and verify the device flags through that toolchain separately. Check the actual compile commands for every enabled language and compiler.

## 3. Strictly Forbidden Flags (All Stages)

`chiefport-mcp` rejects any baseline, correctness, or benchmark submission containing:
- `-ffast-math`, `-Ofast`, `-funsafe-math-optimizations`, `-ffinite-math-only`, `-fassociative-math`, `-freciprocal-math`
- `-fp-model=fast` / `-fp-model fast`
- `--use_fast_math` / `-use_fast_math`, `--ftz=true`, `--prec-div=false`, `--prec-sqrt=false`

## 4. Kokkos IEEE 754 Idioms

- **Special Values (`NaN` / `Inf`)**: Never call `std::isnan(x)` or `std::isfinite(x)` inside `KOKKOS_LAMBDA` or `KOKKOS_INLINE_FUNCTION`. Include `<Kokkos_MathematicalFunctions.hpp>` and call `Kokkos::isnan(x)` and `Kokkos::isfinite(x)`.
- **Pointwise vs. Reduction Kernels**:
  - Set pointwise absolute, relative, and ULP tolerances from model requirements and reference tests; strict flags alone do not guarantee a universal error bound.
  - `Kokkos::parallel_reduce` and atomic accumulations reorder floating-point summation (`(a + b) + c != a + (b + c)`). Record reductions when supported and use tolerances justified by the numerical problem and reference tests.
