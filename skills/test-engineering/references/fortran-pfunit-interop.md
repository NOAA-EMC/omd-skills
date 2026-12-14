# Fortran Scientific Testing Reference (`gfortran`/`ifx`, `pFUnit`, `fckit`/`funit`, `iso_c_binding` + `Hypothesis`)

A major portion of Earth System Modeling and NWP infrastructure (UFS/CCPP physics, FV3, MOM6, NCEPLIBS, GSI, JEDI Fortran bindings) is written in Fortran 90/2003/2008. Apply the same anti-tautology, conservation, and decomposition-invariance standards to Fortran routines using compiler runtime traps, native Fortran unit harnesses, and Python-driven property-based differential wrappers.

---

## 1. Compiler Runtime Checks for Fortran

Uninitialized reals, out-of-bounds array slices (`q(i, k+1)`), array-temporary aliasing, and silent `NaN` propagation are the most common defects in numerical Fortran. Use the project’s supported compiler and choose relevant runtime diagnostics for a verification build:

| Compiler (`CMAKE_Fortran_COMPILER_ID`) | Example Debug / Verification Flags | What They Trap |
| :--- | :--- | :--- |
| **`GNU` (`gfortran`)** | `-O1 -g -fbacktrace -fcheck=all -ffpe-trap=invalid,zero,overflow -finit-real=snan -finit-integer=-99999999` | Array bounds, mismatched array dummy shapes, pointer/allocatable misuse, division by zero, `NaN` generation, and some uses of uninitialized local reals initialized to signaling NaN. This does not cover every storage class or read. |
| **`IntelLLVM` (`ifx`) / `Intel`** | `-O0 -g -traceback -check all,nouninit -fpe0 -ftrapuv` | Bounds, shape, arg_temp_created checks, floating-point invalid/div-by-zero/overflow (`-fpe0`), and stack uninitialized-variable NaN poisoning (`-ftrapuv`). *(Omit `,nouninit` only on `ifx` versions where `-check uninit` does not trigger OpenMP runtime false positives.)* |

With `templates/TestingAndMPI.cmake`, configure with `-DENABLE_FORTRAN_CHECKS=ON` and call `instrument_target(<target>)` on every Fortran library and native Fortran test target that needs the checks. Verify the flags on the production sources under test.

---

When Python or C++ owns the main program, a Fortran main-program flag may
not enable traps in the calling thread. To verify traps, set halting mode
explicitly in a dedicated test process with `ieee_set_halting_mode` where
supported. Bounds and FPE checks do not replace memory instrumentation.

## 2. Native Fortran Unit & MPI Testing (`pFUnit` vs. `fckit`/`funit`)

Match the framework already integrated in the repository's `spack-stack` / CMake environment:

### Option A: `pFUnit` (Standard NASA/NOAA Fortran + MPI Unit Framework)

Use `.pf` preprocessor files registered via `add_pfunit_ctest` so `CTest` tracks failures and MPI rank counts cleanly:

```cmake
find_package(PFUNIT REQUIRED)
enable_testing()

# Serial pFUnit suite
add_pfunit_ctest(microphysics_serial_tests
  TEST_SOURCES test_sedimentation.pf
  LINK_LIBRARIES ufs_physics_lib
  LABELS "unit;fortran"
)

# MPI parallel pFUnit suite (sets PROCESSORS 3 automatically when MAX_PES 3 is used)
add_pfunit_ctest(halo_fortran_mpi_tests
  TEST_SOURCES test_halo_update_mpi.pf
  LINK_LIBRARIES fv3_dyn_lib
  MAX_PES 3
  LABELS "mpi;fortran"
)
```

Inside `.pf` files, test **column conservation and physical bounds**, never bare `==` on reals:

```fortran
@test
subroutine test_rain_sedimentation_conserves_column_mass()
  use funit
  use mp_sedimentation_mod, only: sediment_step
  use, intrinsic :: iso_fortran_env, only: wp => real64
  implicit none

  integer, parameter :: nz = 40
  real(wp) :: qr(nz), dz(nz), rho(nz), precip_sfc
  real(wp) :: mass_before, mass_after, q_scale, tol
  integer :: k

  do k = 1, nz
    dz(k)  = 50.0_wp + 10.0_wp * real(k, wp)
    rho(k) = 1.2_wp * exp(-real(k - 1, wp) / 25.0_wp)
    qr(k)  = 1.0e-5_wp * exp(-((real(k - 20, wp)) / 5.0_wp)**2)
  end do
  precip_sfc = 0.0_wp

  mass_before = sum(rho * qr * dz)
  call sediment_step(nz=nz, dt=60.0_wp, rho=rho, dz=dz, qr=qr, precip_mass=precip_sfc)
  mass_after  = sum(rho * qr * dz) + precip_sfc

  ! 1. Non-negativity invariant across all vertical levels (even trace moisture 1e-5 kg/kg)
  @assertTrue(all(qr >= 0.0_wp), message="Negative rain mixing ratio produced")

  ! 2. Scale-preserving discrete column mass conservation (do NOT clamp q_scale to 1.0)
  q_scale = max(mass_before, tiny(1.0_wp))
  tol = 32.0_wp * sqrt(real(nz, wp)) * epsilon(1.0_wp) * q_scale
  @assertEqual(mass_before, mass_after, tolerance=tol)
end subroutine
```

### Option B: JEDI / ECMWF `fckit` (`funit`) with `ecbuild`

In JEDI repositories (`oops`, `soca`, `fv3-jedi`, `mpas-jedi`), check for `#include "fckit/funit.h"` (`.F90` files using `TESTSUITE`, `TEST`, `FCTEST_CHECK_CLOSE`) registered via `ecbuild_add_test(... LINKER_LANGUAGE Fortran)`. Follow `ecbuild_add_test` conventions rather than adding an external `pFUnit` dependency if `fckit` is already linked.

---

## 3. High-Leverage Differential PBT: `iso_c_binding` + Python `ctypes` + `Hypothesis`

Fortran lacks a native shrinking property-based testing engine like `Hypothesis`. When modernizing, refactoring, or porting Fortran physics/dynamics kernels (for example, CCPP schemes or Fortran-to-C++/PyTorch translations), add a **thin test-only `bind(C)` adapter** compiled into a shared library (`add_library(physics_c_shim SHARED ...)` with `-fcheck=all -ffpe-trap=invalid,zero,overflow -finit-real=snan`) and fuzz it from `pytest` + `Hypothesis`.

### Step 1: Thin Test-Only Fortran `iso_c_binding` Shim (`tests/shim_physics_c.F90`)

```fortran
module shim_physics_c_mod
  use, intrinsic :: iso_c_binding, only: c_int, c_double
  use my_physics_mod, only: compute_moist_enthalpy_col
  implicit none
contains
  subroutine c_compute_moist_enthalpy(ncol, nlev, t_k, q_v, h_out) &
      bind(C, name="c_compute_moist_enthalpy")
    integer(c_int), value, intent(in) :: ncol, nlev
    real(c_double), intent(in)        :: t_k(ncol, nlev)
    real(c_double), intent(in)        :: q_v(ncol, nlev)
    real(c_double), intent(out)       :: h_out(ncol, nlev)

    call compute_moist_enthalpy_col(ncol, nlev, t_k, q_v, h_out)
  end subroutine c_compute_moist_enthalpy
end module shim_physics_c_mod
```

### Step 2: Python `ctypes` + `Hypothesis` Differential & Column-Independence Suite

Critical Fortran-Python interop rules:

1. **Column-major layout (`order="F"`):** Multi-dimensional Fortran arrays `(ncol, nlev)` expect `np.asfortranarray(..., dtype=np.float64)`. Passing C-contiguous 2D arrays transposes indices silently.
2. **Cross-column independence metamorphic test:** In 1D column physics parameterizations `(ncol, nlev)`, permuting input columns `P` must permute output columns identically (`f(x[P, :]) == f(x)[P, :]` bit-for-bit). Any discrepancy exposes horizontal state leakage (such as an unsaved module variable or OpenMP race condition).

```python
import ctypes
from pathlib import Path
import numpy as np
import pytest
from hypothesis import given, strategies as st
from hypothesis.extra import numpy as hnp

SHIM_PATH = Path(__file__).parent / "libphysics_c_shim.so"
lib = ctypes.CDLL(str(SHIM_PATH)) if SHIM_PATH.exists() else None
pytestmark = pytest.mark.skipif(lib is None, reason="libphysics_c_shim.so not built")

if lib is not None:
    _ptr_f64 = np.ctypeslib.ndpointer(dtype=np.float64, ndim=2, flags="F_CONTIGUOUS")
    lib.c_compute_moist_enthalpy.argtypes = [
        ctypes.c_int, ctypes.c_int, _ptr_f64, _ptr_f64, _ptr_f64
    ]
    lib.c_compute_moist_enthalpy.restype = None


def call_fortran(t_k: np.ndarray, q_v: np.ndarray) -> np.ndarray:
    t_f = np.asfortranarray(t_k, dtype=np.float64)
    q_f = np.asfortranarray(q_v, dtype=np.float64)
    out = np.empty_like(t_f, order="F")
    ncol, nlev = t_f.shape
    lib.c_compute_moist_enthalpy(ncol, nlev, t_f, q_f, out)
    return out


@st.composite
def atmospheric_columns(draw: st.DrawFn):
    ncol = draw(st.integers(min_value=1, max_value=17))
    nlev = draw(st.integers(min_value=1, max_value=60))
    t_k = draw(hnp.arrays(np.float64, (ncol, nlev), elements=st.floats(180.0, 330.0)))
    # Sample moisture across trace stratospheric (1e-7) to tropical boundary layer (3e-2)
    log_q = draw(hnp.arrays(np.float64, (ncol, nlev), elements=st.floats(-7.0, -1.5)))
    q_v = np.power(10.0, log_q)
    perm = draw(st.permutations(range(ncol)))
    return t_k, q_v, perm


@given(data=atmospheric_columns())
def test_fortran_column_permutation_invariance_and_oracle(data, num_oracle):
    t_k, q_v, perm = data
    actual = call_fortran(t_k, q_v)

    # 1. Metamorphic cross-column isolation (bit-for-bit identical under column permutation)
    permuted_out = call_fortran(t_k[perm, :], q_v[perm, :])
    np.testing.assert_array_equal(permuted_out, actual[perm, :])

    # 2. Differential check against reference Python specification
    expected = (1004.6 * (1.0 - q_v) + 1846.0 * q_v) * t_k
    num_oracle.assert_allclose_scaled(actual, expected, n_ops=4)
```
