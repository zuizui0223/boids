# v26: Observed prey index and lunge occurrence across four source whales

Completed 2026-12-06 (Asia/Tokyo). Supporting observed-data reanalysis; all frozen models and sensitivities reported. The pike v25 results remain unchanged.

[Frozen protocol](WHALE_V26_FREEZE.md) · [pre-fit review](WHALE_V26_PREFIT_REVIEW.md) · [numerical receipt](whale_v26_results/whale_v26_summary.json) · [figure](whale_v26_results/whale_v26_overview.png) · [independent audit](whale_v26_results/whale_v26_independent_audit.json)

## 1. 日本語の結果

**餌の映像指標を潜水深度に加えた効果は、主条件では小さく、正則化条件にも依存した。** 個体を丸ごと除外して評価すると、深度のみのモデル D に餌指数を加えた DP の改善は、個体等重みの平均 log loss で **+0.003304 nats/潜水**、4頭中3頭で正だった。ただし、固定した感度条件では平均が −0.001169 から +0.035673 まで変わり、弱い正則化では負となった。主条件の Brier score も 0.116084 から 0.116355 へわずかに悪化した。したがって、安定した餌指数の追加利得が確立したとは言えない。

**逆の比較では、餌指数に実際の潜水深度を加える利得が一貫していた。** P から DP への改善は主条件で **+0.075357 nats/潜水**。全3条件・全4頭で正だった。ただし、測定した深度はクジラ自身が実際に到達した最大深度であり、独立に測定した餌層の深度ではない。この結果から、餌の深さによるアクセス可能性や潜水コストの因果効果を推定することはできない。

対象はアイスランドの一湾で得られた、映像で餌を評価できる浅い潜水の4頭・578記録である。採餌突進がある潜水251件、ゼロの潜水327件を含む。餌はオキアミで、魚群の配置を測った資料ではない。餌指数も潜水深度も同じ潜水中の情報なので、これは観察済みの潜水を識別する課題であり、次の潜水で採餌するかの事前予測ではない。

P 単独の log loss は 0.434952 で、学習個体の採餌割合だけを使う U の 0.705105 より小さい。したがって「餌に情報がない」という結果でもない。今回小さかったのは、実際の深度を既に含めたモデルに対する**追加の**情報である。4頭の記述的比較にとどめ、母集団の信頼区間や p 値は算出していない。

## 2. Original source and observed denominator

Source: Akiyama et al. (2019), [Leave or stay? Video-logger revealed foraging efficiency of humpback whales under temporal change in prey density](https://doi.org/10.1371/journal.pone.0211138), PLOS ONE 14:e0211138, CC BY. The analysis uses the unmodified [S1 observed-dive workbook](https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0211138.s003&type=supplementary), worksheet `Table3`, headers at physical row 3.

| Source whale | Observed dive records | Lunge-positive | Zero-lunge |
|---|---:|---:|---:|
| WhB13 | 127 | 17 | 110 |
| WhB14 | 187 | 93 | 94 |
| WhC14 | 252 | 137 | 115 |
| WhE14 | 12 | 4 | 8 |
| Total | 578 | 251 | 327 |

The outcome is presence of at least one lunge, not the number of individual krill captured or an independently measured energy return. IPD is an image-based prey-object index normalized by visible image area. The source supplies the within-dive maximum. Maximum depth is realized whale movement. The source observations concern krill and selected shallow dives with usable imagery in Skjálfandi Bay in 2013–2014.

All records were retained, including the 3.75 m minimum and 16 repeated-value patterns containing 64 records (48 additional copies beyond the first occurrence). Equal six-field values are not proof of duplicate dives without original event identifiers. Physical worksheet row numbers identify source records only; they were not used as timestamps or sequence positions. Feeding duration, other-animal presence and S2 calculated energy quantities were excluded from predictors, as frozen. The reported source/article difference in other-animal counts remains unresolved and is not used to infer a biological effect.

## 3. Frozen comparison

| Model | Information used |
|---|---|
| U | Training-whale-weighted lunge-positive prevalence |
| D | log1p(realized maximum whale dive depth in metres) |
| P | log1p(maximum IPD in the supplied source units) |
| DP | Additive D and P terms; no interaction |

Each of four folds withholds an entire whale. In the other three whales, each whale contributes one third of total training weight and each of its dives has equal weight within that whale. Feature means and population SDs are calculated from the weighted training data only. Models use ridge logistic regression with an unpenalized intercept; primary λ = 0.01, sensitivities λ = 0.001 and 0.1. No penalty or model was selected from held-out outcomes.

For each whale, log loss is averaged over its held-out dives, then the four whale means are averaged equally. This avoids treating the 252-record whale as 21 times the evaluation weight of the 12-record whale. The small whale still receives one quarter of the primary aggregate, so all individual outcomes are shown. The dive-weighted aggregate and Brier score are secondary descriptive checks. Positive gain means baseline loss minus DP loss is positive.

## 4. Absolute scores at the primary penalty, λ = 0.01

Lower is better for both log loss and Brier score. Log loss uses natural logarithms.

| Model | Equal-whale log loss | Dive-weighted log loss | Equal-whale Brier | Dive-weighted Brier |
|---|---:|---:|---:|---:|
| U | 0.705105 | 0.740916 | 0.254963 | 0.272142 |
| D | 0.362899 | 0.379648 | 0.116084 | 0.119430 |
| P | 0.434952 | 0.477796 | 0.138904 | 0.156061 |
| DP | 0.359595 | 0.378128 | 0.116355 | 0.120469 |

The primary D−DP log-loss gain is +0.003304, approximately 0.91% of the D model loss. This percentage refers to predictive loss, not a change in feeding probability or biological energy gain. The corresponding equal-whale Brier score worsens slightly by 0.000271. These distinct proper scoring rules need not rank nearly tied models identically; the frozen log loss remains primary.

## 5. All penalties and signed individual results

| λ | D log loss | DP log loss | P log loss | D−DP gain | Whales positive | P−DP gain | Whales positive |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.001 | 0.364227 | 0.365397 | 0.437788 | -0.001169 | 3/4 | +0.072391 | 4/4 |
| 0.01 (primary) | 0.362899 | 0.359595 | 0.434952 | +0.003304 | 3/4 | +0.075357 | 4/4 |
| 0.1 | 0.420638 | 0.384965 | 0.463515 | +0.035673 | 4/4 | +0.078550 | 4/4 |

### Added prey index beyond realized dive depth: D−DP

| Held-out whale | Dive records | Gain at λ = 0.001 | Gain at λ = 0.01 | Gain at λ = 0.1 |
|---|---:|---:|---:|---:|
| WhB13 | 127 | +0.010198 | +0.005479 | +0.026298 |
| WhB14 | 187 | -0.063342 | -0.053185 | +0.003100 |
| WhC14 | 252 | +0.028558 | +0.039155 | +0.076247 |
| WhE14 | 12 | +0.019908 | +0.021768 | +0.037048 |
| Equal-whale mean | — | -0.001169 | +0.003304 | +0.035673 |
| Minimum individual gain | — | -0.063342 | -0.053185 | +0.003100 |
| Maximum individual gain | — | +0.028558 | +0.039155 | +0.076247 |

### Added realized dive depth beyond prey index: P−DP

| Held-out whale | Dive records | Gain at λ = 0.001 | Gain at λ = 0.01 | Gain at λ = 0.1 |
|---|---:|---:|---:|---:|
| WhB13 | 127 | +0.004214 | +0.017021 | +0.031821 |
| WhB14 | 187 | +0.110752 | +0.104312 | +0.093300 |
| WhC14 | 252 | +0.153445 | +0.140746 | +0.095599 |
| WhE14 | 12 | +0.021155 | +0.039349 | +0.093479 |
| Equal-whale mean | — | +0.072391 | +0.075357 | +0.078550 |
| Minimum individual gain | — | +0.004214 | +0.017021 | +0.031821 |
| Maximum individual gain | — | +0.153445 | +0.140746 | +0.095599 |

WhB14 is the negative primary case for adding IPD at λ = 0.01 and 0.001; its records were not excluded. The larger D−DP contrast at λ = 0.1 cannot replace the primary comparison. At that penalty the absolute DP loss is 0.384965, worse than 0.359595 at λ = 0.01. A larger contrast between regularized nested models can reflect differential shrinkage of the baseline and augmented models, rather than a stronger biological effect.

The complete numerical receipt and per-dive/per-whale files retain all twelve model/penalty summaries, including every Brier and dive-weighted score. No confidence intervals, p-values, row bootstrap, favorable-whale subset or additional feature search were computed.

## 6. English Results for manuscript use

### Prey-index information adds little beyond realized maximum dive depth

We evaluated the frozen additive logistic models in four leave-one-whale-out folds using 578 source dive records, of which 251 contained at least one feeding lunge. Each source whale contributed equal training and evaluation weight. At the primary ridge penalty (λ = 0.01), equal-whale mean held-out log loss was 0.705105 for the training-prevalence benchmark, 0.362899 for realized maximum dive depth, 0.434952 for maximum camera-observed IPD, and 0.359595 for their additive combination. Adding maximum IPD to depth reduced mean log loss by 0.003304 nats per observed dive, with positive gains for three of four whales and individual gains from −0.053185 to +0.039155. The corresponding Brier score increased from 0.116084 to 0.116355.

The added-IPD comparison was sensitive to the fixed penalty. Its equal-whale gain was −0.001169 at λ = 0.001 and +0.035673 at λ = 0.1, with three and four positive whales, respectively. These descriptive results do not establish a stable positive increment from this prey-index term beyond realized dive depth. No population confidence interval or p-value was calculated from the four source whales.

### Realized depth consistently adds information beyond the contemporaneous prey index

Adding realized maximum depth to maximum IPD reduced mean log loss by 0.075357 at the primary penalty, with all four whales positive and gains from +0.017021 to +0.140746. Equal-whale gains were +0.072391 and +0.078550 at the two sensitivity penalties; all four whales remained positive in each. This directional consistency is confined to the observed support and endpoint. Thirty-six fitted models satisfied the frozen convergence criterion; an independent reconstruction of saved predictions and parameters reproduced all losses and contrasts without refitting.

## 7. English Discussion for manuscript use

Across the four source whales, realized maximum dive depth consistently supplied information beyond contemporaneous maximum camera IPD, whereas the additional contribution of IPD beyond depth was small and penalty-sensitive. This asymmetry describes the information carried by the specified measurements and fitted models. It does not establish an ecological ranking in which prey abundance is less important than depth. The prey-only model improved markedly over training prevalence, and the conditional increment concerns information remaining after realized depth is already represented.

Both predictors are observed during the same dive. Depth may reflect the whale’s response to prey, a common environmental state, or the behavior associated with lunge occurrence. Conditioning on it can therefore condition on pathways through which prey conditions are associated with feeding. Maximum IPD may depend on camera orientation, visibility, recording opportunity and the animal’s behavior, while feeding itself can alter the encountered prey field. Neither variable is a verified pre-feeding exposure. Thus, whole-whale withholding evaluates transfer of contemporaneous classification among these source animals; it does not turn the task into a future decision forecast or identify a causal density intervention.

The source represents four whales in one bay and selected shallow dives with sufficiently visible imagery. The 578 records are not 578 independent animals. Original event identifiers, timestamps and complete observation durations are absent, within-whale dependence remains possible, and the smallest whale contributes only twelve dives. Shared training sets further limit a population interpretation of the four cross-validation gains. Individual gains and penalty sensitivity are consequently more defensible than a nominal population uncertainty interval for this dataset.

This analysis extends the project’s observed denominator beyond the attacks selected in the pike study: it includes lunge-positive and zero-lunge dives. The two analyses nevertheless address different outcomes, prey, settings and observation processes. Their scores cannot be pooled into a shared biological effect. V26 concerns krill and lunge occurrence, whereas v25 concerns target identity and capture conditional on a recorded fish-school attack. Together they motivate explicit separation of encounters, attack initiation, target choice and capture, without claiming that the entire sequence has been observed in either source.

## 8. Implications for Boids and the next admissible evidence

今回進んだのは、採餌突進ゼロの潜水も含む別資料で、観測済みの餌と捕食者行動の情報を比較できた点である。魚群の整列・凝集・分離の作用や、潮汐・昼夜の相互作用、広域の食物網への一般化は、この4頭の結果からは増えていない。pike v25 の局所的な攻撃結果、NPPSD の広域観測、潮汐×昼夜の文献結果は、それぞれの観測尺度を維持する。

A future extension needs independently measured prey quantity and configuration linked by original event time and location to predator observation effort, encounters with and without attack, and actual attack/capture outcomes. Temporal measurements must precede the response for a prospective question. Multiple individuals across independently sampled sites or campaigns are needed to test geographic transfer; a species-by-region prey mean assigned to many predator records does not supply those independent paired observations.

The bounded [V26 source eligibility update](V26_SOURCE_ELIGIBILITY_UPDATE.md) explains why the advertised fin-whale table and penguin archive were not admitted. The available fin-whale CSV lacks the paired prey fields; the advertised penguin observation archive was not acquired. These are data-admission limits, not negative ecological results. No additional same-source search for a favorable v26 term or penalty is justified by the present outcome.

## 9. Execution, verification and provenance

| Stage | Local execution commit | GitHub exact-tree mirror |
|---|---|---|
| Protocol and original source, before fitting | `748ce16fd4dd2f8568c38095d64ab986cb2d52a8` | `9c11058426d12c6376c34ac6c879901418d8d234` |
| Implementation, review, synthetic tests and audit code, before fitting | `88bfca00f94b9ad1733dcc0825b056c88aaff368` | `2f36153f1f04b0722b25f2e42b7867a9b9588d22` |

The protocol was fixed after source inspection and publication-informed hypotheses, before v26 fitted outcomes. This is a predictive reanalysis, not preregistration before data collection or an independent confirmation of the original study’s feature hypotheses.

The single biological execution ran from `2026-12-06T21:51:18.903826+09:00` to `2026-12-06T21:51:20.018147+09:00` with return code 0 and no stderr. All 36 models converged; the largest absolute analytic gradient was **4.11338992035e-09**, below the frozen 1e−6 gate. Eleven synthetic tests passed independently before fitting. The separate saved-output audit returned **PASS**, reconstructing all **6,936** per-dive/model/penalty records, 36 fitted parameter sets and twelve prevalence baselines. No pike model was rerun and no biological v26 refit was used for verification.

Versions: python 3.12.16, numpy 2.3.5, scipy 1.17.0, pandas 2.2.3, openpyxl 3.1.5. The three numerical thread variables were each 1.

| Item | SHA256 |
|---|---|
| Original S1 XLSX (29,832 bytes) | `4067333e9e3a4844bfae1f4dc33740e1a3760731c82a749af116c287b66d6e4f` |
| Frozen protocol | `9af49a5c3ee357e332c665eb8ffdd4f3ff0847e0433881d40521cab4545b519b` |
| Analysis code | `2d2df545b189e2f863db22a482713c4e75e5bbff2e45eb964354fef7b8038abd` |
| Reviewed pike logistic helper | `461fdcea4eab44d59516b990f73079fe2ed2a72e91438fcade996c127224d260` |
| Numerical summary | `52758d5739beef9e5736e39cacb06933e8395e5cdabbab4d42035b4bb67d4058` |
| Independent audit code | `0903a811d95f43135eaa28b83545a526c6d9812d1b2c0fa65fbc5847b97affdd` |

### Inspect the completed result without fitting

```bash
python validation_predator_feedback_v1/audit_whale_v26_outputs.py \
  --results validation_predator_feedback_v1/whale_v26_results
```

The audit recomputes scores from saved parameters and source values without optimization. The published figure is rendered by `plot_whale_v26.py` exclusively from saved summaries and whale-level scores. PNG, PDF and SVG versions and an English figure caption are retained.

The recorded biological execution used:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python validation_predator_feedback_v1/whale_v26.py \
  --out-dir validation_predator_feedback_v1/whale_v26_results
```

The completed result directory is preserved. The fitting command refuses to overwrite its existing summary; any explicitly requested independent reproduction must use another directory and retain the original protocol.

### Saved deliverables

- `whale_v26_results/whale_v26_summary.json`: all model/penalty scores, all signed whale gains, source admission, hashes and software.
- `whale_v26_results/whale_v26_dive_predictions.csv`: 6,936 held-out prediction records with physical source row, whale, outcome, probability and scores.
- `whale_v26_results/whale_v26_whale_scores.csv`: all 48 whale/model/penalty summaries.
- `whale_v26_results/whale_v26_fold_fits.json`: every training/test row list, training whale mass, scaler, coefficient and convergence diagnostic; includes twelve prevalence records.
- `whale_v26_results/whale_v26_source_admission.json`: exact original source and retained denominator.
- `whale_v26_results/whale_v26_execution_receipt.json`: execution timing, command, pre-fit commits and result hash.
- `whale_v26_results/whale_v26_independent_audit.json`: independent saved-output reconstruction receipt.
- `whale_v26_results/whale_v26_overview.png`, `.pdf`, `.svg` and `FIGURE_CAPTION_EN.md`: figure and caption.

## References

Akiyama Y, Akamatsu T, Rasmussen MH, Iversen MR, Iwata T, Goto Y, et al. (2019). [Leave or stay? Video-logger revealed foraging efficiency of humpback whales under temporal change in prey density](https://doi.org/10.1371/journal.pone.0211138). PLOS ONE 14(2):e0211138. Original source and supplementary workbook used under CC BY; attribution retained.

Jolles et al. (2022). [Both prey and predator features predict the individual predation risk and survival of schooling prey](https://doi.org/10.7554/eLife.76344). eLife 11:e76344. The project’s separate [v25 reanalysis](V25_PIKE_TARGET_CAPTURE_RESULT.md) supplies the attack-conditioned comparison discussed above.
