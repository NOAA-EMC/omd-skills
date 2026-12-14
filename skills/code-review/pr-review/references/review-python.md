# Python review

**Types and interfaces**

- Public functions annotated; `mypy`/Pylance clean on changed files; validation performed at I/O boundaries (files, CLI, network) rather than deep in the logic
- No mutable default arguments (`def f(x, acc=[])`); use `None` plus `if acc is None`
- Dataclasses/`NamedTuple`/`attrs` instead of loosely-keyed dicts passed across modules
- No `except:` or `except Exception: pass`; catch the narrow type and `raise ... from exc` with context; no `assert` for validation that must run under `-O`

**Resources and imports**

- Files, sockets, HDF5/NetCDF handles, and temp dirs opened via `with`/context managers; no reliance on GC timing
- No `import *`, no heavy work or network calls at import time, no circular imports papered over with function-level imports unless documented

**Numerics (NumPy/xarray and friends)**

- Vectorized operations, not Python loops over array elements; dtype and precision explicit (`np.float64` vs `float32`); no silent integer overflow or truncation on assignment
- View-vs-copy discipline: `out=` or explicit `.copy()` when mutating shared arrays; broadcasting shapes asserted rather than assumed
- Randomness seeded and recorded; `==` on floats replaced by `math.isclose`/`np.testing.assert_allclose`; unit conversions and physical constants centralized, not inline

**Security**

- No `eval`/`exec`; no `pickle.loads` or unsafe `torch.load` on untrusted data; `yaml.safe_load` not `yaml.load`; `shell=False` with argument lists for `subprocess`
- Secrets from environment or a credentials service, never literals; paths from user input normalized and confined (`pathlib` plus a base-directory check)

#### Examples

```python
# ❌ BAD: mutable default, unsafe YAML, bare except, unmanaged file, swallowed failure
def load_profiles(paths, results=[]):
    for p in paths:
        f = open(p)
        try:
            results.append(np.array(yaml.load(f)))
        except:
            print("failed")
    return results


# ✅ GOOD: typed, safe loader, context manager, explicit errors
def load_profiles(
    paths: Sequence[Path], *, dtype: np.dtype = np.float64
) -> list[np.ndarray]:
    profiles: list[np.ndarray] = []
    for path in paths:
        try:
            with path.open() as fh:
                raw = yaml.safe_load(fh)
        except OSError as exc:
            raise ProfileReadError(str(path)) from exc
        if raw is None:
            raise ValueError(f"{path}: empty or invalid YAML document")
        profiles.append(np.asarray(raw, dtype=dtype))
    return profiles
```

```python
# ❌ BAD: nested Python loops over array elements
def scale(arr, factor):
    for i in range(arr.shape[0]):
        for j in range(arr.shape[1]):
            arr[i, j] = arr[i, j] * factor
    return arr


# ✅ GOOD: vectorized, no in-place surprise on a caller's view
def scale(arr: np.ndarray, factor: float) -> np.ndarray:
    return arr * factor
```

## Python tests

- pytest with fixtures, `@pytest.mark.parametrize` for tables of cases, `tmp_path` for files, and `monkeypatch`/`unittest.mock` only at I/O boundaries
- Scientific code uses `numpy.testing.assert_allclose` with explicit `rtol`/`atol`, shape/dtype assertions, and seeded RNG (`np.random.default_rng(seed)`); property-based tests with Hypothesis for numerical invariants
- Coverage with `pytest-cov` and a `--cov-fail-under` gate; static gates with `ruff`/`flake8` and `mypy`/Pylance on changed modules
- The suite runs across the project's supported version matrix (tox/nox); no test may depend on a developer's local environment, notebook state, or network
- Doctests are acceptable only for documented public API examples and must run in CI (`--doctest-modules`)
