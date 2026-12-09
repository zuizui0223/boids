#!/usr/bin/env python3
"""Frozen, descriptive Cury v27 aggregation; importing this module does no analysis.

The CLI reads the pinned author PDF locally using pdftotext -layout. It writes
derived aggregates and membership/provenance, never the complete numerical table.
No model, inference interval, resampling, recentering or threshold search is used.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from decimal import Decimal
import hashlib
import io
import json
import math
from pathlib import Path
import platform
import re
import subprocess
from typing import Iterable, Mapping, Sequence


SCHEMA_VERSION = 1
ANALYSIS_ID = "cury_v27"
IMPLEMENTATION_VERSION = "1.0.0"
PROTOCOL_FREEZE_COMMIT = "0ba25f725dc3525b0d8ab8fb838c421dc9037aa4"
PROTOCOL_SHA256 = "45d3ac4684c0c05961ab70c8bada67be337e80c35d864323532a58cbf1ab0b37"
ADMISSION_PREFIT_SHA256 = "28c786dec5a656c4b74944eaea9c1c738f6ed9c82bdc8619e82c7311bf6d19dd"
SOURCE_SHA256 = "5c1f8840d3538a3034b660da3face5ab697ffb33597e24fef469b81bdaa031f1"
SOURCE_BYTES = 1045144
CANONICAL_FIELD_ROWS_SHA256 = "b91bfd067a7ce04515eb383d57a9bf99a26fbd764a723be0d23b0996230f478a"
SOURCE_URL = "https://archimer.ifremer.fr/doc/00056/16770/14307.pdf"
SOURCE_PAGES = (46, 47, 48, 49, 50, 51)
PAGE_RECORD_COUNTS = (69, 86, 86, 86, 86, 75)
FISH_ECOSYSTEMS = (
    "Benguela current", "California current", "Gulf of Alaska", "North Sea", "Norwegian Sea",
)
ALL_ECOSYSTEMS = tuple(sorted((*FISH_ECOSYSTEMS, "New Zealand", "Scotia Sea")))
FAMILIES = ((1,), (2,), (3,), (4,), (5, 6, 7, 8), (9, 10, 11), (12,),
            (13, 14), (15, 16, 17), (18, 19))
SCOPES = {"fish_primary": FISH_ECOSYSTEMS, "all_context": ALL_ECOSYSTEMS}
WEIGHTINGS = ("equal_series", "shared_exposure")
MINIMUM_SIDE_COUNT = 5
SOURCE_FIELDS = ("year", "bird_z", "prey_z", "ecosystem", "plot_color",
                 "bird_species", "prey_series_label", "source_series_id")
ANNOTATED_SOURCE_LINE = (
    '"1994";"2.09971226149545";"-0.862536972858416";"Benguela current";'
    '"dark blue";"Cape Gannet";"Sardine_anchovy_w_agulhas.1";"3"2'
)
ANNOTATION_DECISION = (
    "superscript footnote marker 2 after eighth quoted field; "
    "verified visually on physical PDF page 46"
)
INTRO_LAYOUT_POSITIONS = frozenset((46, line) for line in range(5, 9))
NUMERIC_TOKEN = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z")


class ProtocolError(ValueError):
    """An input or output would violate the frozen analysis contract."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ProtocolError(message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def numeric_token(token: str, context: str) -> float | None:
    if token == "NA":
        return None
    require(NUMERIC_TOKEN.fullmatch(token) is not None, f"Invalid numeric token: {context}")
    value = float(token)
    require(math.isfinite(value), f"Nonfinite supplied value: {context}")
    return value


@dataclass(frozen=True)
class SourceRecord:
    source_record_index: int
    source_pdf_page: int
    source_page_line: int
    fields: tuple[str, ...]
    annotation_corrected: bool = False

    @property
    def year(self) -> int:
        return int(self.fields[0])

    @property
    def bird_z(self) -> float | None:
        return numeric_token(self.fields[1], "bird_z")

    @property
    def prey_z(self) -> float | None:
        return numeric_token(self.fields[2], "prey_z")

    @property
    def prey_token(self) -> str:
        return self.fields[2]

    @property
    def ecosystem(self) -> str:
        return self.fields[3]

    @property
    def bird_species(self) -> str:
        return self.fields[5]

    @property
    def source_series_id(self) -> int:
        return int(self.fields[7])

    @property
    def complete(self) -> bool:
        return self.bird_z is not None and self.prey_z is not None

    @property
    def prey_category(self) -> str:
        value = self.prey_z
        return "missing" if value is None else ("at_or_above_zero" if value >= 0 else "below_zero")


def parse_record_line(line: str, *, record_index: int, pdf_page: int, page_line: int) -> SourceRecord:
    """Strict eight-field parser with exactly one location-and-text-specific correction."""
    line = line.strip()
    corrected = False
    if line == ANNOTATED_SOURCE_LINE:
        require((record_index, pdf_page, page_line) == (51, 46, 59),
                "Verified annotation appeared at an unexpected source location")
        line = line[:-1]
        corrected = True
    try:
        parsed = next(csv.reader([line], delimiter=";", strict=True))
    except csv.Error as exc:
        raise ProtocolError(f"Malformed record {record_index} on PDF page {pdf_page}") from exc
    require(len(parsed) == 8, f"Record {record_index}: expected exactly eight fields")
    require(all('"' not in token and "\n" not in token and "\r" not in token for token in parsed),
            f"Record {record_index}: unexpected quote or newline in a field")
    reframed = ";".join("NA" if i in (1, 2) and token == "NA" else f'"{token}"'
                        for i, token in enumerate(parsed))
    require(reframed == line, f"Record {record_index}: unexpected field quoting or trailing annotation")
    require(re.fullmatch(r"[0-9]{4}", parsed[0]) is not None, "Source year is not a four-digit integer")
    require(re.fullmatch(r"[1-9][0-9]*", parsed[7]) is not None, "Invalid source series ID")
    require(all(parsed[i] for i in (3, 4, 5, 6)), "Missing source categorical field")
    numeric_token(parsed[1], f"record {record_index} bird_z")
    numeric_token(parsed[2], f"record {record_index} prey_z")
    require(record_index > 0 and pdf_page > 0 and page_line > 0, "Invalid physical source identity")
    return SourceRecord(record_index, pdf_page, page_line, tuple(parsed), corrected)


def parse_layout_text(text: str, *, pages: Sequence[int] = SOURCE_PAGES) -> tuple[list[SourceRecord], dict]:
    """Read the numerical-table pages; reject unrecognized nonempty content."""
    require(bool(pages) and len(set(pages)) == len(pages), "Invalid PDF page selection")
    physical_pages = text.split("\f")
    require(max(pages) <= len(physical_pages), "PDF text is missing required table pages")
    records: list[SourceRecord] = []
    counts = []
    for page in pages:
        count = 0
        for line_number, line in enumerate(physical_pages[page - 1].splitlines(), start=1):
            stripped = line.strip()
            if not stripped:
                continue
            if line_number == 1 and stripped.isdigit():
                continue
            # The pinned PDF has four introductory lines here. Preserve the
            # layout rule without redistributing that copyrighted paragraph.
            if (page, line_number) in INTRO_LAYOUT_POSITIONS and not (stripped.startswith('"') or ";" in stripped):
                continue
            require(stripped.startswith('"') or ";" in stripped,
                    f"Unexpected text on data page {page}, line {line_number}")
            records.append(parse_record_line(stripped, record_index=len(records) + 1,
                                             pdf_page=page, page_line=line_number))
            count += 1
        require(count > 0, f"No numerical records on data page {page}")
        counts.append(count)
    corrections = [{
        "source_record_index": r.source_record_index, "source_pdf_page": r.source_pdf_page,
        "source_page_line": r.source_page_line, "original_line": ANNOTATED_SOURCE_LINE,
        "parsed_line": ANNOTATED_SOURCE_LINE[:-1], "decision": ANNOTATION_DECISION,
    } for r in records if r.annotation_corrected]
    return records, {"physical_pdf_pages": list(pages), "records_per_page": counts,
                     "annotation_decisions": corrections}


def family_membership(families: Sequence[Sequence[int]]) -> dict[int, str]:
    result = {}
    for index, members in enumerate(families, start=1):
        require(bool(members), "Empty exposure family")
        for series in members:
            require(series not in result, "Source series belongs to multiple exposure families")
            result[series] = f"f{index:02d}"
    return result


def validate_identities(records: Sequence[SourceRecord], families: Sequence[Sequence[int]]) -> dict[int, str]:
    require(bool(records), "No source records")
    ids = [r.source_record_index for r in records]
    require(len(ids) == len(set(ids)) and all(i > 0 for i in ids), "Duplicate or invalid source record identity")
    family_for = family_membership(families)
    require(set(family_for) == {r.source_series_id for r in records}, "Exposure families do not partition source series")
    per_series_metadata: dict[int, tuple[str, ...]] = {}
    per_family_ecosystem: dict[str, str] = {}
    seen_keys = set()
    numeric_keys: dict[tuple[str, int, Decimal], str] = {}
    for r in records:
        sid = r.source_series_id
        family = family_for[sid]
        metadata = r.fields[3:7]
        require(per_series_metadata.setdefault(sid, metadata) == metadata, "Source series has inconsistent categorical metadata")
        require(per_family_ecosystem.setdefault(family, r.ecosystem) == r.ecosystem,
                "Exposure family crosses ecosystems")
        # Calling both properties rejects nonfinite values even on incomplete rows.
        r.bird_z
        prey = r.prey_z
        if prey is None:
            continue
        key = (sid, r.year, r.prey_token)
        require(key not in seen_keys, "Within-series exact exposure key collision")
        seen_keys.add(key)
        numeric_key = (family, r.year, Decimal(r.prey_token))
        require(numeric_keys.setdefault(numeric_key, r.prey_token) == r.prey_token,
                "Numerically equal prey values have different printed tokens within family/year")
    return family_for


def source_admission(records: Sequence[SourceRecord], families: Sequence[Sequence[int]] = FAMILIES,
                     *, minimum_side_count: int = MINIMUM_SIDE_COUNT) -> dict:
    """Counts and identities only: this function never averages a bird response."""
    family_for = validate_identities(records, families)
    series_rows = []
    for sid in sorted(family_for):
        subset = [r for r in records if r.source_series_id == sid]
        complete = [r for r in subset if r.complete]
        years = Counter(r.year for r in subset)
        low = sum(r.prey_category == "below_zero" for r in complete)
        high = sum(r.prey_category == "at_or_above_zero" for r in complete)
        require(min(low, high) >= minimum_side_count, f"Insufficient frozen side support in series {sid}")
        series_rows.append({
            "source_series_id": sid, "family_id": family_for[sid], "ecosystem": subset[0].ecosystem,
            "bird_species": subset[0].bird_species, "prey_series_label": subset[0].fields[6],
            "plot_color": subset[0].fields[4], "n_records": len(subset), "n_complete": len(complete),
            "n_incomplete": len(subset) - len(complete),
            "missing_bird": sum(r.bird_z is None for r in subset),
            "missing_prey": sum(r.prey_z is None for r in subset),
            "year_min": min(years), "year_max": max(years), "distinct_years": len(years),
            "missing_calendar_years": sorted(set(range(min(years), max(years) + 1)) - set(years)),
            "repeated_years": {str(y): years[y] for y in sorted(years) if years[y] > 1},
            "n_low": low, "n_high": high,
            "source_pdf_pages": sorted({r.source_pdf_page for r in subset}),
        })
    ecosystems = []
    for ecosystem in sorted({r.ecosystem for r in records}):
        subset = [r for r in records if r.ecosystem == ecosystem]
        ecosystems.append({"ecosystem": ecosystem, "n_records": len(subset),
                           "n_complete": sum(r.complete for r in subset),
                           "n_series": len({r.source_series_id for r in subset}),
                           "n_species_labels": len({r.bird_species for r in subset}),
                           "year_min": min(r.year for r in subset), "year_max": max(r.year for r in subset)})
    return {
        "n_records": len(records), "n_complete": sum(r.complete for r in records),
        "n_incomplete": sum(not r.complete for r in records), "n_series": len(series_rows),
        "n_species_labels": len({r.bird_species for r in records}), "n_ecosystems": len(ecosystems),
        "year_min": min(r.year for r in records), "year_max": max(r.year for r in records),
        "exact_zero_prey_records": sum(r.prey_z == 0 for r in records),
        "within_series_exposure_collisions": 0, "numeric_equal_different_token_collisions": 0,
        "per_series": series_rows, "per_ecosystem": ecosystems,
        "full_source_table_exported": False, "additional_exclusions": [], "recentered": False,
    }


def validate_original_admission(records: Sequence[SourceRecord], layout: dict, admission: dict, prefit: dict) -> None:
    expected = {"n_records": 488, "n_complete": 438, "n_incomplete": 50, "n_series": 19,
                "n_species_labels": 14, "n_ecosystems": 7, "year_min": 1964, "year_max": 2010,
                "exact_zero_prey_records": 0}
    for key, value in expected.items():
        require(admission[key] == value, f"Frozen source admission mismatch: {key}")
    require([r.source_record_index for r in records] == list(range(1, 489)), "Source record order changed")
    require(layout["physical_pdf_pages"] == list(SOURCE_PAGES), "Source PDF pages changed")
    require(layout["records_per_page"] == list(PAGE_RECORD_COUNTS), "Source page record counts changed")
    for page in SOURCE_PAGES:
        rows = [r for r in records if r.source_pdf_page == page]
        first_line = 9 if page == 46 else 3
        require([r.source_page_line for r in rows] == list(range(first_line, first_line + len(rows))),
                f"Frozen pdftotext-layout line provenance changed on PDF page {page}")
    require(layout["annotation_decisions"] == prefit["annotation_decisions"], "Annotation correction differs from admission")
    digest = sha256(canonical_json([list(r.fields) for r in records]).encode("utf-8"))
    require(digest == CANONICAL_FIELD_ROWS_SHA256, "Canonical eight-field transcription hash mismatch")
    for actual, previous in zip(admission["per_series"], prefit["series"], strict=True):
        for new, old in (("source_series_id", "source_series_id"), ("ecosystem", "ecosystem"),
                         ("bird_species", "bird_species"), ("prey_series_label", "prey_series_label"),
                         ("n_records", "records"), ("n_complete", "complete_pairs"),
                         ("missing_bird", "missing_bird"), ("missing_prey", "missing_prey"),
                         ("distinct_years", "distinct_years"), ("missing_calendar_years", "missing_calendar_year_labels"),
                         ("repeated_years", "repeated_year_labels"), ("n_low", "paired_prey_below_zero"),
                         ("n_high", "paired_prey_at_or_above_zero"), ("source_pdf_pages", "source_pdf_pages")):
            require(actual[new] == previous[old], f"Source series {actual['source_series_id']} differs from frozen admission: {new}")
        require([actual["year_min"], actual["year_max"]] == previous["year_range"], "Source year range changed")
    fish = [r for r in records if r.ecosystem in FISH_ECOSYSTEMS]
    require((len(fish), sum(r.complete for r in fish), len({r.source_series_id for r in fish}),
             len({r.bird_species for r in fish})) == (448, 401, 17, 12), "Frozen fish-panel admission mismatch")
    require(tuple(sorted({r.ecosystem for r in records})) == ALL_ECOSYSTEMS, "Unexpected ecosystem identity")


def read_pinned_pdf(path: Path) -> tuple[list[SourceRecord], dict, str, str]:
    data = path.read_bytes()
    require(len(data) == SOURCE_BYTES, "Original PDF byte-count mismatch")
    require(sha256(data) == SOURCE_SHA256, "Original PDF SHA256 mismatch")
    result = subprocess.run(["pdftotext", "-layout", str(path.resolve()), "-"],
                            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    text = result.stdout.decode("utf-8", errors="strict")
    records, layout = parse_layout_text(text)
    version = subprocess.run(["pdftotext", "-v"], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    version_text = (version.stdout + version.stderr).decode("utf-8", errors="strict").splitlines()[0]
    return records, layout, sha256(result.stdout), version_text


@dataclass(frozen=True)
class ExposureGroup:
    exposure_group_id: str
    family_id: str
    members: tuple[SourceRecord, ...]

    @property
    def observed(self) -> tuple[SourceRecord, ...]:
        return tuple(r for r in self.members if r.complete)

    def public_row(self) -> dict:
        first = self.members[0]
        observed = self.observed
        return {
            "exposure_group_id": self.exposure_group_id, "family_id": self.family_id,
            "ecosystem": first.ecosystem, "year": first.year, "prey_category": first.prey_category,
            "prey_token_sha256": sha256(first.prey_token.encode("utf-8")),
            "n_source_members": len(self.members), "n_observed_members": len(observed),
            "source_record_ids": [r.source_record_index for r in self.members],
            "observed_record_ids": [r.source_record_index for r in observed],
            "observed_series_ids": sorted({r.source_series_id for r in observed}),
            "included": bool(observed),
        }


def exposure_groups(records: Sequence[SourceRecord], families: Sequence[Sequence[int]] = FAMILIES) -> list[ExposureGroup]:
    family_for = validate_identities(records, families)
    grouped: dict[tuple[str, int, str], list[SourceRecord]] = defaultdict(list)
    for r in sorted(records, key=lambda item: item.source_record_index):
        if r.prey_z is not None:
            grouped[(family_for[r.source_series_id], r.year, r.prey_token)].append(r)
    result = []
    for family in sorted(set(family_for.values())):
        members = [value for key, value in grouped.items() if key[0] == family]
        members.sort(key=lambda rows: rows[0].source_record_index)
        for ordinal, rows in enumerate(members, start=1):
            result.append(ExposureGroup(f"{family}_g{ordinal:03d}", family, tuple(rows)))
    return result


def source_membership(records: Sequence[SourceRecord], groups: Sequence[ExposureGroup],
                      families: Sequence[Sequence[int]] = FAMILIES) -> list[dict]:
    family_for = family_membership(families)
    group_for = {r.source_record_index: group.exposure_group_id for group in groups for r in group.members}
    rows = []
    for r in records:
        bird_missing, prey_missing = r.bird_z is None, r.prey_z is None
        reason = ("bird_and_prey_missing" if bird_missing and prey_missing else "bird_missing" if bird_missing
                  else "prey_missing" if prey_missing else "complete")
        rows.append({
            "source_record_index": r.source_record_index, "source_pdf_page": r.source_pdf_page,
            "source_som_page": r.source_pdf_page - 11, "source_page_line": r.source_page_line,
            "source_series_id": r.source_series_id, "ecosystem": r.ecosystem,
            "bird_species": r.bird_species, "family_id": family_for[r.source_series_id], "year": r.year,
            "fish_primary": r.ecosystem in FISH_ECOSYSTEMS, "complete_pair": r.complete,
            "missing_reason": reason, "prey_category": r.prey_category,
            "exposure_group_id": group_for.get(r.source_record_index, ""),
            "annotation_corrected": r.annotation_corrected,
        })
    return rows


def mean(values: Iterable[float]) -> float:
    values = list(values)
    require(bool(values) and all(math.isfinite(v) for v in values), "Mean requires nonempty finite observations")
    result = math.fsum(values) / len(values)
    require(math.isfinite(result), "Nonfinite aggregate")
    return result


def side_summary(low: Sequence[float], high: Sequence[float], *, minimum_side_count: int) -> dict:
    require(min(len(low), len(high)) >= minimum_side_count, "Insufficient observations on a frozen side")
    low_mean, high_mean = mean(low), mean(high)
    contrast = high_mean - low_mean
    require(math.isfinite(contrast), "Nonfinite contrast")
    return {"n_low": len(low), "n_high": len(high), "mean_bird_low": low_mean,
            "mean_bird_high": high_mean, "contrast": contrast}


def series_statistics(records: Sequence[SourceRecord], families: Sequence[Sequence[int]] = FAMILIES,
                      *, minimum_side_count: int = MINIMUM_SIDE_COUNT) -> list[dict]:
    family_for = validate_identities(records, families)
    results = []
    for sid in sorted(family_for):
        all_rows = [r for r in records if r.source_series_id == sid]
        rows = [r for r in all_rows if r.complete]
        low = [r.bird_z for r in rows if r.prey_category == "below_zero"]
        high = [r.bird_z for r in rows if r.prey_category == "at_or_above_zero"]
        results.append({
            "source_series_id": sid, "ecosystem": rows[0].ecosystem,
            "bird_species": rows[0].bird_species, "prey_series_label": rows[0].fields[6],
            "family_id": family_for[sid], "n_records": len(all_rows), "n_complete": len(rows),
            "n_incomplete": len(all_rows) - len(rows),
            **side_summary(low, high, minimum_side_count=minimum_side_count),
        })
    return results


def family_statistics(records: Sequence[SourceRecord], groups: Sequence[ExposureGroup],
                      families: Sequence[Sequence[int]] = FAMILIES,
                      *, minimum_side_count: int = MINIMUM_SIDE_COUNT) -> list[dict]:
    family_for = family_membership(families)
    results = []
    for family in sorted(set(family_for.values())):
        members = sorted(sid for sid, fid in family_for.items() if fid == family)
        rows = [r for r in records if r.source_series_id in members]
        selected = [g for g in groups if g.family_id == family and g.observed]
        # These temporary group means are not exported as a reconstructed outcome table.
        low = [mean(r.bird_z for r in g.observed) for g in selected
               if g.members[0].prey_category == "below_zero"]
        high = [mean(r.bird_z for r in g.observed) for g in selected
                if g.members[0].prey_category == "at_or_above_zero"]
        results.append({
            "family_id": family, "ecosystem": rows[0].ecosystem, "source_series_ids": members,
            "n_series": len(members), "n_records": len(rows), "n_complete": sum(r.complete for r in rows),
            "n_groups": len(selected), **side_summary(low, high, minimum_side_count=minimum_side_count),
        })
    return results


def ecosystem_statistics(series: Sequence[dict], families: Sequence[dict]) -> list[dict]:
    require({r["ecosystem"] for r in series} == {r["ecosystem"] for r in families}, "Ecosystem support mismatch")
    results = []
    for weighting in WEIGHTINGS:
        for ecosystem in sorted({r["ecosystem"] for r in series}):
            sr = [r for r in series if r["ecosystem"] == ecosystem]
            fr = [r for r in families if r["ecosystem"] == ecosystem]
            for key in ("n_records", "n_complete"):
                require(sum(r[key] for r in sr) == sum(r[key] for r in fr), "Series/family denominator mismatch")
            results.append({
                "weighting": weighting, "ecosystem": ecosystem, "fish_primary": ecosystem in FISH_ECOSYSTEMS,
                "n_series": len(sr), "n_families": len(fr), "n_records": sum(r["n_records"] for r in sr),
                "n_complete": sum(r["n_complete"] for r in sr), "n_groups": sum(r["n_groups"] for r in fr),
                "contrast": mean(r["contrast"] for r in (sr if weighting == "equal_series" else fr)),
            })
    return results


def scope_statistics(ecosystems: Sequence[dict], scopes: Mapping[str, Sequence[str]] = SCOPES) -> tuple[list[dict], list[dict]]:
    results, leave_one_out = [], []
    for scope, names in scopes.items():
        require(len(names) >= 2 and len(set(names)) == len(names), "Scope must contain distinct ecosystems")
        for weighting in WEIGHTINGS:
            index = {r["ecosystem"]: r for r in ecosystems if r["weighting"] == weighting}
            require(set(names).issubset(index), "Scope ecosystem absent from aggregate inputs")
            rows = [index[name] for name in names]
            contrasts = [r["contrast"] for r in rows]
            omissions = []
            for omitted in names:
                value = mean(r["contrast"] for r in rows if r["ecosystem"] != omitted)
                omissions.append(value)
                leave_one_out.append({"scope": scope, "weighting": weighting, "omitted_ecosystem": omitted,
                                      "n_remaining_ecosystems": len(rows) - 1, "mean_contrast": value})
            results.append({
                "scope": scope, "weighting": weighting, "n_ecosystems": len(rows),
                **{key: sum(r[key] for r in rows) for key in ("n_series", "n_families", "n_records", "n_complete", "n_groups")},
                "mean_contrast": mean(contrasts), "min_ecosystem_contrast": min(contrasts),
                "max_ecosystem_contrast": max(contrasts), "positive_ecosystems": sum(v > 0 for v in contrasts),
                "negative_ecosystems": sum(v < 0 for v in contrasts), "zero_ecosystems": sum(v == 0 for v in contrasts),
                "leave_one_out_min": min(omissions), "leave_one_out_max": max(omissions),
            })
    return results, leave_one_out


def frozen_execution_metadata(directory: Path) -> tuple[dict, dict]:
    files = {
        "protocol": directory / "CURY_V27_FREEZE.md", "analysis": Path(__file__).resolve(),
        "tests": directory / "test_cury_v27.py", "admission_prefit": directory / "cury_v27_admission_prefit.json",
    }
    blobs = {key: path.read_bytes() for key, path in files.items()}
    require(sha256(blobs["protocol"]) == PROTOCOL_SHA256, "Frozen protocol SHA256 mismatch")
    require(sha256(blobs["admission_prefit"]) == ADMISSION_PREFIT_SHA256, "Frozen admission SHA256 mismatch")
    git_root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=directory, text=True).strip())
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=directory, text=True).strip()
    require(re.fullmatch(r"[0-9a-f]{40}", commit) is not None, "Invalid implementation git commit")
    for key, path in files.items():
        relative = path.resolve().relative_to(git_root).as_posix()
        committed = subprocess.check_output(["git", "show", f"HEAD:{relative}"], cwd=directory)
        require(committed == blobs[key], f"Execution requires committed, unchanged {key} file")
    metadata = {f"{key}_sha256": sha256(blob) for key, blob in blobs.items()}
    metadata.update({"code_commit": commit, "protocol_freeze_commit": PROTOCOL_FREEZE_COMMIT,
                     "git_tracked_files_clean": True})
    return metadata, json.loads(blobs["admission_prefit"])


def csv_bytes(rows: Sequence[dict]) -> bytes:
    require(bool(rows), "Cannot export an empty frozen result table")
    columns = list(rows[0])
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        require(list(row) == columns, "Inconsistent output columns")
        canonical_json(row)  # Reject NaN/Inf anywhere before CSV serialization.
        writer.writerow({key: canonical_json(value) if isinstance(value, (list, dict)) else value
                         for key, value in row.items()})
    return output.getvalue().encode("utf-8")


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def run_analysis(source_pdf: Path, out: Path) -> Path:
    require(not out.exists(), "Output path already exists; completed or partial results are never overwritten")
    directory = Path(__file__).resolve().parent
    provenance, prefit = frozen_execution_metadata(directory)
    records, layout, text_hash, extractor_version = read_pinned_pdf(source_pdf)
    admission = source_admission(records)
    validate_original_admission(records, layout, admission, prefit)
    groups = exposure_groups(records)
    require(len(groups) == 228 and sum(bool(g.observed) for g in groups) == 226,
            "Frozen all-ecosystem exposure-group denominator mismatch")
    fish_groups = [g for g in groups if g.members[0].ecosystem in FISH_ECOSYSTEMS]
    require(len(fish_groups) == 191 and sum(bool(g.observed) for g in fish_groups) == 189,
            "Frozen fish exposure-group denominator mismatch")
    # The first ecological arithmetic is below, after every source admission gate.
    series = series_statistics(records)
    family_rows = family_statistics(records, groups)
    ecosystems = ecosystem_statistics(series, family_rows)
    scopes, leave_one_out = scope_statistics(ecosystems)
    provenance.update({
        "source_pdf_sha256": SOURCE_SHA256, "source_pdf_bytes": SOURCE_BYTES,
        "source_filename": source_pdf.name, "source_url": SOURCE_URL, "paper_doi": "10.1126/science.1212928",
        "canonical_field_rows_sha256": CANONICAL_FIELD_ROWS_SHA256, "extracted_text_sha256": text_hash,
        "source_license": "No CC data license verified; author PDF states AAAS all rights reserved; original PDF and full table are not exported",
    })
    admission.update({
        "schema_version": SCHEMA_VERSION, "analysis_id": ANALYSIS_ID, **layout,
        "canonical_field_rows_sha256": CANONICAL_FIELD_ROWS_SHA256, "source_pdf_sha256": SOURCE_SHA256,
        "n_prey_present_groups": len(groups), "n_complete_response_groups": 226,
        "n_fish_prey_present_groups": len(fish_groups), "n_fish_complete_response_groups": 189,
        "membership_definition": "All original printed records; source_record_index is the one-based printed table order",
        "exposure_group_id_definition": "family plus one-based ordinal by first source-record occurrence among prey-present groups",
        "normalization": "Use supplied source z-scores without recentering; zero is the published series normalization reference",
    })
    tables = {
        "cury_v27_series.csv": series, "cury_v27_families.csv": family_rows,
        "cury_v27_ecosystems.csv": ecosystems, "cury_v27_scopes.csv": scopes,
        "cury_v27_leave_one_out.csv": leave_one_out,
        "cury_v27_membership.csv": source_membership(records, groups),
        "cury_v27_exposure_groups.csv": [g.public_row() for g in groups],
    }
    payloads = {name: csv_bytes(rows) for name, rows in tables.items()}
    payloads["cury_v27_admission.json"] = json_bytes(admission)
    output_files = {name: {"sha256": sha256(data), "bytes": len(data),
                           **({"rows": len(tables[name])} if name in tables else {})}
                    for name, data in payloads.items()}
    summary = {
        "schema_version": SCHEMA_VERSION, "analysis_id": ANALYSIS_ID, "status": "complete",
        "implementation_version": IMPLEMENTATION_VERSION, "provenance": provenance,
        "software": {"python_version": platform.python_version(), "python_implementation": platform.python_implementation(),
                     "platform": platform.platform(), "pdftotext_version": extractor_version},
        "settings": {
            "boundary": "supplied prey_z >= 0 versus supplied prey_z < 0", "minimum_series_side_count": 5,
            "fish_ecosystems": list(FISH_ECOSYSTEMS), "all_ecosystems": list(ALL_ECOSYSTEMS),
            "families": [list(members) for members in FAMILIES], "weightings": list(WEIGHTINGS),
            "contrast_units": "source breeding-series SD units", "recentered": False,
            "n_groups_definition": "complete-response exposure groups, including in equal-series metadata",
            "exposure_key": "family, original integer year, exact printed prey token; no rounding",
            "leave_one_out_definition": "arithmetic means over remaining ecosystems within the same scope and weighting",
            "scope_sign_count_definition": "strict numeric >0, <0 or ==0 of ecosystem contrasts",
            "inference": "descriptive only; no models, confidence intervals, resampling or p-values",
        },
        "scopes": scopes, "output_files": output_files,
    }
    # Serialize everything before creating output. A late failure cannot leave a
    # completion marker, and mkdir(exist_ok=False) protects against a race.
    completion = json_bytes(summary)
    out.mkdir(parents=True, exist_ok=False)
    for name, data in payloads.items():
        (out / name).write_bytes(data)
    summary_path = out / "cury_v27_summary.json"
    summary_path.write_bytes(completion)
    return summary_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-pdf", required=True, type=Path, help="Local, exact pinned Cury author PDF; no network access is used")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "cury_v27_results")
    args = parser.parse_args()
    path = run_analysis(args.source_pdf, args.out)
    print(f"Completed frozen descriptive aggregation: {path}")


if __name__ == "__main__":
    main()
