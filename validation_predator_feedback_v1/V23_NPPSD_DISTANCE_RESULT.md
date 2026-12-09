# v23: spatial scale of NPPSD marine-mammal / bird co-detection

Completed 2026-12-06. **The frozen broad-distance directional prediction is not supported.** Both main grids have 292 survey IDs, so the main comparison was evaluated with sufficient support for the predeclared minimum count. The 10–50 km bird-detection contrast and its paired increase over the same-segment contrast do not meet the directional criteria. This is not evidence of ecological equivalence, absence of local facilitation, or a causal distance response.

The short-distance comparison produces positive paired estimates but contains only four survey IDs. It remains an under-supported exploratory observation.

## 1. Execution and provenance

Protocol: [frozen v23 plan](NPPSD_DISTANCE_V23_FREEZE.md), commit `782f49fea65b73c56dcc27e8dcd745cabdd2c0bc`. Successful [run 47642662704](https://github.com/zuizui0223/boids/actions/runs/47642662704), job `146060341961`, executed commit `cbe62b8756720ad4951932a07ef84ade340cc61b`. GitHub reports success; the embedded numerical regression passed.

The original run `47641604617` failed before producing v23 results. An empty weighted aggregation returned an integer buffer that rejected division. The [execution repair](V23_EXECUTION_REPAIR.md) allocates a floating buffer and retains the exact matched support requested by the freeze. It changes no admission, distance/time bin, lag choice, outcome, weight, bootstrap seed or decision rule. Original failure, fix and successful execution are retained in the [machine-readable receipt](nppsd_distance_v23_receipt.json).

Source data are [USGS NPPSD v4.1, May 2023](https://doi.org/10.5066/F7WQ01T3) and the pinned [EltonTraits bird file](https://api.figshare.com/v2/file/download/5631081). The three original NPPSD tables passed exact row-count and SHA256 replay checks. Admission reproduced v21 exactly: **415,896 surveyed locations, 801 survey IDs, 23,908 qualifying mammal-positive locations, 164,248 eligible bird-positive locations and 55 observed eligible bird species**. The full source tables are larger; these are the defined analytical admissions.

## 2. What was compared

An anchor is a surveyed segment with a recorded representative position and time. M+ means at least one qualifying valid, ON-transect, water mammal record; M0 means no qualifying record, not confirmed mammal absence. Bird detection means at least one member of the fixed source-trait-admitted fish-eating bird panel was recorded.

Within the same survey ID, date, 1-degree grid cell, log2 area bin, flying-bird method, location method and sea state, each anchor needs at least two other segment IDs in both **(1,10] km** and **(10,50] km** within a common one-hour absolute-lag bin. The earliest supported bin among (0,1], (1,2], (2,3] and (3,4] hours is selected from geometry. Equal timestamps and zero distances are excluded. At least two M+ and two M0 anchors are then required in the same context and selected lag.

For every scale, the contrast is the mean bird outcome at/around M+ anchors minus that at/around M0 anchors. A neighbor outcome is the mean detection indicator over surveyed neighbor segments. Anchors are equal-weighted within arms, matched strata within surveys, then survey IDs. **Self, near, far and their paired differences use exactly the same anchors within each main grid.** “Far minus self” is a difference between these two M+–M0 contrasts.

The positive joint criterion requires both far and far-minus-self to have at least 20 survey IDs, at least two-thirds positive survey means, and a positive lower endpoint of the 10,000-resample survey bootstrap interval, in both grids. It is an exploratory descriptive criterion, not a calibrated population hypothesis test. Shifting boundaries by 0.5 degrees is sensitivity analysis of overlapping source records.

## 3. Matched support

| Grid / panel | Survey IDs | Matched strata | Anchors | M+ | M0 | Distinct dates |
|---|---:|---:|---:|---:|---:|---:|
| Original: Main | 292 | 1405 | 23,473 | 4,830 | 18,643 | 1062 |
| Original: M0-only neighbors | 260 | 1083 | 18,301 | 3,250 | 15,051 | 861 |
| Original: Short-distance | 4 | 12 | 168 | 32 | 136 | 12 |
| Shifted: Main | 292 | 1414 | 23,534 | 4,949 | 18,585 | 1079 |
| Shifted: M0-only neighbors | 250 | 1080 | 18,021 | 3,273 | 14,748 | 864 |
| Shifted: Short-distance | 4 | 13 | 163 | 31 | 132 | 12 |

Original and shifted main panels share **271 survey IDs out of a union of 313**. Equal counts of 292 do not mean identical support or independent replication. The original main anchors are **5.64% of admitted locations**; matching and sampling geometry impose substantial selection. The main result therefore describes the qualifying sampled contexts.

## 4. Main bird-detection result

All values below are **percentage points**, with descriptive 95% survey-ID bootstrap percentile intervals. A contrast of +1 means one percentage-point higher mean recorded detection among the compared sampled segments, not a 1% increase in population abundance.

| Contrast | Original grid | Shifted grid |
|---|---:|---:|
| Same segment | +1.097 [-0.897, +3.062] | -0.250 [-2.236, +1.699] |
| Neighbors at 1–10 km | +1.000 [+0.013, +1.975] | +0.392 [-0.653, +1.415] |
| Neighbors at 10–50 km | -0.047 [-1.131, +1.077] | +0.413 [-0.837, +1.687] |
| Near minus self | -0.097 [-2.394, +2.232] | +0.643 [-1.625, +2.956] |
| Far minus self | -1.144 [-3.669, +1.411] | +0.663 [-1.773, +3.185] |
| Far minus near | -1.047 [-2.628, +0.590] | +0.020 [-1.755, +1.819] |

**Primary joint criterion: false.** Far is positive in only 124/292 original-grid and 120/292 shifted-grid survey contrasts; far-minus-self is positive in 105/292 and 117/292. All four corresponding intervals include zero. The main panel meets the minimum survey count but fails the direction/interval criteria.

The original-grid near estimate has a narrowly positive interval, but only 146/292 survey means are positive (50%), and the shifted interval includes zero, with 131/292 positive. It should be reported as a weak, grid-sensitive descriptive association, not a robust near-distance result. No negative directional criterion passes either; the results do not establish a monotonic decline, repulsion, or absence of any association.

![Main bird-detection contrasts](v23_distance_bird.png)

[Vector PDF](v23_distance_bird.pdf). The figure contains only the main common-anchor panel.

## 5. M0-only neighbor sensitivity

Neighbors are restricted to M0 segments on the original main anchors and already-selected lag. Anchors lacking two M0 neighbors in both bands are removed, and the arms are rematched. The reduced support is shown above. There is no lag reselection, and this is not a causal adjustment.

| Bird contrast, percentage points | Original grid | Shifted grid |
|---|---:|---:|
| Same segment | +0.965 [-1.568, +3.443] | -0.545 [-2.920, +1.809] |
| Neighbors at 1–10 km | +1.990 [+0.641, +3.360] | +1.064 [-0.239, +2.340] |
| Neighbors at 10–50 km | +0.269 [-1.291, +1.713] | +0.496 [-0.991, +2.051] |
| Far minus self | -0.696 [-3.481, +2.028] | +1.041 [-1.417, +3.675] |

The far and far-minus-self criteria remain unsupported. The positive original-grid near interval is not sufficient for the directional criterion, and the shifted near interval includes zero. This sensitivity has its own smaller support, so its point estimates cannot be treated as changes on identical anchors relative to the main panel.

## 6. Short-distance panel: positive summaries, inadequate survey support

This separate panel uses (0,1] km neighbors with positive recorded time differences no greater than one hour. It has **4 survey IDs**, below the frozen requirement of 20, in each grid.

| Bird contrast, percentage points | Original grid | Shifted grid |
|---|---:|---:|
| Same segment on short-panel support | -2.689 [-7.292, +0.317] | -1.975 [-5.152, +0.317] |
| Neighbors within 1 km | +6.013 [-0.365, +15.266] | +6.074 [-0.303, +15.266] |
| Short minus self | +8.702 [+1.049, +16.354] | +8.050 [+1.049, +15.108] |

The paired means are **+8.70 and +8.05 percentage points**, with positive bootstrap intervals and three positive survey means plus one zero. These intervals come from resampling only four IDs and do not overcome the support limit. The short outcome alone has three positive and one negative survey means.

For transparency, all four IDs and original-grid paired values are:

| Survey ID | Anchors | Short minus self, percentage points |
|---|---:|---:|
| 2016-7-Vector | 55 | +2.098 |
| Morgan_2007 | 44 | 0.000 |
| Morgan_2010 | 58 | +13.264 |
| Nov08Herring | 11 | +19.444 |

These are descriptive audit values, not post hoc selected taxa or new confirmatory tests. Survey IDs are weighted equally despite different anchor counts. The same four IDs occur in the shifted panel. The short and main panels use different samples; their effect sizes cannot establish a distance-decay curve.

## 7. Secondary metrics

All positive and negative directional gates for the prespecified secondary metrics are false. This does **not** mean every interval contains zero or every point estimate is zero.

The log-density outcome is the segment-level `log1p(N / sample_area)`, averaged over sampled neighbors and matched units. It is not a pooled density or a directly interpretable percentage abundance change.

| Log-density contrast (original scale) | Original grid | Shifted grid |
|---|---:|---:|
| Main: self | +0.02193 [-0.03427, +0.07623] | +0.00745 [-0.04717, +0.06226] |
| Main: near | +0.00257 [-0.02471, +0.02865] | +0.01690 [-0.00657, +0.03984] |
| Main: far | -0.00971 [-0.03772, +0.01802] | +0.00341 [-0.02739, +0.03400] |
| Main: far minus self | -0.03164 [-0.09766, +0.03710] | -0.00404 [-0.07214, +0.06320] |
| M0-only neighbors: near | +0.03968 [+0.00487, +0.07482] | +0.05073 [+0.01712, +0.08574] |

The M0-only near log-density intervals are positive in both grids, but positive survey fractions are 151/260 and 146/250, below two-thirds. This is a secondary descriptive pattern, not support for the primary broad-distance prediction.

The source-coded “surface,” “underwater,” and their difference are retained without trait recoding. They do not measure actual diving capacity or observed hunting mode. Some individual secondary intervals exclude zero, including a negative shifted M0-only far-minus-self source-stratum contrast; none passes its directional gate. Complete signed estimates, intervals, positive/negative/zero counts and all gates are retained in the receipt and full artifact.

## 8. Sampling and interpretation limits

The original-grid main panel has median directed neighbor-link geometry of **6.00 km / 17 minutes** for near and **15.03 km / 45 minutes** for far. The shifted values are approximately 6.00 km / 17 minutes and 15.01 km / 45 minutes. A nominal 10–50 km band is not equally sampled across that span. Matching lag bins does not equalize exact elapsed times, before/after direction, neighborhood overlap or coverage. The spatial contrast cannot isolate a causal distance effect.

The first-hour bin accounts for 22,823/23,473 (97.23%) original main anchors and 22,934/23,534 (97.45%) shifted main anchors. Both short panels have median neighbor distance about 0.8 km and median lag five minutes.

Timestamp/geometry audits are descriptive:

| Audit | All admitted locations | Original main | Shifted main |
|---|---:|---:|---:|
| Exactly noon timestamps | 154,253 | 31 | 34 |
| Rows in repeated survey/date/coordinate/timestamp groups | 92 | 4 | 2 |
| Rows also repeating the complete matching context | Not separately computed | 4 | 2 |

“Repeated rows” counts all members of repeated groups, not surplus copies or pairs. Distinct segment IDs can legitimately share coordinates/time. Noon values do not by themselves prove unknown observation times. Records are not excluded post hoc on these diagnostics. Zero-time/zero-distance edge exclusions do not prevent two coincident records from both contributing as neighbors of a third anchor.

Other limitations remain:

- Representative segment centres/starts are not individual animal positions.
- M0 is no qualifying record, not verified absence; observer detection may differ across contexts.
- Neighbor segments and survey IDs are not necessarily independent; neighborhoods overlap and source survey IDs need not be independent cruises.
- Matching recorded effort/context cannot remove shared unmeasured prey, habitat, weather or behavior.
- There are no direct fish-school measurements or direct tests of actual feeding in this analysis.
- A failed directional criterion is not an equivalence test or proof that a biologically meaningful effect is absent.

Stop counters have mixed units (context groups, anchors, or lag strata). The full receipt preserves each named counter; they should not be added into a single attrition total.

## 9. Ecological interpretation and research decision

The result does not recover a broadly repeatable positive fish-eating bird co-detection association merely by widening the sampled neighborhood around marine-mammal encounters. It also does not establish a negative gradient. The positive local summaries warrant a clearly limited record, given only four survey IDs and different sampling support.

For the Boids research question, the decisive limitation is the mismatch between the mechanism and the proxy: these data identify mammal records and bird detections, but not prey-school state, prey accessibility, complementary hunting actions, or changes in capture success. This is a research inference from the design and results, not a new measurement. The analysis therefore cannot distinguish “fish quantity” from “fish-school structure/accessibility” as causes of predator assembly.

Together with the separate [v21](V21_NPPSD_FUNCTIONAL_RESULT.md) and [v22](V22_NPPSD_GUILD_RESULT.md) analyses, this closes the current pooled/taxonomic/distance NPPSD proxy sequence without relaxing its criteria. v22 regional-transfer support remains limited; it is not a demonstrated equality across taxa. Local geometry evidence from other datasets remains a separate result.

The next substantive research priority is a predeclared comparison with independently measured prey and active predator behavior at compatible times/places. No new empirical claim, taxon search, or v24 outcome is asserted here.

## 10. Durable outputs and reproduction

The exact full CI JSON is retained, losslessly compressed, as [nppsd_distance_v23.json.xz](nppsd_distance_v23.json.xz); it includes all survey scores, matched stratum keys/contrasts and matched anchor IDs/M labels. Stratum IDs are local to a grid/panel. The archive makes these records available beyond CI artifact expiration.

- Uncompressed JSON: 20,105,554 bytes; SHA256 `66f24cc053a143d0364d517f644123c6801406c5456ec3652c7a29b3f13e50da`.
- XZ archive: 1,083,672 bytes; SHA256 `4886c338fc4b5ac5e3e91cb057b3b655dfb1dfba1760f88c3918cdb20ecfe289`.
- Original CI ZIP: 1,711,041 bytes; SHA256 `8e4d246bc89443d467753e1a0d378bb7f8eab0d89553c32235bfa01955bcfa5a`.

The downloaded ZIP size/digest and extracted JSON were checked. Compact log output equals the full result after removing the three detailed tables. All six panels' anchor uniqueness, arm/stratum/survey counts and survey means were audited; M0-only anchors are a subset of the main anchors and retain their original selected lag. Independent code and interpretation review found no further material calculation issue.

To read the full artifact from the repository root:

```python
import json, lzma
from pathlib import Path

path = Path("validation_predator_feedback_v1/nppsd_distance_v23.json.xz")
with lzma.open(path, "rt", encoding="utf-8") as f:
    result = json.load(f)
```

To reproduce the main figure from the receipt:

```bash
python validation_predator_feedback_v1/plot_nppsd_distance_v23.py validation_predator_feedback_v1/nppsd_distance_v23_receipt.json
```

The analysis workflow pins NumPy 2.1.3, pandas 2.2.3 and SciPy 1.14.1. The plotting script requires Matplotlib and NumPy. The work remains on the research branch under draft [PR #271](https://github.com/zuizui0223/boids/pull/271).
