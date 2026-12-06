# V24 source admission audit

Audit date: 2026-12-06 (Asia/Tokyo). This document records source acquisition, measurement definitions, sampling units, and admission decisions made before the V25 analysis. It contains no fitted ecological effects. An unavailable file, missing join key, or unsuitable measurement is a source limitation, not evidence of an ecological null.

## Decisions

| Source | Verified acquisition | Measurement correspondence | Decision |
|---|---|---|---|
| Pike–shiner, Jolles et al. | Six advertised files acquired; sizes and SHA256 verified | Fish records within attack attempts, with target/capture outcomes and spatial/movement variables | Admit as the main V25 source, subject to event-key and denominator checks |
| Akiyama et al. 2019 | Two original PLOS XLSX files, HTTP 200; contents read | Relative prey index and observed behavior within a dive; four whales | Retain as a limited supporting source; no macro generalization |
| Savoca et al. 2021 | Author GitHub CSV/XLSX/RData files acquired; code inspected | Behavior at deployment/dive level, but prey density joined by species × region | Do not admit as matched event/deployment prey–behavior data |
| Lower Cook Inlet, USGS | CSV and metadata verified | Fish acoustic index by spatial segment/depth stratum; year only | Do not event-match to NPPSD from this release |
| Marlin, Pacher et al. 2024 | Landing page and variable documentation read; original data request returned HTTP 403 | Metadata describes school size/movement and attack/capture records | Stop at metadata-only; no data admission |

## 1. Pike–shiner: admitted for V25

Source: [Mendeley Data, DOI 10.17632/bszk9ztryp.1](https://data.mendeley.com/datasets/bszk9ztryp/1), *Data for: Both Prey and Predator Features Determine Predation Risk and Survival of Schooling Prey*. License: CC BY 4.0.

The final acquisition used the public page's advertised anonymous file-list request and advertised public download links. The verified final record is `v24_work/source_pike/prey_source_v24c.json`, with the advertised inventory in `advertised_files.json`. This final acquisition supersedes the earlier metadata-only pike status in `v24_work/source/prey_source_v24.json`.

| File | Bytes | Data rows | SHA256 |
|---|---:|---:|---|
| `data README.txt` | 7,885 | — | `0f9068dc81e47e3d97e3418113b2ade26fd7103d7ffe95881de54d63b80db3a1` |
| `final_fig1dat.csv` | 30,190 | 492 | `5eea370c31110f7214928fb83454890b39e33fbb4e1a7d72154123993e2b4ae4` |
| `final_fig3dat.csv` | 3,942 | 41 | `90f8fd509aa809935f3374993da21bd3aa15f6aee259db0b6381e638baab3295` |
| `final_movedat.csv` | 1,822,452 | 5,201 | `c4a63140e9b8634ede916bb2ec94f524e90b5ef15fa78b151d2b5225b4107e66` |
| `final_reltoselfdat.csv` | 24,102 | 968 | `8ff1a8e0ef9ceb99fd163f562ff4c4e0d80bdf0a1e2480ba87db6fdea69dda5f` |
| `final_sizedat.csv` | 158,574 | 4,542 | `b98769164e2259b6e55dc8563ce800a81485fbe4cd32536b43cc69dbf4a72fef` |

`final_movedat.csv` contains `batch`, `trial`, `attempt`, `pike`, fish `id`, `target`, and attack `success`. Candidate predictors include group spacing/polarization, relative cluster size, hull/Voronoi measures, and predator-relative position. The table also contains predator and centroid records: 5,201 rows must not be described as 5,201 independent attacks. Target selection among available fish and capture success among attacks require distinct denominators. Event keys, target labels, filters, and repeated predator/trial structure belong in the V25 analysis audit.

The README calls the full attack table `final_attackdata.csv`; the advertised release supplies `final_movedat.csv` with the corresponding attack fields. Preserve that naming discrepancy in provenance. Figure-specific tables are not automatically additional independent samples. Acquisition establishes suitability for an attack-level analysis; it does not establish a broad geographic or ecosystem effect.

## 2. Akiyama 2019: supporting source only

Paper: [10.1371/journal.pone.0211138](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0211138). The article is published under CC BY and links these original supplements:

- [S1 observed dive table](https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0211138.s003&type=supplementary): 29,832 bytes; SHA256 `4067333e9e3a4844bfae1f4dc33740e1a3760731c82a749af116c287b66d6e4f`.
- [S2 timings and calculated energy quantities](https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0211138.s004&type=supplementary): 24,410 bytes; SHA256 `5e43971fe5f31a6194aa6c6739eee17763ba199eee9bdfc2d90542662bf2d77c`.

Local copies are `prey_candidate_audit/akiyama2019_s003.xlsx` and `akiyama2019_s004.xlsx`. Both returned HTTP 200 and were parsed as XLSX.

S1 has 578 dives and six populated fields: lunge count, maximum depth, maximum prey-density index (IPD), feeding duration, other-animal presence, and whale ID. ID counts are WhB13=127, WhB14=187, WhC14=252, WhE14=12. The denominator includes 327 zero-lunge dives and 251 feeding dives; counts for one/two/three/four lunges are 181/51/17/2. Maximum depth ranges from 3.75 to 35 m. No dive ID or timestamp is supplied.

IPD is a per-second video prey-object count normalized by unobscured image area. Lunge timing comes from accelerometer stroking with video validation. The paper excludes near-surface IPD affected by bubbles and limits usable dives to shallow, adequately lit footage. The prey is krill, at one Icelandic bay in 2013–2014. Camera orientation and visibility constrain interpretation; IPD is not absolute biomass or school geometry.

Maximum IPD is not algebraically calculated from feeding duration. However, S1 provides a within-dive maximum, not a verified pre-lunge exposure. Longer observation may increase the sampled maximum, and feeding can alter the prey field; these are inference limits. S2 energy quantities sum IPD over feeding intervals and must not be treated as independent capture measurements in a density-effect analysis.

Unresolved audit details: S1 contains 19 other-animal-positive feeding dives, whereas the article reports 12; both agree on 232 negative feeding dives. There are 48 repeated six-field rows, all among zero-lunge dives. Without event identifiers, do not automatically deduplicate them. Four whales support only a limited within-study comparison.

## 3. Savoca 2021: aggregation prevents event-level admission

Paper: [10.1038/s41586-021-03991-5](https://www.nature.com/articles/s41586-021-03991-5). Author source: [mssavoca/prey_consumption_paper](https://github.com/mssavoca/prey_consumption_paper), audited at commit `7e24e30619661b03e7a8d0faeb32adcddf5ec9ac`.

Actual files inspected include the 389-byte `KrillData_Scaling_paper.csv`, deployment lunge-rate CSV, dive-information CSV, and 388,998-byte `TAG GUIDE_5.27.20.xlsx`. The workbook's Tag Audit has 518 rows and 63 columns. Three small rate RData files were downloaded (30,543; 28,880; 1,168 bytes); their internal objects were not parsed, and their use was assessed from the R code.

The density table has exactly seven species × region rows, all with numeric biomass estimates; only four include bout biomass. Published code joins density to behavior by `SpeciesCode` and `region`. Tag-level `PreyMap`/`FeedVid` flags do not supply numerical prey density or geometry. Deployment counts therefore cannot be treated as independent matched prey-density observations.

Consumption is calculated using density, engulfment volume, and feeding activity. Regressing that derived consumption on density would be mathematically coupled. No encompassing repository LICENSE was found; the workbook's provider information includes instructions to contact data providers. Public accessibility alone does not resolve every linked source's reuse terms.

## 4. Cook Inlet: verified prey field, missing event time

Source: [USGS release 10.5066/P961LWWE](https://doi.org/10.5066/P961LWWE), Child Item 3, *Hydroacoustic Survey Data from Lower Cook Inlet, Alaska*, version 3.0 (January 2024), item `66216789d34e7eb9eb7f95de`.

Files under `v24_work/source/cook_inlet/` are verified in `v24_work/source/prey_source_v24.json`:

- `seabirdColony_hydroacousticSurvey_lowerCookInlet.csv`: 469,215 bytes; SHA256 `ea1442a4a8de065eb1601e672a577fbd05568e49f8d854edfbfaca26b19859df`.
- `seabirdColony_hydroacousticSurvey_lowerCookInlet_metadata.xml`: 20,999 bytes; SHA256 `4b4c8ceab64d45b22d0c7c1494d7059ec8c90abce6c96da7d7482f865a77b6d3`.

The CSV has 10,161 rows and exactly six fields: `Year`, `Transect`, `Stratum`, `ABC`, `Lat`, `Long`. Metadata describes fish-classified acoustic area backscatter aggregated over 500 m transect segments and shallow/deep strata, around two seabird colonies. ABC is an acoustic quantity proxy, not a recorded capture outcome or direct fish-school geometry. Metadata states no access/use constraints and requests citation.

No day, time, or contemporaneous predator-event identifier is supplied. Year and coordinates alone cannot establish simultaneous NPPSD prey–predator observations. Do not manufacture an event match or transfer an annual prey value to individual feeding events. The file remains potentially useful for a separately specified spatial/annual question.

## 5. Marlin 2024: metadata-only, access stopped

Source: [Dryad 10.5061/dryad.5x69p8dc9](https://datadryad.org/dataset/doi:10.5061/dryad.5x69p8dc9); associated paper [10.1111/1365-2435.14638](https://doi.org/10.1111/1365-2435.14638).

The documentation describes school/sequence IDs, estimated school size, mobile/stationary state, attack timing, capture, isolated-prey capture, and observation interruption. A trajectory file additionally describes school motion. These variables are promising, but contents and analysis denominators are unverified.

The advertised behavior-file endpoint, `https://datadryad.org/downloads/file_stream/3360464`, was requested once through normal public access and returned HTTP 403. Acquisition stopped; no alternate route or access-control bypass was attempted. No ecological analysis or claim of verified data availability follows. Dataset-specific reuse terms were not independently confirmed.

## Interpretation boundary

The source audit advances the project by identifying an acquired, documented event-level source for V25. It does not replace the completed V23 result, convert missing data into a null result, or establish that fish quantity or school structure dominates ecological outcomes. Those claims require their own correctly defined analyses and sampling scope.
