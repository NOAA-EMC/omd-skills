# Python Testing Reference (`pytest` + `Hypothesis`)

## 1. `conftest.py` Profiles and Determinism Setup

Register explicit `Hypothesis` profiles in `tests/conftest.py` (see `templates/conftest_scientific.py` for a drop-in scientific template) so inner-loop TDD and CI remain fast and deterministic while deep bug-hunting runs remain one flag away (`pytest --hypothesis-profile=deep`):

```python
import os
from hypothesis import Verbosity, settings

settings.register_profile(
    "ci",
    max_examples=100,
    derandomize=True,
    deadline=500,  # ms per example; set None only around slow external I/O
    suppress_health_check=[],  # Never suppress filter_too_much; fix the generator
)

settings.register_profile(
    "deep",
    max_examples=1000,
    derandomize=False,
    deadline=None,
    verbosity=Verbosity.normal,
    suppress_health_check=[],
)

settings.load_profile(os.getenv("HYPOTHESIS_PROFILE", "ci"))
```

## 2. Structural `pytest` Rules

- **Boundary Tables with Explicit IDs:** Pair every property test with deterministic anchor cases using `@pytest.mark.parametrize(..., ids=[...])` so edge regressions fail with clear names in CI output.
- **Specific Exception Contracts:** Always match both exception type and diagnostic substring:

```python
with pytest.raises(ValueError, match=r"grid spacing dx must be strictly positive"):
    solve_step(u, dx=-0.5)
```

- **Filesystem and Global State Isolation:** Always use `tmp_path` (never hardcoded `/tmp/...` or working-directory writes) and `monkeypatch` for environment variables.
- **Floating-Point and Array Assertions (NumPy 1.x & 2.x Safe):**
  - Scalars / dicts / lists: `assert result == pytest.approx(expected, rel=1e-12, abs=1e-14 * q_scale)`
  - NumPy / xarray / array-like: assert `actual.shape == expected.shape` and `actual.dtype == expected.dtype` explicitly before `np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-14 * q_scale)` (note: `strict=True` in `assert_allclose` requires `numpy>=2.0` and raises `TypeError` in `numpy 1.24-1.26` Spack stacks).
  - Never clamp `q_scale` to `max(1.0, ...)` when testing trace quantities ($q \ll 1.0$).
- **Async and Concurrency:** Use `pytest-asyncio` events/queues or deterministic fake clocks instead of `asyncio.sleep()` / `time.sleep()`.

## 3. High-Leverage `Hypothesis` Patterns

### Pin Shrunk Counterexamples Safely

Whenever `Hypothesis` shrinks a failing input (Bucket C defect or subtle boundary), pin it permanently above `@given(...)` using `@example(...)`. Avoid mutating objects passed by `@example(...)` in place (for example, create a view `u_ro = u.view(); u_ro.flags.writeable = False` rather than mutating `u.flags.writeable` directly on a shared example array):

```python
@given(items=st.lists(st.integers(min_value=-10_000, max_value=10_000)))
@example(items=[0, -1, 0])
def test_partition_preserves_multiset(items):
    left, right = stable_partition_non_negative(items)
    assert all(x >= 0 for x in left)
    assert all(x < 0 for x in right)
    assert sorted(left + right) == sorted(items)
```

### Stateful / Rule-Based Testing (`RuleBasedStateMachine`)

For caches, cycling workflow state managers, ring buffers, observation stores, or file-backed indices where bugs only appear after multi-step operation sequences, use `RuleBasedStateMachine` against a simple Python `dict`/`list` model oracle:

```python
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule


class RingBufferComparison(RuleBasedStateMachine):
    def __init__(self):
        super().__init__()
        self.sut = BoundedRingBuffer(capacity=4)
        self.model = []

    @rule(val=st.integers())
    def push(self, val):
        self.sut.push(val)
        self.model = (self.model + [val])[-4:]

    @rule()
    def pop(self):
        if not self.model:
            assert self.sut.pop() is None
        else:
            expected = self.model.pop(0)
            assert self.sut.pop() == expected

    @invariant()
    def size_matches_model(self):
        assert len(self.sut) == len(self.model)


TestRingBuffer = RingBufferComparison.TestCase
```

## 4. Verification CLI Gates

1. **Fast Inner-Loop Run:**

```bash
pytest tests/test_target.py -k "test_name" -q --tb=short
```

2. **Anti-Vacuity and Generator Health Check:**

```bash
pytest tests/test_target.py --hypothesis-show-statistics
```

   *Pass Criteria:* Investigate high discard rates or `filter_too_much` and rewrite heavily filtered strategies constructively (`st.builds` / `@st.composite`), never silenced via `suppress_health_check=[HealthCheck.filter_too_much]`.

3. **Branch Coverage Gap Loop:**

```bash
pytest tests/test_target.py --cov=my_pkg.target --cov-branch --cov-report=term-missing
```

   Inspect missing line/branch numbers (`142->145`) to see if your generator never produced the condition triggering that branch (for example, equal keys, empty tail chunks, or dry-cell clamping), and enrich the generator strategy accordingly.
