# V27 source admission and macro ecological scope

Audit date: 2026-12-06 (Asia/Tokyo). This document records source facts and
admission decisions made before the new ecological contrasts. The frozen
[analysis](CURY_V27_FREEZE.md) selects five fish ecosystems as primary; the
seven-ecosystem source is contextual. Earlier completed results are not rerun.

## 1. Directly paired fish and bird observations were recovered

Cury et al. (2011), [Science DOI 10.1126/science.1212928](https://doi.org/10.1126/science.1212928),
has an [official author-deposit record](https://archimer.ifremer.fr/doc/00056/16770/)
and an advertised [PDF containing the paper and full supplement](https://archimer.ifremer.fr/doc/00056/16770/14307.pdf).
Ordinary public access returned HTTP 200. The 1,045,144-byte PDF has SHA256
`5c1f8840d3538a3034b660da3face5ab697ffb33597e24fef469b81bdaa031f1`.

The supplement prints the actual semicolon-delimited numerical table on physical
pages 46–51 (SOM pages 35–40). Two independent extraction engines, pdftotext-layout
and PyMuPDF, recovered all eight source fields for all 488 records, with zero
field or provenance discrepancies. The physical page counts are 69, 86, 86, 86,
86 and 75. The factual admission-only transcription is 52,819 bytes, SHA256
`59daf9b5c159d3b28535427b86a08fa508260110394405941d43c359767ee461`.

| Ecosystem | Series | Printed records | Complete pairs | Prey measure in the source |
|---|---:|---:|---:|---|
| Benguela current | 3 | 69 | 54 | Combined anchovy and sardine biomass |
| California current | 3 | 75 | 72 | Juvenile rockfish abundance index |
| Gulf of Alaska | 2 | 30 | 29 | Fish density, three colonies over five years |
| North Sea | 7 | 180 | 177 | Sandeel biomass series |
| Norwegian Sea | 2 | 94 | 69 | Age-0 herring abundance |
| Scotia Sea | 1 | 21 | 21 | Acoustic krill biomass |
| New Zealand | 1 | 19 | 16 | Proportion of sampled adult gulls regurgitating krill |
| All | 19 | 488 | 438 | Heterogeneous abundance/availability measurements |

The fish panel comprises five ecosystems, 17 series, 12 bird labels, 448 printed
records and 401 complete pairs. The two additional krill systems account for
37 complete pairs. No record-level ecological contrast was inspected to select
the fish scope. The choice follows the user's fish–bird objective and the source
measurements. All source records remain represented in admission, including 50
incomplete records. The exact [pre-fit admission receipt](cury_v27_admission_prefit.json)
retains series counts, year labels, side-of-zero support and overlap diagnostics.

## 2. The supplied scale determines the admissible question

The paper standardized each original time series by subtracting its mean and
dividing by its SD. Those raw means, SDs and physical observations are absent
from the printed global table. A supplied prey value of zero therefore means
the original source-series average; it does not mean no fish or one-third of
maximum biomass. Complete-case selection does not authorize a new recentering.

The frozen question compares standardized breeding performance between records
above and below that original mean. It does not reconstruct a fish-management
threshold. The original article already investigated prey–breeding relationships,
saturation and thresholds, so the new comparison is explicitly a reanalysis.

Breeding outcomes also differ in their original units and observation stages,
including fledgling output, chick departure in murres, and some reconstructed
early puffin categories. The contrast is in each source breeding-series SD
units. It is not a common number of chicks, a percentage change or a causal
effect of adding fish.

## 3. Source identity and shared exposures

Record 51 on physical page 46 ends with a quoted source-series ID `"3"` and a
superscript 2 outside the field. Visual inspection and PDF font spans confirm
that the annotation uses approximately 4.23-point type, compared with 6.60-point
record type, on a raised baseline. Only the annotation is removed for parsing;
all eight source values and the original line are preserved in the audit.

Scotia series 1 contains two different observations labelled 2004. Both remain
unchanged. Alaska series 13 and 14 contain three records for every year from
1995 to 1999. Table S1 describes three colonies, but the numerical table omits
their identities. No identity or date is inferred from row order.

Shared-prey families are fixed as `[1]`, `[2]`, `[3]`, `[4]`, `[5,6,7,8]`,
`[9,10,11]`, `[12]`, `[13,14]`, `[15,16,17]`, and `[18,19]`. Exact source year
and printed prey token identify matching records within those families. There
are no duplicate such keys within a single source series, and no numerically
equal values with different tokens within a family/year. Alaska's three annual
values remain distinct; the two Scotia 2004 values likewise remain distinct.

The fixed sensitivity has 189 complete-response exposure groups in the fish
panel and 226 in all seven ecosystems. These are not independent replicate
counts. Differently normalized related prey histories remain in Benguela and
North Sea, and missing bird responses change some exposure means' composition.
The sensitivity changes weighting and reduces exact repeated exposure counting;
it does not establish complete statistical independence.

## 4. Other macro candidates: distinguish availability from suitability

### Global breeding success, BCO-DMO 985565

The [BCO-DMO source](https://www.bco-dmo.org/dataset/985565),
[DOI 10.26008/1912/bco-dmo.985565.1](https://doi.org/10.26008/1912/bco-dmo.985565.1),
advertises an original CSV under CC BY 4.0. Its normal advertised download
returned HTTP 200; 819,408 bytes, SHA256
`1f1f7c0b6aeb4d9f4ae5288edea9b668666fcbc25bfa93c607229ec9d317c6e3`.
The actual file has 6,602 rows, 202 site-by-original-species-label series, 87
sites, 77 original species labels and 67 distinct accepted-name/AphiaID values.
Actual year labels span 1964–2022. These different taxonomy counts should not
be silently substituted for each other or for the publisher's species count.

Its eleven fields describe year, site, coordinates, bird taxonomy, breeding
success and sample size. It contains no prey measurement. It is a promising
future demographic resource, but does not independently supply the paired
fish–bird abundance contrast required here. No ecological analysis was run on it.

### Killeen et al. northern-hemisphere study

[Killeen et al. 2025](https://doi.org/10.1038/s43247-025-02717-z) points to
[author code and data](https://github.com/hjkilleen/seabirds-northern-hemisphere),
inspected at commit `4e50987a34439cc9fc0ec22445d866c43f8c0893`. The advertised
inventory includes northern breeding records, compiled prey records and ocean
variables. Its repository license is CC BY-NC-ND 4.0, not the BCO-DMO source's
CC BY 4.0. No raw prey workbook or ecological effect was analyzed for v27. A
future resource-overlap/synchrony question would require its own measurement,
taxonomic-match and dependency audit; diet overlap is not annual fish biomass.

### Other bounded candidates

Saraux et al. [Mendeley source 10.17632/5bb8nhb6hr.1](https://data.mendeley.com/datasets/5bb8nhb6hr/1)
advertises a 33,390-byte `Data_downloaded.csv` under CC BY 4.0. Its advertised
download returned HTTP 502; no alternate route was attempted and no numerical
schema was verified. Its mortality/consumption endpoint also differs from bird
breeding performance. No result is inferred from its unavailability.

The existing [Cook Inlet source](https://doi.org/10.5066/P961LWWE) contains verified
annual acoustic fish records and advertises bird nesting productivity. A new
attempt to acquire the latter did not yield a verified local file; its response
status was not retained, so access is neither labelled successful nor denied.
No retry was made. A valid colony mapping and actual breeding table would still
be needed, and the immediate 2016–2019 comparison would have at most eight
colony-year exposure units. Original Piatt 2007 observations contribute to Cury's
Alaska component and cannot serve as independent confirmation of it.

## 5. Project connection and attribution

The inspected current checkout contains no earlier Cury/Piatt-2007/Killeen/985565
analysis. That search is not a claim to have exhausted all historical branches.
Earlier NPPSD work lacks direct fish abundance, while the completed penguin,
pike and whale studies address other endpoints and observation scales. V27 adds
a source in which fish-resource indices and avian reproduction are directly
paired across multiple ecosystems; it does not estimate a tidal/diel pathway
or connect those scales through a newly fitted causal model.

The Cury PDF states AAAS copyright and does not establish a separate CC data
license. The full PDF and full verbatim table remain local research inputs.
Repository outputs contain the new code, derived aggregates and provenance,
with original authors and source cited. This source has not been relabelled
CC BY or CC0.
