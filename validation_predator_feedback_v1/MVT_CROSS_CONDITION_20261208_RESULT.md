# Cross-condition MVT transfer — 2026-12-08

Original Kane et al. 2019, [DOI 10.7554/eLife.48429](https://doi.org/10.7554/eLife.48429), Table 1 [10.7554/eLife.48429.006](https://doi.org/10.7554/eLife.48429.006). The original study already established qualitative depletion, scale and delay-placement effects and overharvesting. New estimands are the nominal reward-rate losses conditional on observed completed departures and transfer of the additive offset learned solely from previously saved Travel summaries of other animals. Same eight rats across experiments; not independent replication, a claim of discovery of original effects, a prospective intervention or a causal cognitive mechanism. All previous successful analyses preserved. Distinct descriptive filenames used because numbered track advanced independently.

## Execution

Frozen protocol 665940f8ec50b5f4417694df95812dcf94d515bf, implementation 57d4bfab28e1ee23a348fb505c0879a412ea05ed, workflow 6f89931e25ee3dcf330fbbd6212eacd4ee328b8d. [Successful run 47962175701](https://github.com/zuizui0223/boids/actions/runs/47962175701), job 147127068792. Exact publisher CSV (18,061,643 bytes) SHA256 88b80bc1e6939a2968d59cd9ee91c0dce850e8e22fec33d41917e6446a94e14b. Saved V54 summary hash in receipt. No V54 re-estimation. All frozen panels admitted: Deplete 21,487 source decisions / 3,429 departures; Scale 18,949 / 2,118; HT 16,929 / 2,359; 7,906 recorded departures total, 48 rat-condition cells. These are not 7,906 independent animals. ITI excluded by design (different cohort/variable harvest time). Source session/trial keys unique; recorded nominal travel time and reward volumes match protocol. All per-rat values retained.

## Nominal return accounting

Assume clipped-at-zero reward q-d*j per successive harvest j (starting j=0), nominal handling/decision interval H and travel T as published. For an identical repeated patch, G(h)=sum of nonnegative rewards and R(h)=G(h)/(H*h+T). Exact rational enumeration over 0..ceil(q/d); count distribution evaluated via summed nominal rewards divided by summed nominal time, rat-equal summaries. Not actual intake, measured energy or realized efficiency. Conditional on completed recorded departures, no imputation of unrecorded end-of-session choices.

| Experiment | Condition | Optimal h | Observed mean h | Excess h | Oracle uL/s | Nominal observed uL/s | Mean fraction of oracle |
|---|---|---:|---:|---:|---:|---:|---:|
| Deplete | 8 | 4 | 6.801046 | 2.801046 | 5.200 | 4.720322 | .907754 |
| Deplete | 16 | 3 | 4.211087 | 1.211087 | 4.625 | 4.185755 | .905028 |
| Scale | single | 4 | 7.408459 | 3.408459 | 6.240 | 5.497382 | .880991 |
| Scale | double | 4 | 9.350085 | 5.350085 | 6.240 | 4.921384 | .788683 |
| HT | 0s | 4 | 7.517257 | 3.517257 | 4.160 | 3.648177 | .876966 |
| HT | 3s | 4 | 5.170408 | 1.170408 | 4.160 | 3.954482 | .950597 |

Paired second-minus-first oracle fraction changes (percentage points): Deplete -0.272614 (4/8 positive; arithmetic omission range [-.560839,+.157644]); Scale -9.230738 (8/8 negative; [-9.663123,-8.941611]); HT +7.363106 (8/8 positive; [+6.864071,+7.915696]). Omission ranges not sampling intervals. Faster depletion changes optimal count and excess count together, while nominal fraction of oracle barely changes on average. Proportional scaling doubles q,d,H,T and leaves the entire R(h) curve mathematically identical; observed departures shift +1.941627 harvests and nominal rate falls in all eight rats. Delay placement preserves q,d,H,T, but observed departures shift -2.346850 and nominal rates rise in all eight. The two invariant-curve comparisons show different behavioral consequences for the same nominal reward-rate function. These are reanalyses of original known treatment differences, not new tests of those differences. Neither a discounting mechanism nor optimality for alternative utilities is identified.

## Cross-experiment transfer

N = integer nominal optimum; NBtravel = N plus a single bias from the six saved V54 Travel cell means for each of the other seven rats (range 3.484899–3.668505 harvests); no target-experiment training labels in NBtravel. E = same-condition empirical mean of other rats (context-calibrated comparator, not zero-shot). Test on two cell means per withheld rat, all rat equal. MSE in squared harvest counts.

| Experiment | N | NBtravel | E | N−NBtravel positive rats | MSE reduction N→NBtravel | Prespecified gate |
|---|---:|---:|---:|---:|---:|---|
| Deplete | 4.823416 | 3.263278 | .218281 | 5/8 | 32.345% | FAIL |
| Scale | 20.352352 | 1.828038 | .302823 | 8/8 | 91.018% | PASS |
| HT | 7.237741 | 3.274894 | .479692 | 7/8 | 54.753% | PASS |
| Equal experiment | 10.804503 | 2.788736 | .333599 | — | — | FAIL across all |

The transported offset reduces average MSE in all panels, but fails the all-experiment consistency gate. E outperforms the transported offset on average in all three panels (8/8,7/8,8/8 rats respectively). No universal additive deviation established; condition-specific information remains valuable. E is fitted to the target context, so the comparison is not equal-information; it diagnoses room for context calibration rather than proving a mechanism. No p-values or CIs, shared training folds, original source-informed hypotheses. Actual field prey accessibility, defense, alternative opportunities and net returns are unmeasured here.

## Scope and connection

The relevant extension beyond nominal optimization is to distinguish (i) reward-rate landscape, (ii) response to its temporal and resource structure, and (iii) realized costs and benefits. Same rate curve does not imply same observed behavior. V57/V61/V78 provide conditional theory of defendability; V63/V65 distinguish collective depletion from individual access; V71 identifies food-specific attendance, V70 remains source-stopped, V77c/V79c measure protection and potential maintenance separately. None identifies an integrated optimal defense policy. Next test should use a genuinely independent ecological dataset with actual timed rewards, prey movement and access costs, not keep refitting rat data to rescue invariance.

Full [numerical receipt](kane_mvt_cross_condition_20261208_summary.json) includes all scores, exact optima, denominators and 327 independent arithmetic checks (PASS) on saved outputs, no refit. No merge or integrated manuscript.
