# V27: Relative fish availability and seabird breeding performance across ecosystems

Frozen 2026-12-06 (Asia/Tokyo), after inspecting the published source, its schema,
normalization and admission counts, and before computing any v27 ecological
contrast or response-group mean. This is an explicit reanalysis of the Cury et
al. observations and published prey–breeding hypothesis. It is not independent
replication of the original study or preregistration before data collection.
The completed pike v25, whale v26 and earlier results remain fixed.

## Question and primary ecological support

Among the source's **five fish ecosystems**, how much higher or lower is
standardized seabird breeding performance in paired records with the supplied
fish index at or above its source-series mean than in records below that mean?

The primary support is selected for the user's fish–bird question, before effect
calculation. It comprises Benguela current, California current, Gulf of Alaska,
North Sea and Norwegian Sea: **17 source series, 12 bird-species labels, 448
printed records and 401 complete bird–prey pairs**. All seven source ecosystems
are a separately labelled contextual panel, including Scotia Sea and New Zealand.
The latter two concern krill; New Zealand measures a bird-derived availability
proxy rather than independently surveyed biomass. Do not pool them into the
primary fish claim or interpret a difference between panels as a fish–krill effect.

## Pinned source and transcription

Cury et al. (2011), *Global Seabird Response to Forage Fish Depletion—One-Third
for the Birds*, Science 334:1703–1706, DOI
[10.1126/science.1212928](https://doi.org/10.1126/science.1212928).
The author-deposited [paper and supplement](https://archimer.ifremer.fr/doc/00056/16770/14307.pdf)
contain the numerical data as semicolon-delimited text on physical PDF pages
46–51 (SOM pages 35–40).

- Original PDF: 1,045,144 bytes; SHA256
  `5c1f8840d3538a3034b660da3face5ab697ffb33597e24fef469b81bdaa031f1`.
- Admission-only factual transcription: 52,819 bytes; SHA256
  `59daf9b5c159d3b28535427b86a08fa508260110394405941d43c359767ee461`.
- All 488 printed records are retained for source admission: 438 complete pairs,
  50 incomplete records, 19 source series, 14 bird-species labels, seven ecosystems.
- Both fresh pdftotext-layout and independent PyMuPDF extraction recovered the
  same eight field strings for all 488 records, with no discrepancies. Page counts
  are 69, 86, 86, 86, 86 and 75. All physical page/line/record keys were checked.
- Fields: original year, bird z-score, prey z-score, ecosystem, plot color, bird
  species, prey-series label and source-series ID. Plot color is metadata only.
- One annotation correction is allowed: record 51, physical page 46 line 59,
  ends in quoted series ID `"3"` followed by a visually verified superscript 2.
  Remove only that out-of-field footnote marker, preserving the original line and
  decision. Do not change its year, either numeric observation or series ID.
- Preserve both Scotia records labelled 2004. Alaska series 13 and 14 each have
  three records per year for 1995–1999, representing three colonies; colony IDs
  are absent. Do not invent identities or reinterpret these as 15 distinct years.
- Only records with finite supplied bird and prey values enter contrasts. No
  interpolation, imputation, deduplication, additional date range, winsorization,
  response threshold or outcome-dependent exclusion. Stop on a malformed record
  or source/count mismatch. Retain incomplete record membership and missingness.

The full PDF is a local research input, not a redistributed repository artifact.
No CC license for its numerical table was verified. Preserve attribution and
source hashes; distribute the new analysis code, derived aggregate results and
audit/provenance. A source reader must reconstruct the table from the exact PDF
without requiring a redistributed verbatim table.

## Scale and endpoint

Use the **supplied z-scores**, without recentering after complete-case selection.
Zero represents the source-series mean used in the publication. Original raw
means, SDs and physical zeros are absent. Neither division by a z-score maximum
nor a new min–max transformation identifies original biomass/maximal biomass.
This analysis does **not** retest a physical one-third-biomass threshold.

Bird outcomes are standardized source breeding performance. Original outcomes
include differing fledging/colony-departure definitions and reconstructed early
puffin categories. A contrast is measured in source breeding-series SD units;
it is not chicks per nest, a percentage change, Hedges' g, or a causal effect.
The general observation unit is a paired record, not necessarily an independent
year or colony. Full-record standardization makes this retrospective.

## Primary statistic and aggregation

For every source series s, compute

`d_s = mean(bird_z | prey_z >= 0, s) - mean(bird_z | prey_z < 0, s)`.

Positive d_s means higher standardized breeding performance among records with
at-or-above-source-mean prey availability. All 19 series have at least five
complete records on each side of the original zero; require this prechecked
support. There are no exact zero prey values, but the >= boundary is fixed.

For ecosystem e, `d_e` is the unweighted mean of its source-series contrasts.
The primary statistic is the unweighted mean of `d_e` across the five fish
ecosystems. Thus a longer time series, more bird series or more complete rows
does not give an ecosystem more primary weight. The seven-ecosystem contextual
statistic uses the same definition and all seven ecosystems.

Retain both group counts and means, every signed series contrast, ecosystem
counts/contrasts, the scope mean, minimum and maximum ecosystem contrast, and
positive/negative/zero ecosystem counts. Also report all leave-one-ecosystem-out
means within each scope and their range. Those leave-one-out means are arithmetic
descriptive sensitivity summaries, not refits or independent validation folds.

Do not compute row-iid standard errors, population confidence intervals, p-values,
row bootstraps or a significance gate. Do not select a more favorable subset or
threshold. No curve, regression, lag, forecast, diet-overlap or extra feature
model is included in v27.

## Fixed shared-prey weighting sensitivity

The ten prechecked source-series families are
`[1], [2], [3], [4], [5,6,7,8], [9,10,11], [12], [13,14], [15,16,17], [18,19]`.
Each family lies in one ecosystem. The five fish ecosystems contain eight of
these families. Their definition follows exact shared source prey values and
the admission-only overlap audit, not ecological contrast results.

Within each family, group complete pairs by **original integer year and exact
printed prey z-score token**. Average the available bird z-scores in each group;
then compute above-zero minus below-zero means with each exposure group weighted
equally. Average family contrasts equally within ecosystem, then ecosystems
equally within the selected scope. Save group member record IDs and observed
member counts. Do not round the prey token or restandardize either variable.

Before aggregation, check all prey-present source records for duplicate
`(source_series_id, year, exact prey token)` keys and stop on a collision. Admission
found none, including incomplete-response records. No numerically equal prey
values with different tokens occur within a family/year. This preserves both
Scotia 2004 records as different exposures and keeps the three Alaska values
per year distinct without recovering absent colony identities.

Expected complete-response exposure-group totals: **189 in the fish panel**
(eight families) and **226 in all seven ecosystems** (ten families). These are
not independent ecological replicate counts. Some group means have fewer bird
responses because of missingness. Related but differently standardized underlying
prey trajectories remain across Benguela series and North Sea families. This is
a specified weighting sensitivity, not complete removal of shared-prey dependence.

## Execution, outputs and scientific boundary

Commit this specification and admission receipt before implementing/scoring.
Review the parser and aggregation on small synthetic cases, commit reviewed
implementation before the single source-data execution, then independently
reconstruct all saved aggregates without changing the original data or protocol.
Refuse to overwrite completed outputs. Save source/analysis/protocol hashes,
software versions, source membership and all frozen scope/weighting results.

The paper already established prey–breeding associations using these selected
observations. V27 quantifies a transparent ecosystem-balanced relative-availability
contrast and its sensitivity to shared prey records; it does not claim discovery
of that relationship or independent reproduction of an absolute biomass threshold.
The five fish ecosystems are not a random global sample. Geographic recurrence
within this compilation does not identify fish-school dynamics, actual predation
rates, tidal/diel mechanisms, fisheries interventions or a universal law.
