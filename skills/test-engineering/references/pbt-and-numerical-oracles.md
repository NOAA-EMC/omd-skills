# Property-Based Testing, Numerical Tolerances, and Differential Oracles

## 1. Algebraic and Scientific Property Catalog (Ranked Strongest to Weakest)

Always select the highest-ranked property supported by the target code. Avoid weak "no-exception" properties unless testing untrusted parser boundaries under memory/UB/FPE sanitizers.

1. **Roundtrip / Exact or Approximate Inverse**
   - *Form:* `decode(encode(x)) == x` or `inverse_transform(forward_transform(x)) ≈ x`.
   - *Targets:* Codecs, checkpoint/restart I/O (NetCDF/HDF5/Zarr/BUFR/GRIB2/binary), map/grid coordinate projections, FFT/spectral transforms, variable transforms.

2. **Differential / Reference Oracle**
   - *Form:* `f_optimized(x) ≈ f_reference(x)`.
   - *Targets:* Vectorized SIMD/GPU/C++/Fortran kernels vs. clear scalar or high-precision (`float64`/NumPy/SciPy/PyTorch) reference implementations; parallel $P$-rank or $T$-thread OpenMP runs vs. 1-rank/1-thread serial baseline.

3. **Adjoint and Tangent-Linear Identities (Data Assimilation / Gradients)**
   - *Form:*
     - *Adjoint dot-product identity:* $\langle \mathbf{M} \delta x, \delta y \rangle \approx \langle \delta x, \mathbf{M}^T \delta y \rangle$ to machine precision ($O(\sqrt{N} \epsilon \|\mathbf{M}\delta x\| \|\delta y\|)$) for random primal perturbations $\delta x \in \mathbb{R}^{N_x}$ and dual vectors $\delta y \in \mathbb{R}^{N_y}$ (including rectangular observation operators $\mathbf{H}$ where $N_x \neq N_y$).
     - *Tangent-linear Taylor remainder convergence:* Define second-order remainder $R(\alpha) = \|\mathcal{M}(x_0 + \alpha \delta x) - \mathcal{M}(x_0) - \alpha \mathbf{M}(x_0)\delta x\|$. Across halving steps $\alpha_k = \alpha_0 / 2^k$ above the roundoff floor, verify quadratic decay $\log_2(R(\alpha_k) / R(\alpha_{k+1})) \approx 2.0 \pm 0.2$.

4. **Metamorphic and Equivariance Relations**
   - *Form:* Transforming input $x \to T(x)$ induces a known transformation on output $f(T(x)) = G(f(x))$.
   - *Targets:*
     - *Scaling/Units:* Scaling input amplitudes or physical dimensions scales linear operators proportionally.
     - *Permutation/Translation:* Shifting periodic grid indices shifts output fields identically; permuting independent columns, observations, or ensemble members permutes outputs identically (proving zero cross-column memory bleed in physics parameterizations).
     - *Sign/Parity:* Odd/even symmetry ($f(-x) = -f(x)$ or $f(-x) = f(x)$) for symmetric stencils and fluxes.

5. **Idempotence and Algebraic Laws**
   - *Form:* `f(f(x)) == f(x)` (clamping, boundary/mask enforcement, mesh/config normalization), associativity/commutativity of custom reductions, linearity $f(ax + by) \approx a f(x) + b f(y)$.

6. **Structural and Physical Conservation Invariants**
   - *Form:* Output satisfies strict postconditions across all valid inputs.
   - *Targets:* Discrete mass/energy/tracer conservation ($\sum \Delta q_i \Delta V_i \approx 0$ across closed flux boundaries), non-negativity of tracer mixing ratios/probabilities ($q_i \ge 0$, $\sum p_i \approx 1$), monotonicity/TVD bounds ($\min(u^n) \le u^{n+1}_i \le \max(u^n)$), covariance matrix symmetry and positive-semidefiniteness.

---

## 2. Constructive Generator Soundness and Coverage Refinement

- **Mine Caller Constraints First:** Internal scientific and systems routines rarely defend against `NaN`, `Inf`, denormals near `DBL_MAX` (which overflow when squared), negative pressures/densities, non-monotonic vertical levels, or mismatched buffer lengths. Inspect call sites to bound realistic physical and structural domains before generating inputs.
- **Include Trace-Magnitude Regimes:** Sample log-uniformly across realistic physical orders of magnitude (for example, specific humidity from $10^{-7}$ to $3 \times 10^{-2}\text{ kg/kg}$) rather than only uniform $[-100, 100]$, which under-samples near-zero regimes.
- **Construct, Do Not Filter:**
  - *Bad:* Generate arbitrary matrices and filter `assume(is_positive_definite(B))` or `assume(np.all(np.diff(plevs) > 0))`. Rejection rates approach 100%.
  - *Good:* Build $B = L L^T + \lambda I$ with $\lambda > 0$, build strictly monotonic pressure/depth coordinates via `np.cumsum(positive_deltas)`, or build normalized mass fractions by dividing positive draws by their sum.
- **Coverage-Guided Generator Evolution:** After running branch coverage (`--cov-branch` or `llvm-cov`/`gcov`), inspect missed branches (for example, dry-cell fallbacks where depth $h < h_{\text{min}}$, polar/dateline wraparound indices, or ice-phase microphysics thresholds $T < 273.15\text{ K}$). Add targeted sub-strategies via `st.one_of(...)` or `fuzztest::OneOf(...)` so those regimes are sampled systematically.

---

## 3. Floating-Point and Conservation Tolerance Discipline

Never use bare `==` on floating-point calculations (except exact bit-identical serialization, masking, or local-stencil MPI checks), and never pick arbitrary tolerances like `1e-3` without mathematical justification.

### Combined Relative + Scale-Preserving Absolute Tolerance

Compare scalar or array quantities $a, b$ using:

$$|a - b| \le \text{atol} + \text{rtol} \cdot \max(|a|, |b|)$$

- **Never clamp physical `Q_scale` to `1.0`:** Earth system variables frequently have magnitudes $Q_{\text{scale}} \ll 1.0$ (stratospheric moisture $10^{-6}\text{ kg/kg}$, trace aerosols $10^{-10}$, tendencies $10^{-9}\text{ s}^{-1}$, vorticity $10^{-5}\text{ s}^{-1}$). Writing `q_scale = max(1.0, max_abs)` inflates `atol` by $10^5$ to $10^{10}$, letting a broken zero-output kernel pass. Always use the true physical magnitude $Q_{\text{scale}} = \max(|a|, |b|)$ (falling back to `finfo(dtype).tiny` only when comparing identically zero states, or pass an explicit physical scale $Q_{\text{scale}}$ of the cancelling terms when testing analytical zero residuals like periodic net flux).
- **`atol` Scaling with Operation Count:**
  - `atol = c * sqrt(N_ops) * eps * Q_scale` (uncorrelated rounding across $N_{\text{ops}}$ operations)
  - `atol = c * N_ops * eps * Q_scale` (worst-case deterministic summation / telescoping flux cancellation / reordered MPI reduction tree), where $\epsilon_{\text{float64}} \approx 2.22 \times 10^{-16}$ and $\epsilon_{\text{float32}} \approx 1.19 \times 10^{-7}$.
- **Recommended Baseline Starting Points (adjust for condition number $\kappa$):**

| Precision and Operation Class | `rtol` | `atol` (scaled by true physical magnitude $Q_{\text{scale}}$) |
| :--- | :--- | :--- |
| `float64` direct algebraic / small stencil | `1e-13` to `1e-12` | `1e-14 * Q_scale` |
| `float64` reductions, adjoint dot products, FFTs, dense solves | `1e-11` to `1e-9` ($\propto \kappa \epsilon$) | `16 * sqrt(N) * eps64 * Q_scale` |
| `float32` direct kernels / SIMD vs scalar | `1e-6` to `1e-5` | `16 * eps32 * Q_scale` |
| `float32` large reductions / iterative solvers | `1e-4` | `16 * sqrt(N) * eps32 * Q_scale` |
| Discretization / TLM Taylor convergence ($h \to h/2$) | Observed order $p = \log_2(E_h / E_{h/2}) \approx p_{\text{expected}} \pm 0.2$ | N/A |

### MPI Reduction Non-Associativity

Floating-point addition is not associative: $(a + b) + c \neq a + (b + c)$. Comparing a 1-rank global sum against an `MPI_Allreduce(..., MPI_SUM, ...)` across $P$ ranks differs by $O(N \epsilon Q_{\text{cell}})$ unless reproducible compensated/tree summation is used. Test decomposition invariance with two distinct assertions:

- **Pointwise interior field equality:** Purely local stencil updates (and column-independent physics) that do not perform global reductions must match 1-rank vs. $P$-rank **bit-for-bit** (`atol=0, rtol=0`) after halo exchange. Any difference across MPI rank counts indicates a halo indexing, corner exchange, or uninitialized ghost-cell bug.
- **Global conserved integral tolerance:** Global sums across ranks should match within `atol = 16 * sqrt(N_global) * eps * sum_abs_weighted_field` as an illustrative scale. Derive the bound from the actual summation algorithm, conditioning, and project tolerance.

---

## 4. `pybind11` / `nanobind` / Fortran `iso_c_binding` Differential Oracle Pattern

When C++ or Fortran numerical kernels are exposed to Python via `pybind11`, `nanobind`, `ctypes`, or `f2py`, driving sanitized compiled code from Python `Hypothesis` provides maximum bug-finding leverage per line of test code:

1. **Compile both library and wrapper with sanitizers** (`-fsanitize=address,undefined -fno-omit-frame-pointer -g -O1`, plus `-fcheck=all -ffpe-trap=invalid,zero,overflow` for Fortran) and launch `pytest` through `scripts/run_sanitized_pytest.sh`.
2. **Test memory-layout and stride traps** that compiled-only unit tests frequently miss:
   - Non-contiguous slices (`arr[::2, ::3]`)
   - Transposed / Fortran-contiguous column-major views (`np.asfortranarray(arr)` - critical when bridging C++/Fortran/NumPy)
   - Zero-size dimensions (`shape=(0, 8)`) and single-element arrays (`shape=(1, 1)`)
   - Read-only buffers (`u_ro = u.view(); u_ro.flags.writeable = False`) to verify `const` / `intent(in)` buffer safety without mutating Hypothesis-owned example arrays
3. See `templates/test_pybind_differential.py` (C++) and `references/fortran-pfunit-interop.md` (Fortran `bind(C)`) for complete patterns.
