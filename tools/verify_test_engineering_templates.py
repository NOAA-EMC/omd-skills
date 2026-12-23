#!/usr/bin/env python3
"""Runtime template and mutation canary for the `test-engineering` skill.

Complements `validate-skills.yml` (static spec/profile/SkillEvaluator gates) and
`lint.yml` (`ruff`, `shellcheck`, `markdownlint-cli`, `actionlint`) by compiling
and executing the bundled CMake, MPI/GTest, Fortran, and pybind11/Hypothesis
templates against both passing baselines and injected defects:

1. Relative resource link check (`references/*`, `templates/*`, `scripts/*`).
2. `CMakePresets.json` + `TestingAndMPI.cmake` build across C++, Fortran, and
   MPI (`np=1, 3, 4` on a 2-vCPU runner), plus `ScopedMpiScratchDir` cleanup.
3. Negative MPI Rank-2 failure canary (`MPI_Allreduce` non-zero exit propagation),
   MPI ASan heap-OOB canary, and library-level ASan heap-OOB canary.
4. Negative Fortran uninitialized `real(c_double)` signaling-NaN `SIGFPE` canary.
5. Sanitized `pybind11` + `Hypothesis` differential oracle positive pass and
   negative `1e-10` trace-scale dead-zero-kernel canary.
6. GNU C++/Fortran production coverage data and numerical oracle regressions.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run_cmd(
    cmd: list[str],
    *,
    cwd: Path,
    env: dict[str, str] | None = None,
    expect_success: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Execute a command and assert expected zero or non-zero exit status."""
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        env=merged_env,
        text=True,
        capture_output=True,
        check=False,
        timeout=240,
    )
    if expect_success and proc.returncode != 0:
        raise AssertionError(
            f"Command failed (rc={proc.returncode}): {' '.join(cmd)}\n"
            f"--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}"
        )
    if not expect_success and proc.returncode == 0:
        raise AssertionError(
            f"Negative canary unexpectedly succeeded: {' '.join(cmd)}\n"
            f"--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}"
        )
    return proc


def check_internal_resource_links(skill_dir: Path) -> None:
    """Verify every relative file referenced in skill Markdown exists."""
    print("[1/4] Verifying internal references/*, templates/*, scripts/* links...")
    rel_pattern = re.compile(
        r"`((?:references|templates|scripts)/[A-Za-z0-9_./-]+)`"
    )
    md_files = [
        skill_dir / "SKILL.md",
        *sorted((skill_dir / "references").glob("*.md")),
    ]
    for md_file in md_files:
        text = md_file.read_text(encoding="utf-8")
        for rel_ref in rel_pattern.findall(text):
            target = skill_dir / rel_ref
            if not target.is_file():
                raise FileNotFoundError(
                    f"Broken link `{rel_ref}` in {md_file}"
                )
    print("  PASS: internal resource paths resolve")


def check_cmake_mpi_asan_and_fortran(skill_dir: Path, work_dir: Path) -> None:
    """Compile and test CMake, MPI/GTest, ASan, and Fortran sNaN templates."""
    print("[2/4] Building C++/MPI/Fortran canary with TestingAndMPI.cmake...")
    proj = work_dir / "hpc_canary"
    (proj / "cmake").mkdir(parents=True)
    (proj / "src").mkdir()
    (proj / "tests").mkdir()

    shutil.copy2(
        skill_dir / "templates" / "TestingAndMPI.cmake",
        proj / "cmake" / "TestingAndMPI.cmake",
    )
    shutil.copy2(
        skill_dir / "templates" / "CMakePresets.json",
        proj / "CMakePresets.json",
    )
    shutil.copy2(
        skill_dir / "templates" / "mpi_gtest_main.cpp",
        proj / "tests" / "mpi_gtest_main.cpp",
    )
    shutil.copy2(skill_dir / "templates/mpi_scratch.hpp", proj / "tests/mpi_scratch.hpp")

    (proj / "CMakeLists.txt").write_text(
        """cmake_minimum_required(VERSION 3.23)
project(omd_skill_canary LANGUAGES C CXX Fortran)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

include(CTest)
if(BUILD_TESTING)
  include(cmake/TestingAndMPI.cmake)
endif()

add_subdirectory(src)

if(BUILD_TESTING)
  instrument_target(canary_lib)
  add_subdirectory(tests)
endif()
""",
        encoding="utf-8",
    )

    (proj / "src" / "kernel.hpp").write_text(
        """#pragma once
#include <vector>

namespace canary {
double sum_scaled_halo(const std::vector<double>& local_vals, bool trigger_oob);
}
""",
        encoding="utf-8",
    )

    (proj / "src" / "kernel.cpp").write_text(
        """#include "kernel.hpp"

namespace canary {

double sum_scaled_halo(const std::vector<double>& local_vals, bool trigger_oob) {
  if (trigger_oob && !local_vals.empty()) {
    volatile double leaked = local_vals[local_vals.size()];
    return leaked;
  }
  double acc = 0.0;
  for (double v : local_vals) {
    acc += v;
  }
  return acc;
}

}  // namespace canary
""",
        encoding="utf-8",
    )

    (proj / "src" / "fortran_kernel.F90").write_text(
        """module fortran_kernel_mod
  use, intrinsic :: iso_c_binding, only: c_double, c_int
  use, intrinsic :: ieee_exceptions, only: ieee_invalid, ieee_set_halting_mode
  implicit none
contains
  function f_traced_sum(n, arr, trigger_uninit) result(res) &
      bind(C, name="f_traced_sum")
    integer(c_int), value, intent(in) :: n
    real(c_double), intent(in)        :: arr(n)
    integer(c_int), value, intent(in) :: trigger_uninit
    real(c_double)                    :: res
    real(c_double)                    :: uninit_val

    if (trigger_uninit /= 0) then
      ! The host main is C++, so enable the trap in the calling thread.
      call ieee_set_halting_mode(ieee_invalid, .true.)
      res = uninit_val + 1.0_c_double
    else
      res = sum(arr)
    end if
  end function f_traced_sum
end module fortran_kernel_mod
""",
        encoding="utf-8",
    )

    (proj / "src" / "CMakeLists.txt").write_text(
        """add_library(canary_lib STATIC kernel.cpp fortran_kernel.F90)
target_include_directories(canary_lib PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
""",
        encoding="utf-8",
    )

    (proj / "tests" / "serial_tests.cpp").write_text(
        """#include <cstdlib>
#include <vector>
#include <gtest/gtest.h>
#include "kernel.hpp"

extern "C" double f_traced_sum(int n, const double* arr, int trigger_uninit);

TEST(CanarySerialSuite, CppLibraryCleanAndOobCanary) {
  const bool oob = std::getenv("CANARY_TRIGGER_LIB_OOB") != nullptr;
  std::vector<double> vals = {1e-10, 2e-10, 3e-10};
  const double s = canary::sum_scaled_halo(vals, oob);
  EXPECT_NEAR(s, 6e-10, 1e-24);
}

TEST(CanarySerialSuite, FortranRuntimeTrapCanary) {
  const int uninit =
      std::getenv("CANARY_TRIGGER_FORTRAN_UNINIT") != nullptr ? 1 : 0;
  std::vector<double> vals = {1e-9, 2e-9};
  const double s =
      f_traced_sum(static_cast<int>(vals.size()), vals.data(), uninit);
  EXPECT_NEAR(s, 3e-9, 1e-23);
}
""",
        encoding="utf-8",
    )

    (proj / "tests" / "mpi_tests.cpp").write_text(
        r"""#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <vector>
#include <gtest/gtest.h>
#include <mpi.h>

#include "mpi_scratch.hpp"

TEST(CanaryMpiSuite, ScratchIsolationAndRankFailurePropagation) {
  int rank = 0;
  int size = 1;
  MPI_Comm_rank(MPI_COMM_WORLD, &rank);
  MPI_Comm_size(MPI_COMM_WORLD, &size);

  if (std::getenv("CANARY_TRIGGER_MPI_OOB") != nullptr && rank == 0) {
    std::vector<int> values = {1, 2};
    volatile int invalid = values[values.size()];
    (void)invalid;
  }

  std::filesystem::path dir_path;
  {
    mpi_gtest::ScopedMpiScratchDir scratch;
    dir_path = scratch.path();
    ASSERT_TRUE(std::filesystem::exists(dir_path));
    ASSERT_TRUE(std::ofstream(dir_path / "rank.txt") << rank << "\n");
  }
  EXPECT_FALSE(std::filesystem::exists(dir_path));

  if (std::getenv("CANARY_FAIL_RANK2") != nullptr && size >= 3 && rank == 2) {
    EXPECT_EQ(1, 2) << "Intentional Rank 2 failure canary";
  }
}
""",
        encoding="utf-8",
    )

    (proj / "tests" / "CMakeLists.txt").write_text(
        """find_package(GTest REQUIRED)

add_serial_gtest(
  TARGET canary_serial_tests
  SOURCES serial_tests.cpp
  LIBS canary_lib
  LABEL unit
)

add_mpi_gtest(
  TARGET canary_mpi_tests
  SOURCES mpi_tests.cpp mpi_gtest_main.cpp
  LIBS canary_lib
  RANKS 1 3 4
  LABELS "mpi;parallel"
)
""",
        encoding="utf-8",
    )

    run_cmd(["cmake", "--list-presets"], cwd=proj)
    run_cmd(
        [
            "cmake", "--preset", "debug-sanitizers", "-DALLOW_MPI_AS_ROOT=ON",
            "-DALLOW_MPI_OVERSUBSCRIBE=ON", "-DCMAKE_EXE_LINKER_FLAGS=-no-pie",
        ],
        cwd=proj,
    )
    run_cmd(["cmake", "--build", "--preset", "debug-sanitizers"], cwd=proj)
    run_cmd(["ctest", "--preset", "all-sanitized", "--no-tests=error", "-j", "2"], cwd=proj)
    print("  PASS: CMakePresets + serial/MPI (np=1,3,4) positive run")

    print(
        "[3/4] Running negative MPI Rank-2, MPI/library ASan, and Fortran sNaN canaries..."
    )
    rank2_fail = run_cmd(
        ["ctest", "--preset", "mpi-parallel", "-R", "np3"],
        cwd=proj,
        env={"CANARY_FAIL_RANK2": "1"},
        expect_success=False,
    )
    rank2_output = rank2_fail.stdout + rank2_fail.stderr
    assert "MPI Rank 2 FAILURE" in rank2_output, rank2_output

    mpi_oob = run_cmd(
        ["ctest", "--preset", "mpi-parallel", "-R", "np1"],
        cwd=proj,
        env={"CANARY_TRIGGER_MPI_OOB": "1"},
        expect_success=False,
    )
    mpi_oob_output = mpi_oob.stdout + mpi_oob.stderr
    assert "AddressSanitizer: heap-buffer-overflow" in mpi_oob_output, mpi_oob_output

    oob_fail = run_cmd(
        ["ctest", "--preset", "unit-fast", "-R", "CppLibraryCleanAndOobCanary"],
        cwd=proj,
        env={"CANARY_TRIGGER_LIB_OOB": "1"},
        expect_success=False,
    )
    oob_output = oob_fail.stdout + oob_fail.stderr
    assert "AddressSanitizer: heap-buffer-overflow" in oob_output, oob_output

    fpe_fail = run_cmd(
        ["ctest", "--preset", "unit-fast", "-R", "FortranRuntimeTrapCanary"],
        cwd=proj,
        env={"CANARY_TRIGGER_FORTRAN_UNINIT": "1"},
        expect_success=False,
    )
    combined_fpe = fpe_fail.stdout + fpe_fail.stderr
    native_fpe = any(
        marker in combined_fpe
        for marker in ("SIGFPE", "Floating-point exception", "Exception: Numerical")
    )
    asan_fpe = "AddressSanitizer: FPE" in combined_fpe and "f_traced_sum" in combined_fpe
    assert native_fpe or asan_fpe, combined_fpe
    print("  PASS: all four negative compiled canaries failed CTest as required")

    run_cmd(["cmake", "--preset", "coverage"], cwd=proj)
    run_cmd(["cmake", "--build", "--preset", "coverage"], cwd=proj)
    coverage_dir = proj / "build" / "coverage"
    run_cmd(
        [
            "ctest", "--test-dir", str(coverage_dir), "--no-tests=error",
            "-R", "CppLibraryCleanAndOobCanary|FortranRuntimeTrapCanary",
        ],
        cwd=proj,
    )
    for source in ("kernel.cpp", "fortran_kernel.F90"):
        for suffix in ("gcno", "gcda"):
            assert any(coverage_dir.rglob(f"{source}.{suffix}")), (
                f"No production {suffix} data for {source}"
            )
    print("  PASS: GNU coverage recorded in C++ and Fortran production sources")


def check_sanitized_pybind_differential(skill_dir: Path, work_dir: Path) -> None:
    """Build ASan pybind11 module and run positive + negative Hypothesis suite."""
    print("[4/4] Running ASan pybind11 + Hypothesis differential oracle canary...")
    py_proj = work_dir / "pybind_canary"
    (py_proj / "tests").mkdir(parents=True)

    shutil.copy2(
        skill_dir / "templates" / "conftest_scientific.py",
        py_proj / "tests" / "conftest.py",
    )
    shutil.copy2(
        skill_dir / "templates" / "test_pybind_differential.py",
        py_proj / "tests" / "test_pybind_differential.py",
    )
    (py_proj / "tests" / "test_numerical_oracle.py").write_text(
        """import numpy as np
import pytest


@pytest.mark.parametrize(
    "before, after, weight, message",
    [
        ([1.0], [np.inf], 1.0, "conservation fields"),
        ([1.0], [1.0], np.nan, "conservation weights"),
        ([0.5], [2.0], 1e308, "weighted conservation fields"),
        ([0.0, 0.0], [1e308, 1e308], 1.0, "conservation total"),
        ([9e307, -9e307], [9e307, -9e307], 1.0, "conservation total"),
        ([1e308], [-1e308], 1.0, "conservation total"),
    ],
)
def test_conservation_rejects_nonfinite(num_oracle, before, after, weight, message):
    with pytest.raises(AssertionError, match=message):
        num_oracle.assert_conserved(np.array(before), np.array(after), weights=weight)


def test_float32_conservation(num_oracle):
    before = np.array([1e8, 1, -1e8], dtype=np.float32)
    num_oracle.assert_conserved(before, before[[0, 2, 1]])
    with pytest.raises(AssertionError, match="Conservation violated"):
        num_oracle.assert_conserved(before, 2 * np.abs(before))


def test_float32_adjoint(num_oracle):
    rng = np.random.default_rng(42)
    matrix = rng.normal(size=(3, 5)).astype(np.float32)
    dx = rng.normal(size=5).astype(np.float32)
    dy = rng.normal(size=3).astype(np.float32)
    num_oracle.assert_adjoint_identity(lambda v: matrix @ v, lambda v: matrix.T @ v, dx, dy)
    with pytest.raises(AssertionError, match="Adjoint dot-product identity failed"):
        num_oracle.assert_adjoint_identity(lambda v: matrix @ v, lambda v: np.zeros_like(dx), dx, dy)
""",
        encoding="utf-8",
    )
    run_cmd([sys.executable, "-m", "pytest", "-q", "tests/test_numerical_oracle.py"], cwd=py_proj)
    print("  PASS: nonfinite and float32 numerical oracle regressions")

    runner_sh = (skill_dir / "scripts" / "run_sanitized_pytest.sh").resolve()

    (py_proj / "my_cpp_ext.cpp").write_text(
        """#include <cstdlib>
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>

namespace py = pybind11;

py::array_t<double> laplacian_periodic_2d(
    py::array_t<double, py::array::forcecast> u, double dx, double dy) {
  auto buf = u.request();
  const py::ssize_t nx = buf.shape[0];
  const py::ssize_t ny = buf.shape[1];
  py::array_t<double> out({nx, ny});
  auto out_buf = out.request();
  if (nx == 0 || ny == 0) {
    return out;
  }

  const auto* in_ptr = static_cast<const char*>(buf.ptr);
  const py::ssize_t sx = buf.strides[0];
  const py::ssize_t sy = buf.strides[1];
  auto* dst = static_cast<double*>(out_buf.ptr);

  const bool dead_zero = std::getenv("CANARY_DEAD_ZERO_KERNEL") != nullptr;
  const double inv_dx2 = 1.0 / (dx * dx);
  const double inv_dy2 = 1.0 / (dy * dy);

  auto at = [&](py::ssize_t i, py::ssize_t j) -> double {
    const py::ssize_t wi = (i + nx) % nx;
    const py::ssize_t wj = (j + ny) % ny;
    return *reinterpret_cast<const double*>(in_ptr + wi * sx + wj * sy);
  };

  for (py::ssize_t i = 0; i < nx; ++i) {
    for (py::ssize_t j = 0; j < ny; ++j) {
      if (dead_zero) {
        dst[i * ny + j] = 0.0;
      } else {
        const double c = at(i, j);
        const double d2x = (at(i + 1, j) - 2.0 * c + at(i - 1, j)) * inv_dx2;
        const double d2y = (at(i, j + 1) - 2.0 * c + at(i, j - 1)) * inv_dy2;
        dst[i * ny + j] = d2x + d2y;
      }
    }
  }
  return out;
}

PYBIND11_MODULE(my_cpp_ext, m) {
  m.def("laplacian_periodic_2d", &laplacian_periodic_2d);
}
""",
        encoding="utf-8",
    )

    py_inc = (
        subprocess.check_output(
            [sys.executable, "-m", "pybind11", "--includes"], text=True
        )
        .strip()
        .split()
    )
    ext_suffix = subprocess.check_output(
        [
            sys.executable,
            "-c",
            "import sysconfig; print(sysconfig.get_config_var('EXT_SUFFIX'))",
        ],
        text=True,
    ).strip()
    ext_so = py_proj / f"my_cpp_ext{ext_suffix}"

    run_cmd(
        [
            "g++",
            "-O1",
            "-g",
            "-shared",
            "-fPIC",
            "-std=c++17",
            "-fsanitize=address,undefined",
            "-fno-omit-frame-pointer",
            *py_inc,
            "my_cpp_ext.cpp",
            "-o",
            str(ext_so),
        ],
        cwd=py_proj,
    )

    test_target = "tests/test_pybind_differential.py"
    run_cmd(
        [str(runner_sh), "--ext", str(ext_so), test_target, "-q"],
        cwd=py_proj,
        env={"PYTHONPATH": str(py_proj), "PYTHON": sys.executable},
    )
    dead_zero = run_cmd(
        [str(runner_sh), "--ext", str(ext_so), test_target, "-q", "-k", "trace_mode"],
        cwd=py_proj,
        env={
            "PYTHONPATH": str(py_proj),
            "PYTHON": sys.executable,
            "CANARY_DEAD_ZERO_KERNEL": "1",
        },
        expect_success=False,
    )
    assert dead_zero.returncode == 1, dead_zero.stdout + dead_zero.stderr
    assert "trace-mode eigenvalue mismatch" in dead_zero.stdout, dead_zero.stdout
    print("  PASS: pybind11 ASan preload + Hypothesis trace-scale canary")


def main() -> int:
    """Run all runtime template canaries for test-engineering."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--links-only", action="store_true")
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    skill_dir = repo_root / "skills/test-engineering"
    print(f"Running runtime template canaries on: {skill_dir}")

    check_internal_resource_links(skill_dir)
    if args.links_only:
        return 0
    with tempfile.TemporaryDirectory(prefix="omd_skill_canary_") as tmpd:
        work_dir = Path(tmpd)
        check_cmake_mpi_asan_and_fortran(skill_dir, work_dir)
        check_sanitized_pybind_differential(skill_dir, work_dir)

    print("All runtime template canaries passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
