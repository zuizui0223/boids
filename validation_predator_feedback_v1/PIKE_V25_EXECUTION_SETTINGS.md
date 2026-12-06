# Pike v25 numerical execution settings

Recorded on 2026-12-06 (Asia/Tokyo), before fitting any v25 biological model or
viewing a held-out biological score. This document fills numerical implementation
details left unspecified in `PIKE_V25_FREEZE.md`; it does not change that protocol's
sample, variables, estimands, comparisons, penalties, or interpretation limits.

## Deterministic optimization

- Analytic-gradient L-BFGS-B minimization, with all parameters initialized to zero.
- Run the biological fit with `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, and
  `MKL_NUM_THREADS=1` to keep numerical linear algebra single threaded.
- `maxiter=10000`, `maxls=50`, `gtol=1e-9`, `ftol=1e-13`.
- Accept a fit only if the optimizer reports success, all objective/parameter/
  gradient values are finite, and the maximum absolute component of the full
  objective gradient is at most `1e-6`.
- Stop on any failed fit. Do not silently retain a nonconverged solution, change
  these tolerances after viewing scores, or discard that predator or attack.
- The capture intercept is unpenalized; all feature coefficients receive the
  frozen `lambda / 2 * sum(beta ** 2)` penalty. Choice has no shared intercept.

## Descriptive bootstrap

- NumPy `default_rng(20261206)` generates one 20,000-by-13 array of uniformly
  sampled pike indices with replacement, after sorting pike labels numerically.
- Reuse exactly those index draws for every paired contrast and all three frozen
  penalties (`0.001`, primary `0.01`, `0.1`). Report the 2.5th and 97.5th
  percentiles using NumPy's default linear quantile interpolation.
- Resample paired pike mean losses, not candidate rows or individual attacks.
  These intervals describe stability of the saved cross-validation predictions;
  shared training data and hypothesis-informed features preclude treating them
  as formal population confidence intervals.

## Implementation verification and provenance

Before fitting the biological data, check analytic gradients against numerical
derivatives and test weighting, risk-set normalization, label-free preprocessing,
training-only scalers, and single-target capture denominators on synthetic data.
Biological source admission can be checked without fitting.

Execution environment available at this freeze: Python 3.12.16, NumPy 2.3.5,
SciPy 1.17.0, pandas 2.2.3. Record actual versions and source/code SHA256 digests in
the result receipt. Matplotlib 3.10.8 is available for result-only figures.

The source README spells its acceleration entry `target_maxsaccel_bef` and labels
it `m/s`; the supplied CSV field is `target_maxaccel_bef`. The documented window
is the 0.5 seconds preceding the attack. Use the exact frozen CSV field and
`log1p` transform, disclose this source annotation discrepancy, and do not assign
a physical-unit interpretation to its fitted coefficient. No variables from
after the strike enter these models.
