"""Template: pybind11 / nanobind C++ Extension Differential Oracle Suite.

Exercises:
1. Differential equivalence against a float64 NumPy reference oracle across both
   order-unity and trace physical scales (1e-10 to 1e3) without clamping q_scale.
2. Buffer layouts: C-contiguous, Fortran-contiguous, non-unit strided views
   (arr[::2, ::3]), read-only buffers, and zero-sized axes.
3. Input immutability via read-only view without mutating caller arrays in place.
4. Discrete periodic conservation scaled as O(N * eps * q_scale * dx * dy).
"""

from __future__ import annotations

from hypothesis import example, given, strategies as st
from hypothesis.extra import numpy as hnp
import numpy as np
import pytest

# A required extension that cannot import must fail the test job.
import my_cpp_ext


def reference_laplacian_periodic_2d(
    u: np.ndarray, dx: float, dy: float
) -> np.ndarray:
    """Pure NumPy float64 reference oracle for 5-point periodic 2D Laplacian."""
    u64 = np.asarray(u, dtype=np.float64)
    if u64.size == 0:
        return np.empty_like(u64, dtype=np.float64)
    d2x = (np.roll(u64, -1, axis=0) - 2.0 * u64 + np.roll(u64, 1, axis=0)) / (
        dx * dx
    )
    d2y = (np.roll(u64, -1, axis=1) - 2.0 * u64 + np.roll(u64, 1, axis=1)) / (
        dy * dy
    )
    return d2x + d2y


@st.composite
def strided_2d_field_and_spacings(draw: st.DrawFn) -> tuple[np.ndarray, float, float]:
    """Constructively generate valid 2D fields across layouts and trace scales."""
    nx = draw(st.integers(min_value=3, max_value=17))
    ny = draw(st.integers(min_value=3, max_value=17))
    layout = draw(st.sampled_from(["c_contig", "f_contig", "strided_2x3"]))
    scale_exp = draw(st.integers(min_value=-10, max_value=3))
    amp = 10.0**scale_exp

    stride_x, stride_y = (2, 3) if layout == "strided_2x3" else (1, 1)
    unit_vals = draw(
        hnp.arrays(
            dtype=np.float64,
            shape=(nx * stride_x, ny * stride_y),
            elements=st.floats(
                min_value=-1.0,
                max_value=1.0,
                allow_nan=False,
                allow_infinity=False,
                allow_subnormal=False,
            ),
        )
    )
    base = unit_vals * amp

    if layout == "f_contig":
        view = np.asfortranarray(base)
    elif layout == "strided_2x3":
        view = base[::stride_x, ::stride_y]
    else:
        view = np.ascontiguousarray(base)

    spacing_st = st.floats(
        min_value=1e-2, max_value=10.0, allow_nan=False, allow_infinity=False
    )
    dx = draw(spacing_st)
    dy = draw(spacing_st)
    return view, dx, dy


@pytest.mark.parametrize(
    "shape",
    [(0, 4), (4, 0), (0, 0), (3, 3), (3, 7)],
    ids=["zero_rows", "zero_cols", "empty_2d", "min_periodic_3x3", "prime_3x7"],
)
def test_deterministic_boundary_shapes(shape: tuple[int, int]) -> None:
    """Layer 1: Deterministic boundary shapes and constant-field zero anchor."""
    u = np.full(shape, 1.0e-8, dtype=np.float64)
    u_ro = u.view()
    u_ro.flags.writeable = False
    actual = my_cpp_ext.laplacian_periodic_2d(u_ro, 0.5, 0.25)
    assert actual.shape == shape
    assert actual.dtype == np.float64
    if u.size > 0:
        eps = float(np.finfo(np.float64).eps)
        q_scale = 1.0e-8 / (0.25**2)
        np.testing.assert_allclose(actual, 0.0, atol=16.0 * eps * q_scale)


@given(payload=strided_2d_field_and_spacings())
@example(payload=(np.zeros((3, 3), dtype=np.float64), 1.0, 1.0))
@example(payload=(np.full((3, 5), 1.0e-9, dtype=np.float64), 0.5, 0.5))
def test_cpp_kernel_matches_numpy_oracle_and_conserves(
    payload: tuple[np.ndarray, float, float],
) -> None:
    """Layer 2: Differential equivalence, const-buffer safety, and conservation."""
    u, dx, dy = payload
    snapshot = u.copy()
    u_ro = u.view()
    u_ro.flags.writeable = False

    expected = reference_laplacian_periodic_2d(snapshot, dx, dy)
    actual = my_cpp_ext.laplacian_periodic_2d(u_ro, dx, dy)

    np.testing.assert_array_equal(u_ro, snapshot)
    assert actual.shape == snapshot.shape
    assert actual.dtype == np.float64

    eps = float(np.finfo(np.float64).eps)
    tiny = float(np.finfo(np.float64).tiny)
    max_u = float(np.max(np.abs(snapshot))) if snapshot.size else 0.0
    raw_scale = max_u / (min(dx, dy) ** 2)
    q_scale = raw_scale if raw_scale > 0.0 else tiny
    atol = 32.0 * eps * q_scale
    np.testing.assert_allclose(actual, expected, rtol=32.0 * eps, atol=atol, equal_nan=False)

    integral_atol = 32.0 * max(1, snapshot.size) * eps * q_scale * dx * dy
    assert abs(float(np.sum(actual)) * dx * dy) <= integral_atol


def test_trace_mode_has_expected_discrete_eigenvalue() -> None:
    """Independent Fourier-mode anchor that rejects an identically zero kernel."""
    n = 8
    dx = 0.5
    mode = 1.0e-10 * np.sin(2.0 * np.pi * np.arange(n) / n)
    u = np.repeat(mode[:, None], 5, axis=1)
    eigenvalue = -4.0 * np.sin(np.pi / n) ** 2 / dx**2
    actual = my_cpp_ext.laplacian_periodic_2d(u, dx, 0.25)
    assert actual.shape == u.shape
    np.testing.assert_allclose(
        actual, eigenvalue * u, atol=1.0e-23, rtol=1.0e-13, equal_nan=False,
        err_msg="trace-mode eigenvalue mismatch",
    )
