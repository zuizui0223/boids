# Figure. Target identification and conditional capture across held-out pikes

Predictive reanalysis of the published northern pike–golden shiner dataset
(Jolles et al., 2022, eLife 11:e76344; data DOI 10.17632/bszk9ztryp.1,
CC BY 4.0). The publisher-defined main-school subset contained 4,487 candidate
rows in 117 observed attacks across 67 trials and 13 pikes. Each attack contained
exactly one target; among those targets, 83 were captured and 34 escaped. Every
trial of the evaluated pike was excluded from model fitting and scaling.

**(A)** Equal-pike mean held-out target-choice log loss at the frozen primary
penalty, λ = 0.01. Labels below the bars give secondary top-one accuracy, with
fractional credit for tied maxima. U assigns uniform probability over the complete
attack risk set; C contains local free area, local orientation disagreement and
ranked centre-to-edge position; G contains predator-relative distance, relative
position and orientation, fixed nonlinear terms and distance rank among the
available fish; GC combines G and C. The higher secondary accuracy of GC does not
replace the prespecified log-loss comparison.

**(B)** Conditional-capture log loss for the same 117 selected targets. U uses
training-pike-weighted capture prevalence. Here G contains predator-relative
distance, angle and orientation; GA adds the target's documented pre-strike
acceleration summary, and GAC further adds the three configuration descriptors.
Choice G and capture G have the different, prespecified feature sets described
above. Smaller log loss is better in both panels, but the two endpoints have
different outcome spaces and their absolute losses should not be compared as a
single skill scale.

**(C)** Paired per-pike mean log-loss gains at λ = 0.01. Small points show all 13
held-out pikes (vertical offsets aid visibility); diamonds show their equally
weighted mean. Whiskers give descriptive 2.5th–97.5th percentiles from 20,000
resamples of the 13 saved pike-level gains (seed 20261206). Positive values favor
the model with the added block. The primary choice G−GC gain was +0.00960
[−0.03161, +0.05023], positive for 7/13 pikes. Capture G−GA was +0.02056
[−0.04550, +0.07757], positive for 10/13; GA−GAC was −0.03297
[−0.05794, −0.01199], positive for 3/13.

**(D)** All three prespecified penalties, λ = 0.001, 0.01 and 0.1, using the same
paired pike-index bootstrap draws. Neither the primary added-configuration choice
gain nor the secondary acceleration capture gain has an interval wholly above
zero at any penalty. Added configuration decreases conditional-capture predictive
performance at all three penalties. This is a statement about the fitted
prediction models, not evidence that configuration reduces survival.

Each pike has equal weight, with attacks weighted equally within pike. The
bootstrap intervals describe stability conditional on the saved cross-validation
predictions and are not formal population confidence intervals: folds share
training observations, and the published dataset informed the feature
hypotheses. Geometry is aligned to the observed attack and can reflect the
predator's realized approach; preprocessing causality is incompletely documented.
These are retrospective discrimination results within one experimental system,
not prospective early-warning forecasts or independent confirmation of causal
effects. G already contains collective information through distance rank, and
conditioning on geometry may condition on a pathway through which school
organization affects targeting.

The figure is rendered exclusively from `pike_v25_summary.json` by
`../plot_pike_v25.py`; generating the figure does not refit a model.
