# Octopus social cues and resource quality at two foraging stages — 2026-12-08 JST

Sampaio et al. (2024), [DOI 10.1038/s41559-024-02525-2](https://doi.org/10.1038/s41559-024-02525-2), [source data Figshare 26214830](https://doi.org/10.6084/m9.figshare.26214830). Original article already established fish-strike associations with octopus web-over initiation and food-dependent duration. New estimand: out-of-individual predictive information of those two covariates for two behavior stages; not independent replication or discovery of the original effects. No previous successful model rerun.

## Source admission
Source inventory run 48059678267 stopped at Figshare URL field mismatch before any file request; corrected public file-ID acquisition run 48059837763/job147454754413 verified four small CSVs and five R scripts against provider MD5, recorded SHA256. DataS2.csv (15.8 MB) not downloaded. Separate Herbert-Read 2016 Dryad file returned 401, Hansen 2022 metadata lacked expected links, Hansen 2024 previous 401 remains; no denial retry. Full source receipt joint_hunt_source_20261208_receipt.json.
DataS4.csv file47518094, 5,294 bytes, SHA256 55caa023a9107a5b45e811d37042e6ef720b7ce48b5ee243089307f0352fb125. All 113 records have bait/strike/reaction and individual fields. 48 original individual labels, 31 day_dive labels, not asserted independent across dates or permanent IDs. Frozen protocol 6e32bfd157c3a79dea9b3bafd163e677cf01efb5; initial workflow 48060261470 stopped at YAML, repaired 95a6ac0fe5b3270db48cafee7c034a33b3d3b265. Run 48060366176 source-stopped before scores: documented literal reaction labels interaction/nothing rather than yes/no. Mapping amendment 9bde488734227e30d33d382749d481b59bf7b9e0 and code 8f1e7f4671d3828d692c96ce216664db44734adb preserve all gates. [Analysis run 48060567017](https://github.com/zuizui0223/boids/actions/runs/48060567017), job147457244968; synthetic checks passed, numerical result emitted and analysis step successful.

## All source cells
| Bait | Previous fish strike | Records | Interaction | Duration valid (<300s) |
|---|---|---:|---:|---:|
| Empty | No | 37 | 15 | 10 |
| Empty | Yes | 13 | 8 | 8 |
| Full | No | 39 | 20 | 9 |
| Full | Yes | 24 | 22 | 16 |

65/113 interaction records; 48 missing duration, 22 duration >=300 s (den transport/cap per paper), 43 positive valid durations below 300 s. No imputing missing or capped values. The printed article's marginal descriptions and these raw proportions need not use the same weighting/estimand. Interactions and duration are not actual consumption.

## Whole-individual-label holdout
I intercept, B bait, C prior fish strike, BC both. Same support within each stage; individual-equal weighting, train-only normalization, fixed ridge .001/.01/.1. Initiation binary logloss 101 records/36 eligible labels; 34 varying bait, 22 varying cue. Duration log1p seconds MSE 21 records/9 eligible labels (of 43 valid duration records), 8 varying bait, 6 varying cue. Conditional selection and small sample limit duration generality. No p-values/CI, folds dependent. 
| Stage | Lambda | I | B | C | BC | Primary gain | Positive labels |
|---|---:|---:|---:|---:|---:|---:|---:|
| Initiation B−BC | .001 | .687876 | .664394 | .633390 | .621869 | .042525 | 25/36 |
| Initiation B−BC | .01 | .687876 | .664036 | .632253 | .620310 | .043725 | 25/36 |
| Initiation B−BC | .1 | .687876 | .664226 | .634715 | .621013 | .043214 | 25/36 |
| Duration C−BC | .001 | 1.068105 | .646328 | 1.201520 | .630442 | .571078 | 7/9 |
| Duration C−BC | .01 | 1.068105 | .645907 | 1.199999 | .630391 | .569608 | 7/9 |
| Duration C−BC | .1 | 1.068105 | .645533 | 1.186435 | .633920 | .552516 | 7/9 |

Both prespecified descriptive gates PASS. Primary .01 cue increment initiation +6.5848% (omission gains .036304–.058731); converse bait increment +1.8888%, 18/36 positive, fails analogous sign consistency. Duration bait increment +47.4674% (omission gains .455490–.667966); converse cue increment +2.4023%, 5/9 positive, omission range crosses zero. All means are score changes conditional on different baselines; no formal stage interaction, no equality or zero-effect claim. Joint model coefficient signs all positive in both stages; do not interpret correlated fits as independent evidence. Results preserve each score in JSON. Independent arithmetic audit 213 checks PASS.

## Biological scope
Social information adds transferable information about whether an octopus interacts with a structure; experimentally assigned resource presence adds substantial information about conditional interaction duration. Distinguish deciding to invest from deciding how long to invest. Prior strike was observed, not randomized; bait may itself induce fish strikes, and conditioning on interaction/cap can bias estimates. Held-out performance does not identify a causal mediation path, MVT threshold, net energy, individual food allocation or group benefit. Resource discovery and duration are two observable stages, not direct measurement of contributions and profits of all partners. The two gate results arise from the same original field experiment; not independent studies. No integrated manuscript. 
Full numerical receipt: octopus_cue_stage_20261208_summary.json.