# V26 source eligibility update

Audit date: 2026-12-06 (Asia/Tokyo). This bounded source audit extends
[V24_SOURCE_ADMISSION.md](V24_SOURCE_ADMISSION.md) and supports the separate
[WHALE_V26_FREEZE.md](WHALE_V26_FREEZE.md). It records access and measurement
eligibility, not new ecological effects. Completed pike v25 and earlier results
remain fixed. No denied route was retried and no raw fin-whale file is
redistributed here.

## Decisions

| Source | Actual access and measurement | Decision for V26 |
|---|---|---|
| Friedlaender et al., fin whales | Public CSV acquired, but only individual tag, lunge rate and mean depth; no prey measurements | Not admitted for paired prey–behavior analysis |
| Handley et al., gentoo penguins | Public metadata and paper verified; advertised observation archive returned HTTP 403 | Not admitted; original observation schema remains unverified |
| Akiyama et al., humpback whales | Previously acquired original S1 workbook; prey index and lunge count on the same 578 source dive rows from four whales | Admit for the narrowly specified supporting V26 comparison |

Neither new candidate provides an admitted macroecological fish–bird dataset.
Source unavailability or missing measurements are not ecological null results.

## 1. Fin whales: available behavior table lacks the paired prey field

Primary paper: Friedlaender et al., *The advantages of diving deep: Fin whales
quadruple their energy intake when targeting deep krill patches*,
[DOI 10.1111/1365-2435.13471](https://doi.org/10.1111/1365-2435.13471).
The paper reports 29 tagged whales across several regions; concurrent krill
mapping covers a subset of 11 California deployments, with prey observations
restricted to within 1 km and 10 minutes of whales. The larger geographic scope
of all tag deployments is not geographic replication of the paired prey subset.

The paper's [Stanford repository page](https://purl.stanford.edu/fh584sg8391)
returned HTTP 200. Its advertised
[IIIF manifest](https://purl.stanford.edu/fh584sg8391/iiif/manifest) also returned
HTTP 200 and listed one file:

- [finlungeRate.csv](https://stacks.stanford.edu/file/fh584sg8391/finlungeRate.csv):
  HTTP 200, **763 bytes**, **29 data rows**.
- SHA256: `1992bf502f4ecf86a26ebf2c2cb673f0f6f9a800d112c24eef9e1fe57c612f37`.
- Exact columns: `tag`, `Lungerate`, `avgdepth`.

There is no prey density, prey-patch depth or configuration, event time,
coordinate, or prey–behavior join key in this table. It could describe an
individual-level depth–lunge-rate association, but cannot identify the added
information from prey quantity or configuration conditional on predator behavior.
The paper's 11-whale concurrent prey data must not be described as acquired.

The inspected landing page and manifest provide generic Stanford use conditions,
not a verified dataset-specific open license. The paper also refers to Office of
Naval Research data-sharing conditions. The CSV was inspected in memory; it is
not copied into this repository. No alternative unadvertised file was sought.

## 2. Gentoo penguins: relevant annotations advertised, acquisition stopped

Primary paper: Handley et al. (2018), *Behaviourally mediated predation avoidance
in penguin prey: in situ evidence from animal-borne camera loggers*,
[DOI 10.1098/rsos.171449](https://doi.org/10.1098/rsos.171449);
[author-institution PDF](https://mapru.mandela.ac.za/apex/media/Store/images/Arcticles/Handley-et-al-2018.pdf).
The [Dryad landing page](https://datadryad.org/dataset/doi:10.5061/dryad.5247q)
returned HTTP 200 and its structured metadata specifies **CC0**.

The advertised `HandleyJM_2017_PenguinPrey_SuppData_RSOS.zip` is displayed as
**50.22 MB**. Its description lists `GNP_FLK_CAM_PreyDetail.Rdata`, analysis code
and example annotation/device-merging files. The exact advertised
[archive endpoint](https://datadryad.org/downloads/file_stream/5677) received one
ordinary GET and returned **HTTP 403**. Acquisition stopped there: no retry,
alternate route, credentials or access-control bypass. No archive hash, internal
columns, original event keys or analytic denominators were verified from bytes.

The independently advertised [Figshare supplement metadata](https://api.figshare.com/v2/articles/6882047)
describes `rsos171449_si_003.csv`, **1,537 bytes**, provider MD5
`f8987bd19097760e7db28071a4e73980`, under **CC BY 4.0**. It is a behavioral
category dictionary, not the observed records, and cannot replace the archive.

The paper reports usable footage from **31 birds at two Falkland colonies**
(Bull Roads 14, Cow Bay 17), **35.6 hours** in December 2013, and **1,932 attempted
prey captures**, including 375 small-fish attempts. Capture success was not
consistently discernible. The configuration contrast concerns **44 lobster-krill
swarms encountered by five birds**: 16 loose and 28 tight aggregations. Thus,
even if the archive becomes available, this is not a 31-bird fish-school
configuration experiment or a broad geographic comparison.

Original annotations could potentially support an attack-initiation comparison
conditional on observed encounters, prey class, bird and dive state. That requires
verified encounter denominators and recording support, which are not established
by the metadata alone. Attempts must not be relabeled successful captures, and
categorical aggregation must not be relabeled independently measured biomass.

## 3. Akiyama support: four whales, contemporary observations within dives

Reuse the previously acquired original source, without redownload:
[Akiyama et al. 2019](https://doi.org/10.1371/journal.pone.0211138), CC BY,
[S1 workbook](https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0211138.s003&type=supplementary).
Exact local source: `whale_v26_source/akiyama2019_s003.xlsx`, **29,832 bytes**,
SHA256 `4067333e9e3a4844bfae1f4dc33740e1a3760731c82a749af116c287b66d6e4f`.

The six-field table contains **578 source dive records**: WhB13=127, WhB14=187,
WhC14=252 and WhE14=12. There are **251 feeding** and **327 zero-lunge** dives.
The recorded prey is **krill**, the depth is the whale's **realized maximum dive
depth**, and maximum IPD is a camera-derived prey-object index within the same
dive. These are not fish-school biomass, independently measured prey-layer depth,
or verified pre-feeding exposures. There are no original dive IDs or timestamps.

Clarification of the V24 repeated-row wording: **16 repeated-value patterns
contain 64 records, with 48 extra copies beyond the first occurrence of each
pattern**. The 48 figure is not the total membership of repeated patterns.
Without event identifiers, identical six-field values do not prove duplicate
dives. Preserve all 578 records and source worksheet row numbers; worksheet
order is not a time series.

V26 therefore asks only whether the observed maximum prey index adds
contemporaneous information about any lunge in a dive beyond realized maximum
depth, withholding one entire whale at a time. Follow the frozen models and
weights; with four whales, report individual signed gains without a population
confidence interval or p-value gate. Do not use feeding duration, the discrepant
other-animal flag or S2 energy quantities constructed from IPD as predictors.

The four whales represent one Icelandic bay and selected shallow dives with
usable imagery. Visibility, camera orientation, observation duration and feeding
itself can influence the prey index. Any V26 result is a supporting within-study
classification result, not future behavioral prediction, a causal prey-density
effect, a fish–bird mechanism or macroecological progress.
