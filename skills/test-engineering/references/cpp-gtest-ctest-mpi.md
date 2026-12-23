# C++ Testing Reference (`GTest`, `eckit`, `FuzzTest` / `RapidCheck`, `CTest`, `ecbuild`, `MPI`)

## 1. `GTest` and `GMock` Core Discipline

- **`ASSERT_*` vs `EXPECT_*`:**
  - Use `ASSERT_*` strictly for fatal preconditions where continuing would dereference null, index out-of-bounds, or deadlock (`ASSERT_NE(ptr, nullptr);`, `ASSERT_EQ(field.size(), n);`). Note that `ASSERT_*` executes `return;` inside the current helper function, so check `HasFatalFailure()` when calling assertion sub-helpers.
  - Use `EXPECT_*` for all independent postconditions so a single failure reports full diagnostic context.
- **Floating-Point Assertions:** Never use `EXPECT_EQ` on floating-point computations. Use `EXPECT_NEAR(actual, expected, abs_tol)` with scale-preserving `abs_tol = atol + rtol * std::max(std::abs(actual), std::abs(expected))` (never clamping scales $< 1.0$ up to `1.0`), or `EXPECT_DOUBLE_EQ` / `EXPECT_FLOAT_EQ` (~4 ULPs) when values are non-zero and well-conditioned.
- **Table-Driven and Multi-Precision Suites:**
  - Use `TEST_P` + `INSTANTIATE_TEST_SUITE_P` with a custom name-suffix lambda (alphanumeric + underscores only) for boundary tables.
  - Use `TYPED_TEST_SUITE(SolverTest, ::testing::Types<float, double>)` to verify templated numerical kernels across precisions with `std::numeric_limits<TypeParam>::epsilon()` scaled tolerances.

---

## 2. Selecting C++ Test & PBT Frameworks (`eckit`, `FuzzTest`, `RapidCheck`)

First inspect `CMakeLists.txt`, `spack.yaml`, `vcpkg.json`, or `conanfile` to match the repository's native harness (for example, `eckit/testing/Test.h` + `oops::Run` in JEDI repositories vs. `GTest` in standalone C++ repositories). When adding C++ property-based testing inside `GTest`:

| Criterion | Google `FuzzTest` (`fuzztest/fuzztest.h`) | `RapidCheck` (`rapidcheck/gtest.h`) |
| :--- | :--- | :--- |
| **Compiler / Platform** | C++17+, best with Clang/GCC + sanitizer coverage | C++14/17/20 across GCC, Clang, Intel/LLVM (`icpx`), MSVC without coverage flags |
| **Execution Modes** | Dual-mode: runs fast (~1s) property tests under standard `ctest`; runs continuous coverage-guided fuzzing via `--fuzz=<Suite.Test>` | Runs fixed count (`RC_PARAMS="max_success=200"`) QuickCheck properties inside `GTest` |
| **Best Use Cases** | Serialization, binary/BUFR/NetCDF metadata parsers, memory-safety boundaries, domain combinators | Domain models, custom struct shrinking (`rc::Arbitrary<T>`), stateful model testing (`rc::state`) |

### Pattern A: Google `FuzzTest` Inside a `GTest` Binary

```cpp
#include <cmath>
#include <vector>
#include "fuzztest/fuzztest.h"
#include "gtest/gtest.h"
#include "my_project/codec.hpp"

void RoundtripPreservesPayload(const std::vector<double>& values) {
  const auto encoded = my_project::Encode(values);
  const auto decoded = my_project::Decode(encoded);
  ASSERT_TRUE(decoded.has_value());
  ASSERT_EQ(decoded->size(), values.size());
  for (size_t i = 0; i < values.size(); ++i) {
    EXPECT_DOUBLE_EQ((*decoded)[i], values[i]);
  }
}

FUZZ_TEST(CodecPbtSuite, RoundtripPreservesPayload)
    .WithDomains(fuzztest::VectorOf(fuzztest::Finite<double>()).WithMaxSize(512));
```

### Pattern B: `RapidCheck` Inside a `GTest` Binary

```cpp
#include <algorithm>
#include <vector>
#include <gtest/gtest.h>
#include <rapidcheck.h>
#include <rapidcheck/gtest.h>
#include "my_project/mesh.hpp"

RC_GTEST_PROP(MeshPbtSuite, MortonSortIsIdempotentAndPermutation, ()) {
  const auto coords = *rc::gen::container<std::vector<uint32_t>>(
      rc::gen::inRange<uint32_t>(0, 1u << 20));
  auto sorted_once = my_project::SortByMortonKey(coords);
  auto sorted_twice = my_project::SortByMortonKey(sorted_once);

  RC_ASSERT(sorted_once == sorted_twice);
  RC_ASSERT(std::is_permutation(coords.begin(), coords.end(), sorted_once.begin()));
}
```

---

## 3. `CMake`, `ecbuild`, Sanitizers, and `CTest` Wiring

The bundled CMake module is an example for a compatible C/C++ toolchain. Attach its instrumentation to each library under test using `instrument_target`. If an instrumented C/C++ library is linked into a Fortran-main executable, configure the matching sanitizer runtime explicitly for that link.

### Instrument Production Libraries, Not Just the Test Runner

Include `templates/TestingAndMPI.cmake` in the root `CMakeLists.txt` and call `instrument_target(<prod_lib>)` for each production library under test after its target is created. The GoogleTest helpers attach the same instrumentation settings to the test runners. Check a production source's compile line in the verification build for the requested flags.

The coverage template requires one coverage runtime across the enabled languages. Use GNU compilers for C/C++/Fortran coverage, or Clang, AppleClang, or IntelLLVM for LLVM coverage in C/C++ builds. Mixed coverage runtimes and unsupported compiler/language combinations fail at configure time.

### Standalone CMake vs. JEDI `ecbuild`

- **JEDI / `ecbuild` Repositories (`find_package(ecbuild)` present):**
  1. Check existing tests first: most JEDI bundles (`oops`, `ufo`, `ioda`, `soca`, `GDASApp`, `RDASApp`) use `#include "eckit/testing/Test.h"` (`CASE("...") { EXPECT(...); }`) rather than `GTest`. Match the repository's assertion header rather than introducing an unscheduled `GTest` dependency.
  2. Compile the MPI test binary **once** via `ecbuild_add_executable` (with `NOINSTALL`), then register multiple MPI rank counts (`1`, `3`, `4`) via `ecbuild_add_test(... COMMAND <exe> MPI <N>)` so sources are not recompiled per rank configuration:

```cmake
ecbuild_add_executable(
  TARGET  test_halo_exchange_exe
  SOURCES halo_mpi_tests.cpp
  LIBS    my_jedi_lib eckit
  NOINSTALL
)

foreach(np IN ITEMS 1 3 4)
  ecbuild_add_test(
    TARGET  test_halo_exchange_np${np}
    COMMAND test_halo_exchange_exe
    MPI     ${np}
    LABELS  "mpi;parallel"
    ENVIRONMENT "OMPI_MCA_rmaps_base_oversubscribe=1"
  )
endforeach()
```

- **Standard CMake Projects:** Use `add_serial_gtest` (`gtest_discover_tests`) and `add_mpi_gtest` from `templates/TestingAndMPI.cmake`.

### Required `CTest` Agent Invocations (HPC Login-Node Safe)

Use explicit failure output and a bounded worker count. Follow the target site rules for build and test workloads on login nodes:

```bash
# Fast inner-loop on unit tests with bounded parallelism (default 4 cores)
ctest --test-dir build --output-on-failure --no-tests=error -j "${CTEST_PARALLEL_LEVEL:-4}" -L unit --timeout 60 -R "CodecPbtSuite"

# Re-run only previously failed tests with verbose output
ctest --test-dir build --rerun-failed --output-on-failure -V --timeout 60
```

Before running heavy multi-rank MPI suites on HPC systems, check whether `SLURM_JOB_ID` or `PBS_JOBID` is set. Note that inside an existing Slurm job step where `MPIEXEC_EXECUTABLE` resolves to `srun`, concurrent `ctest -j 4` `srun` invocations can compete for the same resources. Use sequential `ctest -j 1` unless the site configuration and allocation support separate job steps.

---

## 4. MPI Parallel `CTest` and `GTest` Rules

Testing MPI scientific and HPC codes introduces four failure modes that silently break naive `GTest` + `CTest` setups: **core oversubscription hangs**, **2-vCPU CI runner slot aborts**, **swallowed rank > 0 failures**, and **rank filesystem collisions**.

### Rule 1: `CMake` Registration, `PROCESSORS`, and CI Oversubscription

Always register:

- $N = 1$ (serial degenerate equivalence)
- $N = 3$ (prime/non-divisible rank count to expose remainder-slab and uneven-tile bugs)
- $N = 4$ (even multi-rank partition, e.g., $2 \times 2$ cartesian decomposition)

Set `PROCESSORS <N>` so CTest accounts for MPI ranks. Use `ALLOW_MPI_OVERSUBSCRIBE=ON` only on a dedicated CI runner where Open MPI oversubscription is intentional. On clusters, use launcher and rank settings that fit the allocation.

The template sets the Open MPI 4 and Open MPI 5/PRRTE oversubscription controls
when that option is enabled. For ASan builds it also disables Open MPI's memory
patcher for the MPI test processes, avoiding the documented
[MPI initialization conflict](https://github.com/open-mpi/ompi/issues/13069).
This is a diagnostic setting; do not carry it into performance runs without
checking the target MPI configuration.

### Rule 2: Collective Exit Reduction and Safe Collectives

1. **Never use `ASSERT_*` (early `return`) before an `MPI_Barrier` or collective call** unless *all* ranks are guaranteed to take the exact same return branch; otherwise surviving ranks deadlock waiting on the collective. Use `EXPECT_*` locally and synchronize failure status across `MPI_COMM_WORLD`.
2. **Use `templates/mpi_gtest_main.cpp`** as the `main()` entry point for MPI GTest executables so non-root ranks stay quiet on pass, print rank-tagged `[MPI Rank r FAILURE] Suite.Test (file:line)` `stderr` diagnostics immediately on failure, and execute `MPI_Allreduce(..., MPI_MAX, ...)` on `RUN_ALL_TESTS()`.

### Rule 3: MPI Domain-Decomposition Invariance and RAII Scratch Directories

- **Decomposition Invariance Oracle:** Construct a global deterministic initial field $U_0$ across all ranks, partition across $P$ ranks (using non-divisible grid dimensions like $17 \times 13$ across 3 ranks), advance 1 step with halo exchange, gather to rank 0, and compare against the 1-rank serial update:
  - Purely local stencil updates (no global `MPI_Allreduce` inside the operator) must match **bit-for-bit** (`EXPECT_EQ(u_parallel[i], u_serial[i])`).
  - Operators containing global MPI reductions (`MPI_SUM` dot products, spectral norms, global CFL step computation) must match within scale-preserving reduction rounding bounds (`atol + rtol * scale`).
- **Rank-local scratch:** Use the helper in `templates/mpi_scratch.hpp` for temporary files local to each rank. If a test needs shared data, allocate the directory on a verified shared filesystem and coordinate access and cleanup explicitly.
