# Figure caption

**Figure. Prey observations and feeding within dives in four humpback whales.**
The analysis uses 578 source dive records, including 251 dives with at least one
feeding lunge, from Akiyama et al. (2019). All records from the focal whale were
withheld during each of four validation folds. Scores were averaged over dives
within each whale and then equally across whales. **(A)** Held-out mean log loss
at the prespecified primary ridge penalty, λ = 0.01. U uses training-whale-weighted
feeding prevalence; D uses log1p of realized maximum whale depth; P uses
log1p of the maximum camera-observed prey index within the same dive; and
DP includes both predictors additively. Equal-whale losses are 0.70510507,
0.36289921, 0.43495207 and 0.35959512 nats per dive for U, D, P and DP, respectively;
lower values indicate better classification.

**(B)** Added information from the prey index beyond realized whale depth, measured
as D minus DP log loss. Every held-out whale is shown at all three fixed penalties;
labels give its number of source dives. The shaded bottom row shows the
equal-whale mean, not an additional observation. At λ = 0.01 the mean gain is
**+0.00330409 nats per dive**, positive in three of four whales. Mean gains at
λ = 0.001 and 0.1 are **−0.00116924** and **+0.03567313**, respectively. The small
primary increment changes sign across the specified penalties and therefore does
not establish a robust added prey-index signal under this specification. The
larger D−DP contrast at λ = 0.1 does not rescue the primary comparison: absolute
DP loss is worse at that penalty (0.384965 versus 0.359595 at λ = 0.01). A larger
contrast can reflect differential shrinkage of the compared models rather than
better absolute classification. P alone performs better than U in panel A, so
the conditional incremental result must not be interpreted as absence of prey
information or of a biological prey effect.

**(C)** Added information from realized whale depth beyond the prey index, measured
as P minus DP log loss. The primary mean gain is **+0.07535695 nats per dive**,
positive in all four whales. All four gains remain positive at both sensitivity
penalties; equal-whale means are **+0.07239133** at λ = 0.001 and **+0.07855017** at
λ = 0.1. Panels B and C share their horizontal scale. Positive values favor the
added predictor; marker shape and color identify the penalty, with filled circles
denoting the primary setting. No uncertainty intervals or p-values are displayed
or inferred from these four source whales.

These are contemporaneous associations among observed dives at one Icelandic bay.
The prey is krill, depth is the whale's realized depth rather than an independent
measurement of prey-layer depth, and the image-based maximum prey index is neither
absolute biomass nor a verified pre-feeding exposure. Visibility, camera
orientation, observation duration and feeding itself can affect the recorded
index. The result does not demonstrate future feeding prediction, causal prey
accessibility, a fish-school mechanism or macroecological generality. All original
records, including repeated-value rows, are retained.

**Source attribution:** Akiyama et al. (2019), *PLOS ONE* 14:e0211138,
[DOI 10.1371/journal.pone.0211138](https://doi.org/10.1371/journal.pone.0211138),
[original S1 workbook](https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0211138.s003&type=supplementary),
published under CC BY. This figure is a new predictive reanalysis of that source;
it is not an independent data replication of the published study.

## Rendering and provenance

The figure reads only `whale_v26_summary.json` and `whale_v26_whale_scores.csv`.
The rendering script validates their complete support and arithmetic agreement;
it does not load the original workbook, estimate models or resample data.

- Figure files: `whale_v26_overview.png`, `whale_v26_overview.pdf`,
  `whale_v26_overview.svg`.
- Renderer: [plot_whale_v26.py](../plot_whale_v26.py).
- Frozen analysis: [WHALE_V26_FREEZE.md](../WHALE_V26_FREEZE.md).
- Source eligibility: [V26_SOURCE_ELIGIBILITY_UPDATE.md](../V26_SOURCE_ELIGIBILITY_UPDATE.md).
- Original S1 SHA256:
  `4067333e9e3a4844bfae1f4dc33740e1a3760731c82a749af116c287b66d6e4f`.

From the repository root, render the saved results with:

```bash
python validation_predator_feedback_v1/plot_whale_v26.py \
  validation_predator_feedback_v1/whale_v26_results
```
