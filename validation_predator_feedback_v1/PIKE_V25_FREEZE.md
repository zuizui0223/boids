# Pike–shiner target choice and conditional capture: v25 freeze

Frozen on 2026-12-06, before any v25 fitted model or out-of-pike score.
This is a new predictive reanalysis of a published, hypothesis-informed dataset,
not preregistration before data collection or independent confirmation of the
paper's feature selection.

## Question and source

Does the configuration of schooling prey add transferable information about
which fish is targeted, after representing its geometry relative to the predator
and its distance rank among the available fish? Separately, among already
targeted fish, does pre-strike acceleration improve prediction of capture, and
does the same configuration block add information beyond that?

Source: Jolles and Sosna, Mendeley Data, version 1,
https://doi.org/10.17632/bszk9ztryp.1 (CC BY 4.0).
Paper: Jolles et al. (2022), https://doi.org/10.7554/eLife.76344.
The exact six advertised source files were acquired and checked against their
published byte counts and SHA256 hashes by source run 47644834175, code commit
d83750de95605be8e96bef48258b54d0b1aad0b7. The source archive SHA256 is
e8bed6e1c922477c3b41c59a623e84efaae307e44a439cefa925484a7297df54.
The main CSV, final_movedat.csv, has SHA256
c4a63140e9b8634ede916bb2ec94f524e90b5ef15fa78b151d2b5225b4107e66.
The README calls its corresponding section final_attackdata.csv; the landing
page names final_movedat.csv. Column correspondence establishes this alias.

## Admission and denominator, checked without fitting

- Attack key: (batch, trial, attempt). Row key adds id. Do not treat id as a
  globally persistent shiner identity.
- Full file: 5,201 rows, including 125 PIKE and 125 cnt rows; 125 attacks,
  68 trials, 13 pikes, exactly one target per attack, 88 captures overall.
- Primary risk sets are the publisher's preyfocused == 1 rows: 4,487 candidate
  fish, 117 attacks, 67 trials, 13 pikes, exactly one target per risk set.
  Target-only capture subset: 83 captures and 34 escapes.
- Keep entire supplied main-school risk sets, 16–41 candidates. Six risk sets
  contain 41 candidates despite nominal initial group size 40. This unresolved
  source discrepancy is disclosed; no fish are invented or selectively dropped.
- Exclude PIKE/cnt and all eight attacks outside the main school by the published
  admission flag. Do not use predatorfocused: its 8-by-15 cm strike zone was
  defined using all attacks and would be an outcome-informed eligibility filter.
- All frozen features are finite in the admitted rows. If later code finds a
  violation, stop and document it; never remove individual alternatives silently.
- success and target_* summaries repeat across candidate rows. Capture uses
  exactly the target == 1 row from each admitted attack, never all fish rows.

## Frozen models and transformations

Primary outcome is one chosen target within each observed main-school attack.
Use a conditional softmax over the complete risk set, with no common intercept.
Let d = log(1 + relpike_dis), a = relpike_angle_abs / 180,
o = relpike_orient_abs / 180. Distance rank r is (average_rank - 1)/(n - 1)
computed within the complete admitted risk set; nearest fish have the lowest r.

| Model | Fixed features |
|---|---|
| U | Equal probability 1/n for all candidates; no fitted coefficients |
| C | LDOD_log, misalign/90, relcent_dis_rscale |
| G | d, r, a, a squared, o, d multiplied by a |
| GC | All G and C features |

C represents local free area, local orientation disagreement within the supplied
10 cm neighborhood, and published centre-to-edge rank. LDOD_log is already
logged. Do not substitute misalign_6nb: its supplied units are inconsistent with
the README's degree label. No feature selection, learned strike-zone filter,
alternative radius search, or post-score nonlinear terms are allowed.
G is a predator-relative geometry baseline, not a baseline free of information
about other fish: its distance rank uses the competing alternatives. GC minus G
therefore tests this particular additional C block, not all collective effects.
Group-wide constants (polarization, group size, exposure, batch, pike intercept)
cancel within a choice set and are not added as standalone choice predictors.

Secondary capture outcome is success (1 = captured), conditional on being the
selected target in a main-school attack. Use ridge logistic regression:

| Model | Fixed features |
|---|---|
| U | Training-pike-weighted capture prevalence |
| G | d, a, o |
| GA | G plus log(1 + target_maxaccel_bef) |
| GAC | GA plus the same three C features |

The pre-strike acceleration field is nonnegative and documented for the preceding
0.5 s. Exclude pike_maxaccel, pike_maxspeed, target_maxaccel, target_maxspeed,
pike_relspeed100ms, success-derived features, and all other post-strike summaries.
In particular the README describes pike_maxaccel as throughout the attack, even
though the paper describes a pre-strike analysis window. Do not resolve this
inconsistency by assuming it is prospective. Smoothed coordinates use a 0.1 s
filter of incompletely documented causality, so all claims concern retrospective
attack-aligned discrimination, not a deployed early-warning forecast.

## Cross-validation, fitting, scores

Leave one entire pike out: 13 folds, with all of its trials/attacks held out.
The estimand weights pikes equally and attacks equally within pike. For training,
attack weight is 1/(number of training pikes * attacks of that training pike).
Candidate rows do not multiply an attack's likelihood weight.

Construct all raw terms, including the interaction, before centring. Choice
features are centred within each risk set (label-free), then divided by
training-only weighted RMS variation. Each training attack contributes equal
candidate mass, and pikes retain equal total mass. Test risk sets can be centred
and ranked using their observed alternatives, but no test target labels or test
distribution statistics enter fitted scaling or coefficients. Capture uses
training-only pike-weighted means and standard deviations. A zero-variance
feature gets scale 1 and remains recorded.

Minimize weighted mean negative log likelihood + lambda/2 times the squared
coefficient norm. The capture intercept is unpenalized. Primary lambda = 0.01;
fixed sensitivity values = 0.001 and 0.1. Report all three without choosing the
best test score. Use deterministic analytic-gradient optimization, no nested
feature search. Stop on nonconvergence or materially nonzero gradient.

Primary contrast: G loss minus GC loss (positive = added configuration helps).
Primary score: each pike's mean held-out attack log loss, then mean across pikes.
Secondary capture contrasts: G minus GA and GA minus GAC, scored identically.
Report uniform and C-only choice benchmarks for context. Also report attack-
weighted loss, choice top-one accuracy (fractional credit for exact ties), and
capture Brier score. Do not replace the log-loss estimand with a more favorable
accuracy metric after viewing results.

Report all 13 paired pike-level gains, the positive-pike count, and a fixed-seed
20,000-resample percentile interval from resampling these 13 pike scores. This
interval is descriptive stability conditional on the fitted cross-validation
predictions, not a formal population confidence interval: folds share training
data and the feature hypotheses were informed by this same published dataset.
No p-value gate or arbitrary minimum borrowed from the unrelated NPPSD analysis.
Preserve per-attack losses, held-out candidate probabilities for primary lambda,
fold coefficients/scalers/convergence, source hashes, and every sensitivity.

## Limits on ecological interpretation

Attack occurrence is conditioned on: nonattacking pike/trials are absent.
The analysis cannot estimate attack hazard, overall mortality, dilution with
school size, or a macroecological effect of prey abundance. Initial group size is
approximately fixed; use supplied candidate counts only as choice denominators.
Shiners were reused across exposures and may occur under different pikes; holding
out pikes does not establish independent prey replication. Pike and batch are
partly confounded. The 13 predators and one shallow-arena system do not establish
generalization to a new species, habitat, batch, or attack strategy. Source
preprocessing and 10 cm neighborhood choice were done on the published data.
Prediction gains do not identify causal effects of changing alignment or spacing.
If GC fails to improve G, that means this fixed feature block added no supported
transferable value under this specification; it does not show configuration has
no biological role. Target choice and conditional escape must remain separate.
