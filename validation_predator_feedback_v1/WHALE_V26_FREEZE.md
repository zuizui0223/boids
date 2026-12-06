# v26: Observed prey index and feeding occurrence across four source whales

Frozen 2026-12-06 (Asia/Tokyo), after inspecting source documentation and admission
counts but before fitting any v26 model or reading a v26 held-out score. The
published paper and source schema informed this specification. This is a new
predictive reanalysis of an existing experiment/field study, not independent
confirmation of the original feature hypotheses or preregistration before data
collection. The completed pike v25 and earlier analyses remain fixed.

## Ecological question and exact measurement

Among the observable source dives, does the maximum camera-observed prey index
within a dive add information about whether that dive contains at least one
feeding lunge, beyond the whale's maximum dive depth, when the entire focal whale
is excluded from training?

The prey is **krill**, not schooling fish. Depth is the **whale's realized maximum
dive depth**, not independently measured prey-layer depth. Maximum IPD is an
image-based prey-object index during the same dive, not absolute prey biomass or
a verified pre-feeding exposure. Feeding may alter camera orientation, observation
duration and the encountered prey field. The resulting task is contemporaneous
classification of observed dives, not prediction of a future feeding decision,
an accessibility effect of prey depth, or a causal prey-density intervention.

## Source and admission

Original source: Akiyama et al. (2019), PLOS ONE 14:e0211138,
[paper](https://doi.org/10.1371/journal.pone.0211138), CC BY.
[Original S1 XLSX](https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0211138.s003&type=supplementary).
Reuse the already acquired original bytes; do not redownload or modify them.

- File: `whale_v26_source/akiyama2019_s003.xlsx`, 29,832 bytes.
- SHA256: `4067333e9e3a4844bfae1f4dc33740e1a3760731c82a749af116c287b66d6e4f`.
- Worksheet `Table3`; headers are at physical row 3. Keep every nonempty row
  beneath that header; exclude only rows entirely blank in the six source fields.
- Preserve the original worksheet row number as a traceability key. It is not an
  original timestamp, dive ID or sequence position, and must not be used as time.
- 578 source dive records: WhB13=127, WhB14=187, WhC14=252, WhE14=12.
- Feeding outcome `Y = (Number of lunge per dive > 0)`; 251 positive and 327 zero
  records. Per-whale positive counts: 17, 93, 137, 4 in the order above.
- All frozen numeric fields are finite; dive depth is positive (range 3.75–35 m),
  IPD nonnegative (range 0–2.88364), and lunge counts are nonnegative integers.
  Stop on a violation; do not drop individual rows to obtain a fit.
- Preserve all repeated rows. The six-field table has 16 repeated-value patterns,
  64 records belonging to those patterns, and 48 additional copies beyond their
  first occurrence. The previous audit's "48 repeated rows" refers to additional
  copies. Without original event identifiers, exact equality does not establish
  duplicate dives. No deduplication or outcome-conditioned exclusions.
- Preserve the supplied 3.75 m minimum despite the article's 4 m operational
  description; do not add a post hoc depth threshold.

Do not use feeding duration as a predictor of feeding occurrence. Do not use S2
energy-intake quantities, which are constructed using prey IPD. Do not include
the other-animal flag: its source/article counts differ and it is not a verified
antecedent social exposure. No join to pike, NPPSD or unmatched prey data.

## Fixed models

Let `d = log1p(maximum dive depth in m)` and `p = log1p(maximum IPD in its supplied
index units)`. Fit ridge logistic regressions with an unpenalized intercept.

| Model | Predictor terms |
|---|---|
| U | Training-whale-weighted feeding prevalence; no fitted coefficients |
| D | d |
| P | p |
| DP | d and p, additive |

Primary contrast: **D log loss minus DP log loss**, positive when observed prey
index adds information beyond realized dive depth. Secondary contrast: **P minus
DP**, incremental information from realized dive depth beyond the prey index.
U and P are context benchmarks. No interaction, nonlinear-term search, extra
threshold, alternative transformation or favorable-whale subset after scoring.

## Withholding, weighting and fitting

Use four leave-one-whale-out folds, withholding every record of each whale. In
each training fold, a record from training whale j has weight `1/(3*n_j)`.
Standardization uses training-whale-weighted means and population SD only; a
zero-variance predictor has scale 1 and is recorded. No held-out label or
distribution summary enters scaling, prevalence or fitted parameters.

Minimize weighted mean log loss plus `lambda/2 * sum(beta**2)`. The intercept is
unpenalized. Primary lambda=0.01; fixed sensitivities lambda=0.001 and 0.1. Report
all, without choosing a penalty from held-out performance. Reuse the separately
reviewed analytic-gradient logistic objective, scaler and convergence routine
from `pike_v25.py` without re-executing any pike analysis; record its SHA256 as a
dependency of this new analysis.

L-BFGS-B uses zero initial parameters, `maxiter=10000`, `maxls=50`, `gtol=1e-9`,
`ftol=1e-13`. Require success, finite parameters/objective/gradient and maximum
absolute gradient <=1e-6. Set OPENBLAS_NUM_THREADS, OMP_NUM_THREADS and
MKL_NUM_THREADS to 1 for fitting. Stop on failure, without dropping a whale or
relaxing the specification after seeing results.

## Scores and retained outputs

Primary score is mean held-out log loss within each whale, averaged equally
across the four whales. Also report dive-weighted means and Brier scores, clearly
labelled. Preserve every whale's signed gain, the equal-whale mean, minimum and
maximum whale gain, and number positive. With four source whales, report **no
population confidence interval or p-value gate**. Do not bootstrap the hundreds
of dive rows as if they were independent animals.

Save probabilities, outcome and original worksheet row for every held-out dive,
model and penalty; per-whale scores; every fold's training IDs, coefficients,
scalers and convergence diagnostics; all source/code/protocol hashes; complete
source admission and software versions. Any descriptive fitted coefficients are
model parameters, not physical-unit causal effects.

## Interpretation boundaries

Only four source whales at one Icelandic bay, during selected shallow dives with
usable imagery, are represented. Temporal ordering and independent dive IDs are
absent. Complete observation duration is unavailable, and dive records within a
whale can be autocorrelated. Whole-whale withholding does not identify temporal
prediction, a new habitat, or a new species. A positive primary contrast supports
only added contemporaneous prey-observation information on this support. A
negative contrast does not establish absence of prey effects. Neither sign
establishes optimal foraging, a fish-school mechanism, facilitation, a tide/light
effect, or a macroecological law.
