"""Drop-in tests/conftest.py for scientific Python, ESM, and Hypothesis suites.

Provides:
1. Deterministic 'ci', exploratory 'deep', and verbose 'debug' Hypothesis profiles
   without suppressing HealthCheck.filter_too_much.
2. Reproducible NumPy Generator fixture (`rng`).
3. Scale-preserving floating-point, discrete conservation, rectangular/square
   adjoint dot-product, and tangent-linear Taylor convergence verifiers.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
import os

from hypothesis import Verbosity, settings
import numpy as np
import pytest

settings.register_profile(
    "ci",
    max_examples=100,
    derandomize=True,
    deadline=None,
    suppress_health_check=[],
)

settings.register_profile(
    "deep",
    max_examples=1000,
    derandomize=False,
    deadline=None,
    verbosity=Verbosity.normal,
    suppress_health_check=[],
)

settings.register_profile(
    "debug",
    max_examples=50,
    derandomize=False,
    deadline=None,
    verbosity=Verbosity.verbose,
    suppress_health_check=[],
)

settings.load_profile(os.getenv("HYPOTHESIS_PROFILE", "ci"))


def _roundoff_epsilon(*values: np.ndarray | np.generic) -> float:
    """Use the coarsest floating-point precision in the calculation."""
    return float(
        max(
            (
                np.finfo(value.dtype).eps
                for value in values
                if np.issubdtype(value.dtype, np.inexact)
            ),
            default=np.finfo(np.float64).eps,
        )
    )


@dataclass(frozen=True)
class NumericalOracle:
    """Scale-preserving floating-point, conservation, adjoint, and TLM verifier."""

    safety_factor: float = 16.0

    def assert_allclose_scaled(
        self,
        actual: np.ndarray | float,
        expected: np.ndarray | float,
        *,
        q_scale: float | None = None,
        n_ops: int = 1,
        rtol: float | None = None,
        dtype: np.dtype | type | None = None,
        check_shape: bool = True,
    ) -> None:
        """Assert |actual - expected| <= atol + rtol * |expected|.

        Preserves true physical scales << 1.0 (e.g., stratospheric specific humidity
        ~1e-6 kg/kg, trace aerosols ~1e-10) instead of clamping `q_scale` to 1.0.
        """
        arr_a = np.asarray(actual)
        arr_e = np.asarray(expected)
        if check_shape:
            assert arr_a.shape == arr_e.shape, (
                f"Shape mismatch: actual {arr_a.shape} != expected {arr_e.shape}"
            )

        assert np.all(np.isfinite(arr_a)), "Nonfinite values in actual result"
        assert np.all(np.isfinite(arr_e)), "Nonfinite values in reference result"
        if dtype is None:
            dtype = arr_a.dtype if np.issubdtype(arr_a.dtype, np.inexact) else np.float64
        resolved_dtype = np.dtype(dtype)
        eps = float(np.finfo(resolved_dtype).eps)
        tiny = float(np.finfo(resolved_dtype).tiny)

        if q_scale is None:
            max_mag = max(
                float(np.max(np.abs(arr_a))) if arr_a.size else 0.0,
                float(np.max(np.abs(arr_e))) if arr_e.size else 0.0,
            )
            q_scale = max_mag if max_mag > 0.0 else tiny
        elif not np.isfinite(q_scale) or q_scale < 0.0:
            raise ValueError(f"q_scale must be non-negative, got {q_scale}")

        accum = float(np.sqrt(max(1, n_ops)))
        if rtol is None:
            rtol = self.safety_factor * accum * eps

        atol = self.safety_factor * accum * eps * q_scale
        np.testing.assert_allclose(arr_a, arr_e, rtol=rtol, atol=atol, equal_nan=False)

    def assert_conserved(
        self,
        q_before: np.ndarray,
        q_after: np.ndarray,
        *,
        weights: np.ndarray | float = 1.0,
        worst_case_linear: bool = False,
    ) -> None:
        """Verify discrete conservation: sum(q_after * w) == sum(q_before * w)."""
        qb = np.asarray(q_before)
        qa = np.asarray(q_after)
        assert qb.shape == qa.shape, (
            f"Conservation shape mismatch: before {qb.shape} != after {qa.shape}"
        )

        assert np.all(np.isfinite(qb)) and np.all(np.isfinite(qa)), (
            "Nonfinite values in conservation fields"
        )
        assert np.all(np.isfinite(weights)), "Nonfinite conservation weights"

        with np.errstate(over="ignore", invalid="ignore"):
            weighted_before = qb * weights
            weighted_after = qa * weights
            assert np.all(np.isfinite(weighted_before)) and np.all(
                np.isfinite(weighted_after)
            ), "Nonfinite weighted conservation fields"

            total_before = np.sum(weighted_before)
            total_after = np.sum(weighted_after)
            q_scale = max(
                np.sum(np.abs(weighted_before)),
                np.sum(np.abs(weighted_after)),
            )
            eps = _roundoff_epsilon(qb, qa, weighted_before, weighted_after)
            n_terms = max(1, weighted_before.size)
            accum_factor = n_terms if worst_case_linear else 1
            atol = self.safety_factor * accum_factor * eps * q_scale
            drift = abs(total_after - total_before)

        assert np.all(np.isfinite([total_before, total_after, q_scale, atol, drift])), (
            "Nonfinite conservation total, drift, or tolerance"
        )
        assert drift <= atol, (
            f"Conservation violated: before={total_before:.16e}, "
            f"after={total_after:.16e}, |drift|={drift:.3e} > atol={atol:.3e} "
            f"(L1_scale={q_scale:.3e}, N={n_terms})"
        )

    def assert_adjoint_identity(
        self,
        tlm_fn: Callable[[np.ndarray], np.ndarray],
        adj_fn: Callable[[np.ndarray], np.ndarray],
        dx: np.ndarray,
        dy: np.ndarray,
    ) -> None:
        """Verify <M dx, dy> == <dx, M^T dy> for square or rectangular operators."""
        dx_arr = np.asarray(dx)
        dy_arr = np.asarray(dy)
        m_dx = np.asarray(tlm_fn(dx_arr))
        mt_dy = np.asarray(adj_fn(dy_arr))

        assert m_dx.shape == dy_arr.shape, (
            f"TLM shape {m_dx.shape} != dual dy shape {dy_arr.shape}"
        )
        assert mt_dy.shape == dx_arr.shape, (
            f"Adjoint shape {mt_dy.shape} != primal dx shape {dx_arr.shape}"
        )

        lhs = np.vdot(m_dx.ravel(), dy_arr.ravel())
        rhs = np.vdot(dx_arr.ravel(), mt_dy.ravel())

        eps = _roundoff_epsilon(dx_arr, dy_arr, m_dx, mt_dy, lhs, rhs)

        n_terms = max(dx_arr.size, dy_arr.size, 1)
        cauchy_scale = max(
            float(np.linalg.norm(m_dx.ravel()) * np.linalg.norm(dy_arr.ravel())),
            float(np.linalg.norm(dx_arr.ravel()) * np.linalg.norm(mt_dy.ravel())),
        )
        atol = self.safety_factor * float(np.sqrt(n_terms)) * eps * cauchy_scale
        drift = abs(lhs - rhs)
        assert np.all(np.isfinite([lhs, rhs, drift, atol])), (
            "Nonfinite adjoint dot product, difference, or tolerance"
        )

        assert drift <= atol, (
            f"Adjoint dot-product identity failed: <M dx, dy>={lhs:.16e}, "
            f"<dx, M^T dy>={rhs:.16e}, |diff|={drift:.3e} > atol={atol:.3e}"
        )

    def assert_tangent_linear_taylor(
        self,
        nl_fn: Callable[[np.ndarray], np.ndarray],
        tlm_fn: Callable[[np.ndarray], np.ndarray],
        x0: np.ndarray,
        dx: np.ndarray,
        *,
        alphas: Sequence[float] = (1e-1, 5e-2, 2.5e-2, 1.25e-2, 6.25e-3),
        min_order: float = 1.8,
    ) -> None:
        """Verify TLM M(x0) against nonlinear NL(x) via O(alpha^2) Taylor decay."""
        if (len(alphas) < 3 or any(not np.isfinite(a) or a <= 0 for a in alphas)
                or any(a <= b for a, b in zip(alphas[:-1], alphas[1:], strict=True))):
            raise ValueError("Provide at least 3 finite, positive, strictly decreasing step sizes.")

        x0_arr = np.asarray(x0, dtype=np.float64)
        dx_arr = np.asarray(dx, dtype=np.float64)
        y0 = np.asarray(nl_fn(x0_arr), dtype=np.float64)
        m_dx = np.asarray(tlm_fn(dx_arr), dtype=np.float64)
        assert y0.shape == m_dx.shape, (
            f"Nonlinear shape {y0.shape} != TLM shape {m_dx.shape}"
        )

        eps = float(np.finfo(np.float64).eps)
        tiny = float(np.finfo(np.float64).tiny)
        base_norm = max(float(np.linalg.norm(y0.ravel())), tiny)
        roundoff_floor = 128.0 * np.sqrt(max(1, y0.size)) * eps * base_norm

        remainders: list[tuple[float, float]] = []
        for alpha in alphas:
            y_pert = np.asarray(nl_fn(x0_arr + alpha * dx_arr), dtype=np.float64)
            assert y_pert.shape == y0.shape, "Perturbed nonlinear output shape changed"
            rem = float(np.linalg.norm((y_pert - y0 - alpha * m_dx).ravel()))
            assert np.isfinite(rem), "TLM Taylor remainder is nonfinite"
            remainders.append((float(alpha), rem))

        above_floor = [(a, r) for a, r in remainders if r > roundoff_floor]
        assert len(above_floor) >= 2, (
            "Taylor order is inconclusive: choose a nonlinear case and step sizes "
            "with at least two remainders above roundoff. For a linear case, test "
            "the exact linear relation separately."
        )

        orders: list[float] = []
        for (a1, r1), (a2, r2) in zip(
            above_floor[:-1], above_floor[1:], strict=True
        ):
            step_ratio = a1 / a2
            if step_ratio <= 1.0:
                raise ValueError(
                    f"alphas must be strictly decreasing, got {a1} -> {a2}"
                )
            orders.append(float(np.log(r1 / r2) / np.log(step_ratio)))

        median_order = float(np.median(orders))
        assert median_order >= min_order, (
            f"TLM Taylor remainder failed O(alpha^2) decay: "
            f"median order={median_order:.3f} < {min_order:.2f}; "
            f"remainders={remainders}, orders={orders}"
        )


@pytest.fixture
def num_oracle() -> NumericalOracle:
    """Provide scale-preserving numerical, conservation, adjoint, and TLM helpers."""
    return NumericalOracle()


@pytest.fixture
def rng() -> np.random.Generator:
    """Provide a deterministic NumPy PCG64 generator for repeatable anchor tests."""
    return np.random.default_rng(seed=20260101)
