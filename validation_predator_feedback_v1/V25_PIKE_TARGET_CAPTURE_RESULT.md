# v25: Pike–shiner target choice and conditional capture

Completed 2026-12-06 (Asia/Tokyo). **The strongest transferable signal concerns which fish is targeted: predator-relative geometry with within-school distance rank predicts target identity well across held-out pikes. The frozen additional configuration block has no established target-choice increment; pre-strike acceleration has an uncertain positive capture increment; adding configuration to the capture model worsens held-out prediction across all three fixed penalties.** These are retrospective, attack-aligned predictive results from one published experiment.

The numerical results below come exclusively from the saved [v25 summary](pike_v25_results/pike_v25_summary.json), its underlying prediction files, and the independent [output audit](pike_v25_results/pike_v25_output_audit.json). The biological analysis was fitted once. Figures and this report read saved results; the output audit performed **zero model refits**. Previous analyses remain unchanged.

## 1. 日本語要約

今回、魚群と捕食の関係を、**「どの魚が標的になるか」と「標的になった魚が捕まるか」**に分けて検証した。対象は、Jolles et al. (2022) の公開済みパイク–シャイナー実験である。新たに実験をしたものではなく、既存の仮説に基づく変数を固定し、捕食者を丸ごと外して予測できるかを検証した再解析である。[原論文](https://doi.org/10.7554/eLife.76344)・[原データ](https://doi.org/10.17632/bszk9ztryp.1)。

主解析は **13個体のパイク、67試行、117回の攻撃、4,487行の候補魚記録**を使う。各攻撃には標的が1尾あり、117回の標的記録のうち83回が捕獲、34回が逃避だった。117尾の独立した被食魚がいるとは仮定せず、候補魚の行数を捕獲の反復数として扱っていない。学習から1個体のパイクを完全に除き、残る12個体だけで学習する操作を13回行った。評価はパイクを等重みとし、その中で攻撃を等重みとした。

**第一に、標的の判別には捕食者との相対的な位置関係が強い情報を持っていた。** 主設定 λ = 0.01 では、距離・方向・向き・魚群内の距離順位を使う G の第1候補的中率は **72.37%**。魚群の配置だけを使う C は **7.43%**、均等選択 U は **2.68%**だった。ただし、G には他の魚との比較で定義される「距離順位」が入っている。したがって、この比較から個体の幾何だけが重要で集団が無関係だとは言えない。また、攻撃時点にそろえた座標からの判別であり、事前の野外警報システムの精度ではない。

**第二に、G に魚群の配置情報を加える主比較は、追加効果が確立しなかった。** 局所自由面積、近傍個体との向きのずれ、中心から縁への位置順位を追加した GC の平均改善は **+0.009605 nats/攻撃**、13パイク中7個体で正だった。95%記述的区間は **[−0.031610, +0.050230]** とゼロをまたぐ。GC の的中率は75.24%に上がったが、主評価として固定した対数損失の結論を、結果を見て的中率に置き換えない。

**第三に、標的になった魚の捕獲成否には、攻撃前0.5秒の加速度が追加情報を持つ可能性がある。** G から GA への改善は **+0.020559 nats/攻撃**で、13パイク中10個体が正。しかし記述的区間は **[−0.045498, +0.077568]** とゼロをまたぎ、安定した改善が実証された段階ではない。これは加速度を操作した効果や、加速度の一定量増加による生存率の変化を推定した結果でもない。

**第四に、捕獲モデル GA に同じ配置情報 C を追加すると、未知パイクでの予測が悪化した。** GA − GAC は **−0.032974 nats/攻撃**、記述的区間 **[−0.057943, −0.011987]**、正は3/13個体だった。この方向は固定した3種類の λ すべてで保たれた。悪化したのは追加変数を含むモデルの予測であり、「魚群の配置が生存を悪化させる」という意味ではない。

生態学的には、魚群の形状をひとつの効果として扱うより、捕食者が近づいた状況での**標的へのなりやすさ**と、標的に選ばれた後の**捕獲成否**を分けることが有用だと示唆される。ただし、配置が距離や方向を変える経路は G に条件づけることで吸収されうる。今回 C の追加効果が不安定だったことは、集団配置の生物学的役割そのものを否定しない。

## 2. Source, denominator and fixed comparison

The source is the version-1 dataset deposited by Jolles and Sosna, DOI [10.17632/bszk9ztryp.1](https://doi.org/10.17632/bszk9ztryp.1), under **CC BY 4.0**, accompanying [Jolles et al. (2022), eLife, article 76344](https://doi.org/10.7554/eLife.76344). The source archive and all six advertised files passed byte-count and SHA256 verification. The CSV is named `final_movedat.csv`; the corresponding README section uses `final_attackdata.csv`. This naming discrepancy does not alter the supplied columns or the frozen analysis.

| Source / analytical support | Count |
|---|---:|
| Full source rows | 5,201 |
| Predator / centroid rows in the full source | 125 / 125 |
| Full-source attacks / trials / pikes | 125 / 68 / 13 |
| Full-source target captures | 88 |
| Admitted main-school candidate rows | 4,487 |
| Admitted attacks / trials / pikes | 117 / 67 / 13 |
| Captures / escapes among admitted targets | 83 / 34 |
| Candidates per admitted attack | 16–41 |
| Complete risk sets containing 41 candidates | 6 |
| Attacks outside the admitted main-school support | 8 |

The attack key is `(batch, trial, attempt)`; candidate-row identity adds `id`. A shiner label is not treated as a globally persistent individual. Admission uses the supplied `preyfocused == 1` flag and excludes predator/centroid rows. The outcome-informed `predatorfocused` strike-zone filter is not used. Each full admitted risk set is preserved and contains exactly one target. Capture models use that target row once per attack.

Choice models use conditional softmax over each risk set. G contains log distance to the pike, within-set average distance rank, absolute predator-relative angle, its square, absolute orientation, and log distance × angle. C contains the already logged local domain of danger (`LDOD_log`), supplied 10-cm-neighborhood misalignment divided by 90, and published centre-to-edge rank. GC combines these blocks. U assigns probability 1/n to each candidate. The supplied `misalign_6nb` field is excluded because its units are inconsistent with the README.

Capture models use ridge logistic regression. Their G contains log distance, angle and orientation; GA adds `log1p(target_maxaccel_bef)`; GAC adds the same three C variables. Capture U is the training-pike-weighted prevalence, not a fixed probability of one half. No post-strike speed, acceleration or success-derived predictor is admitted. The exact transformations and exclusions are retained in [PIKE_V25_FREEZE.md](PIKE_V25_FREEZE.md).

## 3. Absolute held-out scores at the primary penalty

All losses are in natural-log units per attack; lower log loss and Brier score are better. Choice and capture are different prediction tasks with different response spaces and baselines; their absolute losses should not be compared as if they scored the same outcome. The primary estimand is the equal-pike average, with attacks equally weighted within each pike. Attack-weighted summaries are reported separately. Top-one accuracy gives fractional credit for exact ties, including 1/n for the uniform model.

### 3.1 Target choice, λ = 0.01

| Model | Equal-pike log loss | Attack-weighted log loss | Equal-pike top-one accuracy | Attack-weighted top-one accuracy |
|---|---:|---:|---:|---:|
| U | 3.634056 | 3.638085 | 2.68% | 2.66% |
| C | 3.540648 | 3.519613 | 7.43% | 7.69% |
| G | 0.786187 | 0.828757 | 72.37% | 72.65% |
| GC | 0.776583 | 0.811063 | 75.24% | 73.50% |

G discriminated target identity substantially better than either U or C on the fixed support. This is a comparison of prespecified predictive models, not a decomposition of causal effects or a percentage of biological variation attributable to geometry. G already includes information about the competing fish through distance rank. The incremental comparison GC versus G remains the primary scientific contrast; C-only and U are context benchmarks.

### 3.2 Capture conditional on selection as target, λ = 0.01

| Model | Equal-pike log loss | Attack-weighted log loss | Equal-pike Brier score | Attack-weighted Brier score |
|---|---:|---:|---:|---:|
| U | 0.576505 | 0.617737 | 0.193035 | 0.211854 |
| G | 0.586448 | 0.639602 | 0.195364 | 0.215694 |
| GA | 0.565889 | 0.611736 | 0.187996 | 0.202338 |
| GAC | 0.598863 | 0.642472 | 0.199745 | 0.211899 |

Capture-model improvements over the prevalence benchmark are small on this support. At the primary penalty, adding acceleration reduces the equal-pike loss from 0.586448 to 0.565889, while adding configuration increases it to 0.598863. The prevalence baseline is 0.576505, providing context for the modest absolute differences. No unregistered significance test of GA versus U is introduced.

## 4. Every frozen penalty and registered contrast

Positive gain means lower held-out log loss for the augmented model. The intervals are **95% descriptive percentile intervals**, obtained by resampling the 13 saved pike-level paired gains 20,000 times with a fixed seed. They are conditional on the fitted cross-validation predictions. Shared training data across folds, reused prey and source-informed feature hypotheses prevent interpreting them as formal population confidence intervals. There is no p-value or threshold gate in this protocol.

| Endpoint and added block | λ | Mean gain (nats/attack) | 95% descriptive percentile interval | Positive pikes |
|---|---:|---:|---:|---:|
| Target choice: configuration (G − GC) | 0.001 | +0.009287 | [-0.041874, +0.060376] | 8/13 |
| Target choice: configuration (G − GC) | 0.01 | +0.009605 | [-0.031610, +0.050230] | 7/13 |
| Target choice: configuration (G − GC) | 0.1 | -0.000019 | [-0.028732, +0.025291] | 7/13 |
| Conditional capture: acceleration (G − GA) | 0.001 | +0.016214 | [-0.059698, +0.080866] | 10/13 |
| Conditional capture: acceleration (G − GA) | 0.01 | +0.020559 | [-0.045498, +0.077568] | 10/13 |
| Conditional capture: acceleration (G − GA) | 0.1 | +0.021969 | [-0.012248, +0.052743] | 10/13 |
| Conditional capture: configuration (GA − GAC) | 0.001 | -0.039426 | [-0.069236, -0.014499] | 1/13 |
| Conditional capture: configuration (GA − GAC) | 0.01 | -0.032974 | [-0.057943, -0.011987] | 3/13 |
| Conditional capture: configuration (GA − GAC) | 0.1 | -0.014562 | [-0.027250, -0.004618] | 3/13 |

The additional target-choice configuration signal is small and uncertain at all three penalties; it is effectively zero at λ = 0.1. The acceleration contrast is positive for 10/13 pikes at each penalty, with every interval spanning zero. The capture configuration contrast is negative at all three penalties, and every descriptive interval is below zero. These sensitivities are reported without selecting a preferred penalty after observing performance; **λ = 0.01 remains primary**.

## 5. All 13 paired pike gains at λ = 0.01

Each entry is that pike's mean baseline loss minus mean augmented-model loss across its held-out attacks. The same pikes and attacks are retained in all contrasts. Values are nats per attack.

| Pike | Attacks | Captures | Choice G − GC | Capture G − GA | Capture GA − GAC |
|---|---:|---:|---:|---:|---:|
| 1 | 12 | 7 | +0.049867 | +0.145112 | -0.024678 |
| 2 | 14 | 7 | -0.118185 | -0.110879 | -0.121564 |
| 3 | 16 | 10 | +0.122824 | +0.042549 | -0.013694 |
| 4 | 7 | 5 | -0.031077 | +0.141173 | -0.018087 |
| 5 | 14 | 11 | +0.005802 | +0.043986 | +0.000806 |
| 6 | 10 | 7 | -0.007000 | -0.113058 | +0.002698 |
| 7 | 5 | 4 | +0.002749 | +0.034038 | -0.055349 |
| 8 | 6 | 6 | -0.059219 | +0.019530 | -0.007162 |
| 9 | 9 | 7 | +0.122624 | +0.059461 | -0.058062 |
| 10 | 8 | 8 | -0.005985 | +0.061681 | -0.008358 |
| 11 | 3 | 3 | -0.107735 | -0.262818 | -0.124208 |
| 12 | 6 | 4 | +0.074846 | +0.055880 | +0.001818 |
| 13 | 7 | 4 | +0.075348 | +0.150606 | -0.002819 |

Pikes contribute equally despite having 3–16 attacks. For example, the acceleration gain is strongly negative for pike 11, which has three attacks, and negative for pikes 2 and 6. These pikes remain included. The table makes the variation behind the positive mean and the wide descriptive interval directly inspectable; it does not motivate a post hoc exclusion or revised weighting.

## 6. English Results for manuscript use

### Predator-relative geometry predicts target identity across held-out predators

We reanalysed a published pike–shiner experiment using a frozen set of predictors and leave-one-pike-out evaluation. The admitted sample comprised 4,487 candidate-fish records in 117 main-school attacks, distributed across 67 trials and 13 pikes. Each attack contributed a complete choice set containing 16–41 candidates and exactly one selected target. Predators were weighted equally, with attacks weighted equally within predator. At the primary ridge penalty (λ = 0.01), a conditional choice model containing predator-relative geometry and within-school distance rank achieved a mean held-out log loss of 0.786187 nats per attack and top-one target accuracy of 72.37%. Corresponding values were 3.634056 nats and 2.68% for uniform choice, and 3.540648 nats and 7.43% for the configuration-only model. These predictions describe discrimination at recorded, attack-aligned states rather than prospective warning before an attack.

Adding local domain of danger, neighbor misalignment and centre-to-edge rank to the geometry model reduced mean loss to 0.776583 nats. The primary paired gain was +0.009605 nats per attack, with 7 of 13 pikes showing positive gains and a descriptive 95% bootstrap interval of −0.031610 to +0.050230. The gain remained uncertain at both prespecified sensitivity penalties: +0.009287 at λ = 0.001 and −0.000019 at λ = 0.1, with both intervals spanning zero. Although combined-model top-one accuracy was 75.24% at the primary penalty, the prespecified log-loss comparison did not establish a transferable increment from this additional configuration block.

### Pre-strike acceleration has an uncertain capture increment, whereas added configuration reduces capture-model transfer

Capture was evaluated only for the selected target in each admitted attack, comprising 83 captures and 34 escapes. At λ = 0.01, the geometry model yielded mean held-out log loss of 0.586448 and Brier score of 0.195364. Adding pre-strike target acceleration reduced these values to 0.565889 and 0.187996. The paired log-loss gain was +0.020559 nats per attack, positive in 10 of 13 pikes, but its descriptive 95% interval included zero (−0.045498 to +0.077568). The gain remained positive in 10 of 13 pikes at both sensitivity penalties, and both corresponding intervals also included zero.

Adding the same configuration block to the geometry-plus-acceleration capture model increased mean loss to 0.598863 and Brier score to 0.199745. The paired gain was −0.032974 nats per attack (descriptive 95% interval −0.057943 to −0.011987), with only 3 of 13 positive pike-level gains. The direction was consistent across the two sensitivity penalties: −0.039426 at λ = 0.001 and −0.014562 at λ = 0.1, with both descriptive intervals remaining below zero. This indicates reduced out-of-pike predictive performance after adding the specified variables; it does not indicate that configuration itself reduces prey survival.

## 7. English Discussion for manuscript use

These results distinguish two components of predation that can be obscured when a single measure of group structure is related to a pooled risk outcome. Among fish available during an observed attack, target identity was strongly predictable from the predator–prey geometry represented here. Conditional on target selection, capture showed much smaller predictive improvements, and the acceleration increment remained uncertain. The pattern supports separating target selection from conditional capture in models linking collective movement to predation. It does not establish the causes of either stage: attacks were already underway or aligned to their recorded onset, and both the source preprocessing and the selected predictor hypotheses originated in the published experiment.

The weak incremental target-choice value of C must be interpreted conditionally. G includes within-school distance rank and therefore already encodes a relationship among alternative prey. Moreover, collective configuration could affect vulnerability by changing predator-relative distance, angle or orientation. Conditioning on those quantities may absorb such a pathway. Failure of a fixed additional configuration block to improve G therefore cannot demonstrate that collective structure has no biological role. The predictive comparison also cannot recover separation, alignment or cohesion force coefficients from a Boids model, or identify the effects of experimentally changing those forces.

The capture results provide a further caution about translating biologically interpretable covariates into transferable predictions. A configuration variable can correlate with capture in the source study while offering little stable information beyond the selected baseline when a new predator is withheld. Here the added block reduced held-out prediction across every frozen penalty. Limited data per predator, correlated predictors, source-specific associations and fitted model form are possible explanations, but the present comparison does not distinguish them. The negative prediction increment is not a negative effect of group structure on survival. Similarly, the positive acceleration increment is a hypothesis-relevant predictive tendency rather than a demonstrated survival mechanism or a calibrated effect per unit of acceleration.

Generalization remains narrow. The 13 withheld predators come from one shallow-arena system, predator and batch are partly confounded, and shiners could be reused across exposures or predators. Leaving a pike out prevents that pike's trials from entering its training folds but does not establish independent prey replication or transfer to another species, habitat or attack strategy. Features were informed by this same published dataset, so this is an additional predictive assessment of an existing experiment, not an independent experimental confirmation. The 0.1-second coordinate-smoothing filter has incompletely documented temporal causality; the analysis must remain retrospective and attack-aligned. Estimates cannot be extended to attack occurrence, total mortality, dilution with group size or the effect of prey abundance, because nonattacks are absent and initial group size is approximately fixed.

## 8. Connection to the preceding Boids evidence

The earlier [v17c sailfish–tern reanalysis](V17C_PREY_ACCESSIBILITY_RESULT.md) retained 29 complete sailfish attacks and described a short-lived expansion of the projected prey-school polygon: the median ratio to the attack-specific baseline was about 6.98 at attack onset and 1.97 two seconds later. That result remains a descriptive temporal summary of the published study, without independent school identifiers for attack-level inference or a new estimate of individual capture risk. The v25 pike analysis contributes a different endpoint—recorded target identity and conditional capture—rather than validating the v17c sequence in the same schools or predator assemblage.

The preceding [v23 NPPSD macro analysis](V23_NPPSD_DISTANCE_RESULT.md) did not support its frozen broad-distance positive co-detection prediction. Its marine-mammal and bird records did not include paired measurements of fish-school state or direct feeding success. The current local pike result does not rescue that failed macro prediction, establish a global effect of prey configuration or demonstrate any tidal or diel mechanism. Connecting the scales still requires independent, co-located and temporally compatible observations of prey quantity, school configuration and active predator outcomes. The existing v17c, v23 and v25 results should remain separate evidence components with their original support and limitations.

## 9. Source discrepancies and interpretation boundaries

- **Risk-set size:** six supplied main-school sets contain 41 candidate fish despite the nominal initial group size of 40. Every supplied alternative remains included; the discrepancy is unresolved and disclosed.
- **Acceleration annotation:** the README spells its entry `target_maxsaccel_bef` and labels it `m/s`, whereas the CSV column is `target_maxaccel_bef`. The documented window is the preceding 0.5 seconds. The exact frozen column and `log1p` transformation are retained. No physical-unit coefficient interpretation is assigned.
- **Timing:** predictors exclude all specified post-strike summaries, but incomplete documentation of the 0.1-second smoothing filter prevents a claim of deployable prospective prediction.
- **Conditioning:** target choice is conditional on an observed main-school attack. Capture is additionally conditional on being selected as target. Neither denominator estimates all-fish attack hazard, overall survival or abundance effects.
- **Inference:** the bootstrap describes stability of the saved paired predictions. It is not a new population-level hypothesis test, and an interval crossing zero does not demonstrate ecological equivalence.
- **Mechanism:** no configuration intervention, social force coefficient or causal group benefit has been estimated.

## 10. Execution, audit and reproducibility

### 10.1 Frozen provenance

| Item | Commit / identifier |
|---|---|
| Original verified source download | [run 47644834175](https://github.com/zuizui0223/boids/actions/runs/47644834175), code `d83750de95605be8e96bef48258b54d0b1aad0b7` |
| Scientific protocol before v25 fitting | `92f6956251ae2fdfddcd8578ca756218aae87eda` |
| Numerical settings before v25 fitting | `f110ae43bcc58f188c85b6fe6df889c5568e2f09` |
| Implemented and tested analysis before biological scores | `9c3f9b1881e7a0c1faac584d352c4fb2ce24ab1a` |
| Source DOI / version / license | `10.17632/bszk9ztryp.1` / version 1 / CC BY 4.0 |

The scientific protocol is [PIKE_V25_FREEZE.md](PIKE_V25_FREEZE.md); numerical choices are in [PIKE_V25_EXECUTION_SETTINGS.md](PIKE_V25_EXECUTION_SETTINGS.md). The [analysis code](pike_v25.py) and [17 synthetic tests](test_pike_v25.py) were committed before fitting the biological data. The tests checked analytic gradients, likelihood invariance, complete-set probability normalization, candidate and predator weights, training-only scalers, held-out-label independence, exact ties, single-target capture denominators, nonlinear-term construction and numeric pike ordering.

The biological fit ran once with all three fixed penalties. All **234 fitted models converged**, with maximum observed absolute analytic gradient **2.501241 × 10⁻⁷**, below the frozen threshold of 10⁻⁶. Optimization used deterministic L-BFGS-B, zero initial coefficients, analytic gradients, `maxiter=10000`, `maxls=50`, `gtol=1e-9` and `ftol=1e-13`. No failed model was discarded or rescued by changing features or tolerances.

The [independent saved-output audit](pike_v25_results/pike_v25_output_audit.json) returned **PASS** without fitting any model. It checked **17,948 candidate probabilities, 2,808 attack-score rows, 312 pike-score rows, 312 fold records, 234 converged fits and all nine registered contrast summaries**. Checks covered source/code/output hashes, complete common supports, one-target capture denominators, probabilities and losses, fractional-tie accuracy, Brier scores, equal-pike versus attack-weighted summaries, every paired gain, seeded descriptive intervals, fold separation, training weights and convergence.

Recorded execution software: Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and pandas 2.2.3. The bootstrap uses `default_rng(20261206)`, numeric pike order 1–13 and one shared 20,000 × 13 index array for every contrast and penalty.

### 10.2 Exact digests

| Item | SHA256 |
|---|---|
| Source ZIP, 547,181 bytes | `e8bed6e1c922477c3b41c59a623e84efaae307e44a439cefa925484a7297df54` |
| `final_movedat.csv`, 1,822,452 bytes | `c4a63140e9b8634ede916bb2ec94f524e90b5ef15fa78b151d2b5225b4107e66` |
| Analysis code used for fitting | `461fdcea4eab44d59516b990f73079fe2ed2a72e91438fcade996c127224d260` |
| Scientific protocol | `51e7eea42e0664767a08a68bf26b7d3fd16f2818d2b8a745a413bffec126dc55` |
| Numerical execution settings | `5a3a09a9e8d305265f4aea26b620f2430a1fb9e13570041fe89ad5b6e4eebf0a` |
| Completed numerical summary | `7ac791d01cc539d51946dc78521cf7f0bf2fe0d1d99628adb23ac3f3db319910` |
| Shared bootstrap index array, little-endian int64 | `c0845ee3a00b286da4c554b14c368f583648a6b5281ca13bb385c0e3d89f0750` |

### 10.3 Saved deliverables and inspection

| File | Preserved content |
|---|---|
| [Numerical summary](pike_v25_results/pike_v25_summary.json) | Every model metric, contrast, sensitivity, pike gain, interval and provenance digest |
| [Attack scores](pike_v25_results/pike_v25_attack_scores.csv) | All 117 held-out attacks, models and penalties for both endpoints |
| [Candidate probabilities](pike_v25_results/pike_v25_candidate_probabilities.csv) | Full held-out choice probabilities at primary λ = 0.01 |
| [Pike scores](pike_v25_results/pike_v25_pike_scores.csv) | All per-pike mean scores |
| [Fold fits](pike_v25_results/pike_v25_fold_fits.json) | Training/held-out identities, coefficients, scalers and convergence diagnostics |
| [Source audit](pike_v25_results/pike_v25_source_audit.json) | File hashes, exact source/analysis denominators and per-pike counts |
| [Output audit](pike_v25_results/pike_v25_output_audit.json) | Independent prediction/summary checks with zero refits |
| [Figure PNG](pike_v25_results/pike_v25_overview.png) · [PDF](pike_v25_results/pike_v25_overview.pdf) · [SVG](pike_v25_results/pike_v25_overview.svg) | Overview generated from saved numerical results |
| [English figure caption](pike_v25_results/FIGURE_CAPTION_EN.md) | Standalone explanation of panels, weighting and descriptive uncertainty |

Read or audit the completed results without rerunning biological fits:

```bash
python validation_predator_feedback_v1/audit_pike_v25_outputs.py \
  validation_predator_feedback_v1/pike_v25_results
```

The small synthetic verification suite can be run independently of the biological data:

```bash
PYTHONPATH=validation_predator_feedback_v1 \
  python -m unittest validation_predator_feedback_v1/test_pike_v25.py -v
```

The original biological execution used:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python validation_predator_feedback_v1/pike_v25.py \
  --out-dir validation_predator_feedback_v1/pike_v25_results
```

The existing successful result directory should be read, not overwritten. The script refuses to replace a completed summary; any separately requested independent replay must use a separate directory and retain the frozen specification.

## References

Jolles et al. (2022). [Both prey and predator features predict the individual predation risk and survival of schooling prey](https://doi.org/10.7554/eLife.76344). *eLife* 11:e76344.

Jolles and Sosna (2021). [Data for: Both Prey and Predator Features Determine Predation Risk and Survival of Schooling Prey](https://doi.org/10.17632/bszk9ztryp.1). *Mendeley Data*, version 1. CC BY 4.0. Attribution and original source files are retained.
