#!/usr/bin/env python3
"""Independently audit frozen Cury v27 saved outputs; never fit a model.

Source records are reconstructed directly with PyMuPDF and a strict lexical
parser, not cury_v27.py, its CSV parser, its transcription, or pdftotext.
Decimal arithmetic independently reconstructs every reported contrast only
after the saved completion marker exists.  --source-admission-only and
--self-test do not evaluate biological contrasts.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import re
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
REPO = BASE.parent
PDF_SHA256 = "5c1f8840d3538a3034b660da3face5ab697ffb33597e24fef469b81bdaa031f1"
PDF_BYTES = 1045144
CANONICAL_SHA256 = "b91bfd067a7ce04515eb383d57a9bf99a26fbd764a723be0d23b0996230f478a"
FREEZE_COMMIT = "0ba25f725dc3525b0d8ab8fb838c421dc9037aa4"
PROTOCOL_SHA256 = "45d3ac4684c0c05961ab70c8bada67be337e80c35d864323532a58cbf1ab0b37"
ADMISSION_PREFIT_SHA256 = "28c786dec5a656c4b74944eaea9c1c738f6ed9c82bdc8619e82c7311bf6d19dd"
SOURCE_URL = "https://archimer.ifremer.fr/doc/00056/16770/14307.pdf"
DOI = "10.1126/science.1212928"
FAMILY_IDS = ((1,), (2,), (3,), (4,), (5, 6, 7, 8), (9, 10, 11),
              (12,), (13, 14), (15, 16, 17), (18, 19))
FISH = frozenset(("Benguela current", "California current", "Gulf of Alaska",
                  "North Sea", "Norwegian Sea"))
PAGE_COUNTS = {46: 69, 47: 86, 48: 86, 49: 86, 50: 86, 51: 75}
ANNOTATED_LINE = ('"1994";"2.09971226149545";"-0.862536972858416";'
                  '"Benguela current";"dark blue";"Cape Gannet";'
                  '"Sardine_anchovy_w_agulhas.1";"3"2')
FIELD_PATTERN = re.compile(r'(?:"[^";]*"|NA)(?:;(?:"[^";]*"|NA)){7}\Z')
NUMERIC_PATTERN = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z')
FILE_KEYS = {
    "cury_v27_series.csv": ("source_series_id",),
    "cury_v27_families.csv": ("family_id",),
    "cury_v27_ecosystems.csv": ("weighting", "ecosystem"),
    "cury_v27_scopes.csv": ("scope", "weighting"),
    "cury_v27_leave_one_out.csv": ("scope", "weighting", "omitted_ecosystem"),
    "cury_v27_membership.csv": ("source_record_index",),
    "cury_v27_exposure_groups.csv": ("exposure_group_id",),
}


class AuditError(RuntimeError):
    """A saved result or frozen source failed an independent check."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise AuditError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_digest(rows: list[list[str]]) -> str:
    return digest(json.dumps(rows, ensure_ascii=False,
                             separators=(",", ":")).encode("utf-8"))


@dataclass(frozen=True)
class Record:
    fields: tuple[str, ...]
    index: int
    page: int
    layout_line: int
    corrected: bool = False

    @property
    def year(self) -> int:
        return int(self.fields[0])

    @property
    def bird(self) -> Decimal | None:
        return None if self.fields[1] == "NA" else Decimal(self.fields[1])

    @property
    def prey(self) -> Decimal | None:
        return None if self.fields[2] == "NA" else Decimal(self.fields[2])

    @property
    def token(self) -> str:
        return self.fields[2]

    @property
    def ecosystem(self) -> str:
        return self.fields[3]

    @property
    def series(self) -> int:
        return int(self.fields[7])

    @property
    def complete(self) -> bool:
        return self.bird is not None and self.prey is not None

    @property
    def category(self) -> str:
        return ("missing" if self.prey is None else
                "below_zero" if self.prey < 0 else "at_or_above_zero")


def parse_record(line: str, index: int, page: int, layout_line: int) -> Record:
    corrected = False
    if line == ANNOTATED_LINE:
        need((index, page, layout_line) == (51, 46, 59),
             "Annotation appeared outside its frozen source location")
        line = line[:-1]
        corrected = True
    need(FIELD_PATTERN.fullmatch(line) is not None,
         f"Malformed eight-field source record {index} on page {page}")
    fields = tuple(part[1:-1] if part.startswith('"') else part
                   for part in line.split(";"))
    need(re.fullmatch(r"\d{4}", fields[0]) is not None, "Invalid source year")
    need(re.fullmatch(r"\d+", fields[7]) is not None, "Invalid source series ID")
    for position in (1, 2):
        token = fields[position]
        need(token == "NA" or (NUMERIC_PATTERN.fullmatch(token) is not None
                               and Decimal(token).is_finite()),
             f"Nonfinite or malformed supplied numeric token at record {index}")
    return Record(fields, index, page, layout_line, corrected)


def read_pdf(path: Path) -> tuple[list[Record], dict[str, Any]]:
    import fitz

    data = path.read_bytes()
    need(len(data) == PDF_BYTES and digest(data) == PDF_SHA256,
         "Original PDF does not match frozen bytes/SHA256")
    records: list[Record] = []
    counts: dict[int, int] = {}
    with fitz.open(path) as document:
        for page_number, expected_count in PAGE_COUNTS.items():
            lines = document[page_number - 1].get_text("text", sort=True).splitlines()
            selected = [line.strip() for line in lines
                        if re.match(r'^"\d{4}";', line.strip())]
            counts[page_number] = len(selected)
            need(len(selected) == expected_count,
                 f"Independent extraction count differs on page {page_number}")
            # These are the frozen pdftotext-layout provenance labels, derived
            # from independently recovered within-page record order.  PyMuPDF's
            # own text-line positions include different blank lines.
            first_layout_line = 9 if page_number == 46 else 3
            for ordinal, line in enumerate(selected):
                records.append(parse_record(line, len(records) + 1, page_number,
                                            first_layout_line + ordinal))
    canonical = canonical_digest([list(record.fields) for record in records])
    need(canonical == CANONICAL_SHA256,
         "Independent original field strings differ from frozen canonical hash")
    metadata = {
        "reader": "PyMuPDF.get_text(text, sort=True), independent lexical parser",
        "pymupdf_version": fitz.VersionBind,
        "source_pdf_sha256": digest(data),
        "source_pdf_bytes": len(data),
        "canonical_field_rows_sha256": canonical,
        "page_record_counts": {str(k): v for k, v in counts.items()},
        "provenance_line_convention": "Frozen layout labels from within-page record ordinal",
    }
    return records, metadata


def structures(records: list[Record], families=FAMILY_IDS) -> dict[str, Any]:
    """Build source membership only. Does not average any response values."""
    flat = [sid for family in families for sid in family]
    need(len(set(flat)) == len(flat), "A source series occurs in more than one family")
    sid_to_family = {sid: f"f{i:02d}" for i, family in enumerate(families, 1)
                     for sid in family}
    need(set(record.series for record in records) == set(flat),
         "Source series membership differs from frozen families")
    need(len({record.index for record in records}) == len(records), "Duplicate source record ID")
    seen = set()
    numeric_tokens: dict[tuple[str, int, Decimal], set[str]] = defaultdict(set)
    groups: dict[tuple[str, int, str], list[Record]] = {}
    group_ids: dict[tuple[str, int, str], str] = {}
    family_group_counts: Counter = Counter()
    for record in records:
        if record.prey is None:
            continue
        per_series = record.series, record.year, record.token
        need(per_series not in seen,
             f"Repeated prey exposure within a source series: {per_series}")
        seen.add(per_series)
        family = sid_to_family[record.series]
        numeric_tokens[(family, record.year, record.prey)].add(record.token)
        key = family, record.year, record.token
        if key not in groups:
            family_group_counts[family] += 1
            group_ids[key] = f"{family}_g{family_group_counts[family]:03d}"
            groups[key] = []
        groups[key].append(record)
    need(all(len(tokens) == 1 for tokens in numeric_tokens.values()),
         "Equal numeric prey has different tokens within one family/year")
    membership = []
    for record in records:
        family = sid_to_family[record.series]
        missing = ("complete" if record.complete else
                   "bird_and_prey_missing" if record.bird is None and record.prey is None else
                   "bird_missing" if record.bird is None else "prey_missing")
        membership.append({
            "source_record_index": record.index, "source_pdf_page": record.page,
            "source_som_page": record.page - 11, "source_page_line": record.layout_line,
            "source_series_id": record.series, "ecosystem": record.ecosystem,
            "bird_species": record.fields[5], "family_id": family, "year": record.year,
            "fish_primary": record.ecosystem in FISH, "complete_pair": record.complete,
            "missing_reason": missing, "prey_category": record.category,
            "exposure_group_id": ("" if record.prey is None else
                                   group_ids[(family, record.year, record.token)]),
            "annotation_corrected": record.corrected,
        })
    exposure_rows = []
    for key, members in groups.items():
        family, year, token = key
        observed = [record for record in members if record.complete]
        ecosystems = {record.ecosystem for record in members}
        need(len(ecosystems) == 1, "Exposure group crosses ecosystems")
        need(len({record.series for record in members}) == len(members),
             "Exposure group contains multiple members of one source series")
        exposure_rows.append({
            "exposure_group_id": group_ids[key], "family_id": family,
            "ecosystem": members[0].ecosystem, "year": year,
            "prey_category": members[0].category,
            "prey_token_sha256": digest(token.encode("utf-8")),
            "n_source_members": len(members), "n_observed_members": len(observed),
            "source_record_ids": sorted(record.index for record in members),
            "observed_record_ids": sorted(record.index for record in observed),
            "observed_series_ids": sorted({record.series for record in observed}),
            "included": bool(observed),
        })
    return {"membership": membership, "exposure_rows": exposure_rows,
            "groups": groups, "group_ids": group_ids, "sid_to_family": sid_to_family}


def admit(records: list[Record], structure: dict[str, Any]) -> dict[str, Any]:
    complete = [record for record in records if record.complete]
    fish = [record for record in records if record.ecosystem in FISH]
    complete_fish = [record for record in fish if record.complete]
    exposures = structure["exposure_rows"]
    counts = {
        "records": len(records), "complete_pairs": len(complete),
        "incomplete_records": len(records) - len(complete),
        "series": len({record.series for record in records}),
        "species": len({record.fields[5] for record in records}),
        "ecosystems": len({record.ecosystem for record in records}),
        "fish_records": len(fish), "fish_complete_pairs": len(complete_fish),
        "fish_series": len({record.series for record in fish}),
        "fish_species": len({record.fields[5] for record in fish}),
        "fish_ecosystems": len({record.ecosystem for record in fish}),
        "prey_present_groups": len(exposures),
        "complete_response_groups": sum(row["included"] for row in exposures),
        "fish_prey_present_groups": sum(row["ecosystem"] in FISH for row in exposures),
        "fish_complete_response_groups": sum(row["included"] and row["ecosystem"] in FISH
                                             for row in exposures),
        "annotation_corrections": sum(record.corrected for record in records),
        "exact_zero_prey_records": sum(record.prey == 0 for record in records),
    }
    expected = dict(records=488, complete_pairs=438, incomplete_records=50,
                    series=19, species=14, ecosystems=7, fish_records=448,
                    fish_complete_pairs=401, fish_series=17, fish_species=12,
                    fish_ecosystems=5, prey_present_groups=228,
                    complete_response_groups=226, fish_prey_present_groups=191,
                    fish_complete_response_groups=189, annotation_corrections=1,
                    exact_zero_prey_records=0)
    need(counts == expected, f"Frozen source/group counts mismatch: {counts}")
    for sid in range(1, 20):
        paired = [record for record in records if record.series == sid and record.complete]
        need(sum(record.prey < 0 for record in paired) >= 5
             and sum(record.prey >= 0 for record in paired) >= 5,
             f"Frozen category support failed for series {sid}")
    return counts


def admission_json(records: list[Record], structure: dict[str, Any]) -> dict[str, Any]:
    """Independently reconstruct the saved admission report without effect arithmetic."""
    per_series = []
    for sid in sorted({record.series for record in records}):
        member = [record for record in records if record.series == sid]
        paired = [record for record in member if record.complete]
        years = Counter(record.year for record in member)
        per_series.append({
            "source_series_id": sid, "family_id": structure["sid_to_family"][sid],
            "ecosystem": member[0].ecosystem, "bird_species": member[0].fields[5],
            "prey_series_label": member[0].fields[6], "plot_color": member[0].fields[4],
            "n_records": len(member), "n_complete": len(paired),
            "n_incomplete": len(member) - len(paired),
            "missing_bird": sum(record.bird is None for record in member),
            "missing_prey": sum(record.prey is None for record in member),
            "year_min": min(years), "year_max": max(years), "distinct_years": len(years),
            "missing_calendar_years": sorted(set(range(min(years), max(years) + 1)) - set(years)),
            "repeated_years": {str(year): years[year] for year in sorted(years) if years[year] > 1},
            "n_low": sum(record.prey < 0 for record in paired),
            "n_high": sum(record.prey >= 0 for record in paired),
            "source_pdf_pages": sorted({record.page for record in member}),
        })
    per_ecosystem = []
    for ecosystem in sorted({record.ecosystem for record in records}):
        member = [record for record in records if record.ecosystem == ecosystem]
        per_ecosystem.append({
            "ecosystem": ecosystem, "n_records": len(member),
            "n_complete": sum(record.complete for record in member),
            "n_series": len({record.series for record in member}),
            "n_species_labels": len({record.fields[5] for record in member}),
            "year_min": min(record.year for record in member),
            "year_max": max(record.year for record in member),
        })
    exposures = structure["exposure_rows"]
    return {
        "n_records": len(records), "n_complete": sum(record.complete for record in records),
        "n_incomplete": sum(not record.complete for record in records),
        "n_series": len(per_series), "n_species_labels": len({record.fields[5] for record in records}),
        "n_ecosystems": len(per_ecosystem), "year_min": min(record.year for record in records),
        "year_max": max(record.year for record in records),
        "exact_zero_prey_records": sum(record.prey == 0 for record in records),
        "within_series_exposure_collisions": 0, "numeric_equal_different_token_collisions": 0,
        "per_series": per_series, "per_ecosystem": per_ecosystem,
        "full_source_table_exported": False, "additional_exclusions": [], "recentered": False,
        "schema_version": 1, "analysis_id": "cury_v27",
        "physical_pdf_pages": list(PAGE_COUNTS), "records_per_page": list(PAGE_COUNTS.values()),
        "annotation_decisions": [{
            "source_record_index": 51, "source_pdf_page": 46, "source_page_line": 59,
            "original_line": ANNOTATED_LINE, "parsed_line": ANNOTATED_LINE[:-1],
            "decision": "superscript footnote marker 2 after eighth quoted field; verified visually on physical PDF page 46",
        }],
        "canonical_field_rows_sha256": CANONICAL_SHA256, "source_pdf_sha256": PDF_SHA256,
        "n_prey_present_groups": len(exposures),
        "n_complete_response_groups": sum(row["included"] for row in exposures),
        "n_fish_prey_present_groups": sum(row["ecosystem"] in FISH for row in exposures),
        "n_fish_complete_response_groups": sum(row["included"] and row["ecosystem"] in FISH
                                               for row in exposures),
        "membership_definition": "All original printed records; source_record_index is the one-based printed table order",
        "exposure_group_id_definition": "family plus one-based ordinal by first source-record occurrence among prey-present groups",
        "normalization": "Use supplied source z-scores without recentering; zero is the published series normalization reference",
    }


def expected_settings() -> dict[str, Any]:
    return {
        "boundary": "supplied prey_z >= 0 versus supplied prey_z < 0",
        "minimum_series_side_count": 5, "fish_ecosystems": sorted(FISH),
        "all_ecosystems": sorted(FISH | {"New Zealand", "Scotia Sea"}),
        "families": [list(family) for family in FAMILY_IDS],
        "weightings": ["equal_series", "shared_exposure"],
        "contrast_units": "source breeding-series SD units", "recentered": False,
        "n_groups_definition": "complete-response exposure groups, including in equal-series metadata",
        "exposure_key": "family, original integer year, exact printed prey token; no rounding",
        "leave_one_out_definition": "arithmetic means over remaining ecosystems within the same scope and weighting",
        "scope_sign_count_definition": "strict numeric >0, <0 or ==0 of ecosystem contrasts",
        "inference": "descriptive only; no models, confidence intervals, resampling or p-values",
    }


def average(values: list[Decimal]) -> Decimal:
    need(bool(values), "Cannot average an empty frozen group")
    return sum(values, Decimal(0)) / Decimal(len(values))


def two_groups(low: list[Decimal], high: list[Decimal]) -> dict[str, Any]:
    low_mean, high_mean = average(low), average(high)
    return {"n_low": len(low), "n_high": len(high), "mean_bird_low": low_mean,
            "mean_bird_high": high_mean, "contrast": high_mean - low_mean}


def reconstruct(records: list[Record], structure: dict[str, Any], families=FAMILY_IDS,
                fish_ecosystems=FISH) -> dict[str, list[dict[str, Any]]]:
    """Independent Decimal aggregation; call only after completion or on synthetic records."""
    series_rows, family_rows = [], []
    for sid in sorted({record.series for record in records}):
        member = [record for record in records if record.series == sid]
        paired = [record for record in member if record.complete]
        need(len({(record.ecosystem, record.fields[5], record.fields[6])
                  for record in member}) == 1, "Source series has inconsistent metadata")
        row = {"source_series_id": sid, "ecosystem": member[0].ecosystem,
               "bird_species": member[0].fields[5], "prey_series_label": member[0].fields[6],
               "family_id": structure["sid_to_family"][sid], "n_records": len(member),
               "n_complete": len(paired), "n_incomplete": len(member) - len(paired)}
        row.update(two_groups([record.bird for record in paired if record.prey < 0],
                              [record.bird for record in paired if record.prey >= 0]))
        series_rows.append(row)
    for number, family in enumerate(families, 1):
        family_id = f"f{number:02d}"
        member = [record for record in records if record.series in family]
        need(len({record.ecosystem for record in member}) == 1,
             "Frozen family crosses ecosystems")
        low, high = [], []
        for (fid, _year, token), group in structure["groups"].items():
            if fid != family_id:
                continue
            observed = [record.bird for record in group if record.complete]
            if observed:
                (low if Decimal(token) < 0 else high).append(average(observed))
        row = {"family_id": family_id, "ecosystem": member[0].ecosystem,
               "source_series_ids": list(family), "n_series": len(family),
               "n_records": len(member), "n_complete": sum(record.complete for record in member),
               "n_groups": len(low) + len(high)}
        row.update(two_groups(low, high))
        family_rows.append(row)
    ecosystem_rows = []
    ecosystems = sorted({record.ecosystem for record in records})
    for weighting, input_rows in (("equal_series", series_rows),
                                   ("shared_exposure", family_rows)):
        for ecosystem in ecosystems:
            member = [record for record in records if record.ecosystem == ecosystem]
            fams = [row for row in family_rows if row["ecosystem"] == ecosystem]
            ecosystem_rows.append({
                "weighting": weighting, "ecosystem": ecosystem,
                "fish_primary": ecosystem in fish_ecosystems,
                "n_series": len({record.series for record in member}),
                "n_families": len(fams), "n_records": len(member),
                "n_complete": sum(record.complete for record in member),
                "n_groups": sum(row["n_groups"] for row in fams),
                "contrast": average([row["contrast"] for row in input_rows
                                     if row["ecosystem"] == ecosystem]),
            })
    scope_rows, leave_rows = [], []
    for scope in ("fish_primary", "all_context"):
        for weighting in ("equal_series", "shared_exposure"):
            selected = [row for row in ecosystem_rows if row["weighting"] == weighting
                        and (scope == "all_context" or row["ecosystem"] in fish_ecosystems)]
            need(len(selected) >= 2, "Scope cannot support leave-one-ecosystem-out means")
            contrasts = [row["contrast"] for row in selected]
            leave_values = []
            for row in selected:
                value = average([other["contrast"] for other in selected
                                 if other["ecosystem"] != row["ecosystem"]])
                leave_values.append(value)
                leave_rows.append({"scope": scope, "weighting": weighting,
                                   "omitted_ecosystem": row["ecosystem"],
                                   "n_remaining_ecosystems": len(selected) - 1,
                                   "mean_contrast": value})
            row = {"scope": scope, "weighting": weighting, "n_ecosystems": len(selected),
                   **{key: sum(item[key] for item in selected) for key in
                      ("n_series", "n_families", "n_records", "n_complete", "n_groups")},
                   "mean_contrast": average(contrasts),
                   "min_ecosystem_contrast": min(contrasts),
                   "max_ecosystem_contrast": max(contrasts),
                   "positive_ecosystems": sum(value > 0 for value in contrasts),
                   "negative_ecosystems": sum(value < 0 for value in contrasts),
                   "zero_ecosystems": sum(value == 0 for value in contrasts),
                   "leave_one_out_min": min(leave_values), "leave_one_out_max": max(leave_values)}
            scope_rows.append(row)
    return {"cury_v27_series.csv": series_rows, "cury_v27_families.csv": family_rows,
            "cury_v27_ecosystems.csv": ecosystem_rows, "cury_v27_scopes.csv": scope_rows,
            "cury_v27_leave_one_out.csv": leave_rows,
            "cury_v27_membership.csv": structure["membership"],
            "cury_v27_exposure_groups.csv": structure["exposure_rows"]}


class Comparisons:
    def __init__(self) -> None:
        self.fields_checked = 0
        self.maximum_absolute_numeric_difference = 0.0

    def value(self, actual: Any, expected: Any, location: str) -> None:
        self.fields_checked += 1
        if isinstance(expected, Decimal):
            try:
                number = float(actual)
            except (ValueError, TypeError) as exc:
                raise AuditError(f"Nonnumeric field {location}") from exc
            need(math.isfinite(number), f"Nonfinite saved number: {location}")
            difference = abs(number - float(expected))
            self.maximum_absolute_numeric_difference = max(
                self.maximum_absolute_numeric_difference, difference)
            need(difference <= 2e-12, f"Numeric mismatch at {location}: {difference}")
        elif isinstance(expected, bool):
            need(actual is expected or actual == str(expected), f"Boolean mismatch at {location}")
        elif isinstance(expected, int):
            need(type(actual) is int and actual == expected or str(actual) == str(expected),
                 f"Integer mismatch at {location}")
        elif isinstance(expected, list):
            parsed = json.loads(actual) if isinstance(actual, str) else actual
            need(isinstance(parsed, list) and len(parsed) == len(expected),
                 f"List membership mismatch at {location}")
            for index, value in enumerate(expected):
                self.value(parsed[index], value, f"{location}[{index}]")
        elif isinstance(expected, dict):
            need(isinstance(actual, dict) and set(actual) == set(expected),
                 f"Mapping keys mismatch at {location}")
            for key, value in expected.items():
                self.value(actual[key], value, f"{location}.{key}")
        else:
            need(actual == expected, f"String/value mismatch at {location}")

    def rows(self, actual: list[dict[str, Any]], expected: list[dict[str, Any]],
             keys: tuple[str, ...], label: str) -> None:
        def index(rows: list[dict[str, Any]]) -> dict[tuple[str, ...], dict[str, Any]]:
            mapped = {}
            for row in rows:
                key = tuple(str(row[key]) for key in keys)
                need(key not in mapped, f"Duplicate output key in {label}: {key}")
                mapped[key] = row
            return mapped
        observed, required = index(actual), index(expected)
        need(set(observed) == set(required), f"Output key coverage differs: {label}")
        for key, expected_row in required.items():
            actual_row = observed[key]
            need(set(actual_row) == set(expected_row), f"Output columns differ: {label}/{key}")
            for column, value in expected_row.items():
                self.value(actual_row[column], value, f"{label}/{key}/{column}")


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        need(reader.fieldnames is not None and len(reader.fieldnames) == len(set(reader.fieldnames)),
             f"Missing or repeated CSV header: {path.name}")
        return list(reader)


def history_checks(commit: str, paths: dict[str, str], provenance: dict[str, Any],
                   runner=None) -> dict[str, Any]:
    """Verify available original git objects without requiring mirrored SHAs.

    A public exact-tree mirror may have different commit IDs. Pinned file
    hashes are mandatory in verify_provenance; absent original history is
    explicitly unavailable, never silently counted as verified ancestry.
    """
    if runner is None:
        runner = subprocess.run

    def git(*arguments: str):
        command = ["git", *arguments]
        try:
            return runner(command, cwd=REPO, capture_output=True, check=False)
        except OSError as error:
            return subprocess.CompletedProcess(command, 127, stdout=b"",
                                               stderr=str(error).encode("utf-8"))

    code_available = git("cat-file", "-e", f"{commit}^{{commit}}").returncode == 0
    freeze_available = git("cat-file", "-e", f"{FREEZE_COMMIT}^{{commit}}").returncode == 0
    result = {
        "original_code_commit_available": code_available,
        "original_freeze_commit_available": freeze_available,
        "code_commit_contents": "unavailable",
        "freeze_commit_contents": "unavailable",
        "freeze_ancestor_of_code_commit": "unavailable",
        "unavailable_history_policy": "Pinned content hashes remain required; no ancestry claim when objects are absent",
    }
    if code_available:
        for field, filename in paths.items():
            revision = git("show", f"{commit}:validation_predator_feedback_v1/{filename}")
            need(revision.returncode == 0 and digest(revision.stdout) == provenance[field],
                 f"Recorded committed content differs: {filename}")
        result["code_commit_contents"] = "verified"
    if freeze_available:
        for field in ("protocol_sha256", "admission_prefit_sha256"):
            filename = paths[field]
            frozen = git("show", f"{FREEZE_COMMIT}:validation_predator_feedback_v1/{filename}")
            need(frozen.returncode == 0 and digest(frozen.stdout) == provenance[field],
                 f"Frozen source/protocol content changed after freeze: {filename}")
        result["freeze_commit_contents"] = "verified"
    if code_available and freeze_available:
        ancestry = git("merge-base", "--is-ancestor", FREEZE_COMMIT, commit)
        need(ancestry.returncode == 0, "Protocol freeze is not an ancestor of execution code")
        result["freeze_ancestor_of_code_commit"] = "verified"
    return result


def verify_provenance(summary: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
    provenance = summary["provenance"]
    for key in ("source_pdf_sha256", "source_pdf_bytes", "canonical_field_rows_sha256"):
        need(provenance[key] == source[key], f"Source provenance mismatch: {key}")
    need(provenance["source_url"] == SOURCE_URL and provenance["paper_doi"] == DOI,
         "Source citation differs from frozen source")
    need(provenance["protocol_freeze_commit"] == FREEZE_COMMIT, "Wrong frozen commit")
    need(provenance["protocol_sha256"] == PROTOCOL_SHA256,
         "Saved protocol digest differs from the independently pinned freeze")
    need(provenance["admission_prefit_sha256"] == ADMISSION_PREFIT_SHA256,
         "Saved source-admission digest differs from the independently pinned freeze")
    need(provenance["git_tracked_files_clean"] is True, "Execution did not report committed clean code")
    paths = {"protocol_sha256": "CURY_V27_FREEZE.md", "analysis_sha256": "cury_v27.py",
             "tests_sha256": "test_cury_v27.py", "admission_prefit_sha256": "cury_v27_admission_prefit.json"}
    commit = provenance["code_commit"]
    need(re.fullmatch(r"[a-f0-9]{40}", commit) is not None, "Invalid recorded code commit")
    for field, filename in paths.items():
        need(digest((BASE / filename).read_bytes()) == provenance[field],
             f"Current implementation/protocol file differs: {filename}")
    history = history_checks(commit, paths, provenance)
    need(re.fullmatch(r"[a-f0-9]{64}", provenance["extracted_text_sha256"]) is not None,
         "Missing extraction-byte digest")
    return {field: provenance[field] for field in paths} | {"code_commit": commit,
            "protocol_freeze_commit": FREEZE_COMMIT,
            "mandatory_content_hash_checks": "verified", "git_history": history}


def audit(source_pdf: Path, result_dir: Path) -> dict[str, Any]:
    marker = result_dir / "cury_v27_summary.json"
    need(marker.is_file(), "No completed saved result: refusing biological aggregation before execution")
    summary = json.loads(marker.read_text(encoding="utf-8"))
    need(summary["analysis_id"] == "cury_v27" and summary["schema_version"] == 1
         and summary["status"] == "complete", "Invalid completion marker")
    records, source = read_pdf(source_pdf)
    structure = structures(records)
    counts = admit(records, structure)
    provenance = verify_provenance(summary, source)
    with localcontext() as context:
        context.prec = 50
        expected = reconstruct(records, structure)
    comparison = Comparisons()
    saved_hashes = {}
    need(set(summary["output_files"]) == set(FILE_KEYS) | {"cury_v27_admission.json"},
         "Saved output-file manifest differs from required file set")
    for filename, info in summary["output_files"].items():
        data = (result_dir / filename).read_bytes()
        need(info["sha256"] == digest(data) and info["bytes"] == len(data),
             f"Saved output hash/length differs: {filename}")
        saved_hashes[filename] = digest(data)
        if filename in FILE_KEYS:
            actual = load_csv(result_dir / filename)
            need(info["rows"] == len(actual), f"Manifest row count differs: {filename}")
            comparison.rows(actual, expected[filename], FILE_KEYS[filename], filename)
    comparison.rows(summary["scopes"], expected["cury_v27_scopes.csv"],
                    ("scope", "weighting"), "summary.scopes")
    comparison.value(json.loads((result_dir / "cury_v27_admission.json").read_text(encoding="utf-8")),
                     admission_json(records, structure), "source_admission")
    comparison.value(summary["settings"], expected_settings(), "frozen_settings")
    need(summary["implementation_version"] == "1.0.0", "Unexpected implementation version")
    software = summary["software"]
    need(set(software) == {"python_version", "python_implementation", "platform", "pdftotext_version"}
         and all(isinstance(value, str) and value for value in software.values()),
         "Incomplete software provenance")
    # The source is never extracted with pdftotext here; querying its version
    # only describes the current environment. Different or unavailable optional
    # software does not override strict source/hash/value reconstruction checks.
    installed = None
    try:
        version = subprocess.run(["pdftotext", "-v"], capture_output=True, check=False)
        lines = (version.stdout + version.stderr).decode("utf-8", errors="replace").splitlines()
        if version.returncode == 0 and lines:
            installed = lines[0]
    except OSError:
        pass
    current_software = {"python_version": platform.python_version(),
                        "python_implementation": platform.python_implementation(),
                        "platform": platform.platform(), "pdftotext_version": installed}
    software_comparison = {
        key: ("unavailable" if current_software[key] is None else
              "match" if current_software[key] == original else "different")
        for key, original in software.items()
    }
    return {
        "analysis_id": "cury_v27_independent_audit", "status": "PASS",
        "method": "Original PDF/PyMuPDF/strict lexical parser; 50-digit Decimal aggregates",
        "no_model_fit": True, "all_saved_values_independently_reconstructed": True,
        "source": source, "source_counts": counts, "provenance": provenance,
        "output_row_counts": {name: len(rows) for name, rows in expected.items()},
        "fields_checked": comparison.fields_checked,
        "maximum_absolute_numeric_difference": comparison.maximum_absolute_numeric_difference,
        "absolute_numeric_tolerance": 2e-12, "saved_output_sha256": saved_hashes,
        "summary_sha256": digest(marker.read_bytes()),
        "audit_code_sha256": digest(Path(__file__).read_bytes()),
        "software": {"original_execution": software, "current_audit": current_software,
                     "comparison": software_comparison, "pymupdf": source["pymupdf_version"],
                     "version_difference_policy": "Recorded transparently; pinned source, content hashes and reconstructed values remain strict"},
        "scientific_limits": [
            "Descriptive reanalysis of previously published, selected observations",
            "Five fish ecosystems; seven-ecosystem panel is contextual",
            "Source-standardized relative availability; no physical one-third threshold",
            "Shared-exposure sensitivity does not establish independent prey replicates",
            "No confidence intervals, p-values, future forecasts, or causal claims",
        ],
    }


def self_test() -> dict[str, Any]:
    def record(index: int, series: int, ecosystem: str, year: int, bird: str, prey: str) -> Record:
        return Record((str(year), bird, prey, ecosystem, "color", f"bird{series}",
                       "prey", str(series)), index, 46, index)
    # Ecosystem A has two series; B has one. Equal-ecosystem and equal-series
    # weighting must not turn into equal-row weighting. The shared family uses
    # changing response availability, so its result must differ as specified.
    records = [
        record(1, 1, "A", 2000, "0", "-1"),
        record(2, 1, "A", 2001, "2", "1"),
        record(3, 1, "A", 2002, "4", "2"),
        record(4, 2, "A", 2000, "2", "-1"),
        record(5, 2, "A", 2001, "6", "1"),
        record(6, 2, "A", 2002, "NA", "2"),
        record(7, 3, "B", 2000, "5", "-1"),
        record(8, 3, "B", 2001, "4", "0"),
        record(9, 3, "B", 2002, "100", "NA"),
    ]
    families = ((1, 2), (3,))
    structure = structures(records, families)
    with localcontext() as context:
        context.prec = 50
        tables = reconstruct(records, structure, families, frozenset(("A", "B")))
    series = {row["source_series_id"]: row for row in tables["cury_v27_series.csv"]}
    need([series[sid]["contrast"] for sid in (1, 2, 3)] == [Decimal(3), Decimal(4), Decimal(-1)],
         "Synthetic per-series arithmetic failed")
    scopes = {(row["scope"], row["weighting"]): row for row in tables["cury_v27_scopes.csv"]}
    need(scopes[("fish_primary", "equal_series")]["mean_contrast"] == Decimal("1.25"),
         "Synthetic equal-ecosystem arithmetic failed")
    need(scopes[("fish_primary", "shared_exposure")]["mean_contrast"] == Decimal("1.0"),
         "Synthetic shared-exposure arithmetic failed")
    need(scopes[("fish_primary", "equal_series")]["leave_one_out_min"] == Decimal(-1)
         and scopes[("fish_primary", "equal_series")]["leave_one_out_max"] == Decimal("3.5"),
         "Synthetic leave-one-out arithmetic failed")
    missing = structure["membership"][-1]
    need(missing["missing_reason"] == "prey_missing" and missing["exposure_group_id"] == "",
         "Synthetic incomplete membership failed")
    collision = record(10, 2, "A", 2000, "NA", "-1")
    try:
        structures(records + [collision], families)
    except AuditError:
        pass
    else:
        raise AuditError("Missing-response collision was not rejected")
    test = Comparisons()
    test.value("0.75", Decimal("0.75"), "synthetic-valid")
    try:
        test.value("0.8", Decimal("0.75"), "synthetic-tamper")
    except AuditError:
        pass
    else:
        raise AuditError("Synthetic numeric tampering was not rejected")
    unavailable_calls = []
    def unavailable_history(command, **_kwargs):
        unavailable_calls.append(command)
        return subprocess.CompletedProcess(command, 128, stdout=b"", stderr=b"absent original git object")
    history = history_checks("a" * 40, {}, {}, runner=unavailable_history)
    need(history["original_code_commit_available"] is False
         and history["original_freeze_commit_available"] is False
         and history["freeze_ancestor_of_code_commit"] == "unavailable"
         and history["code_commit_contents"] == "unavailable"
         and len(unavailable_calls) == 2,
         "Unavailable original history was not reported honestly or caused a hard failure")
    return {"status": "PASS", "synthetic_checks": 8, "biological_contrasts_computed": False}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-pdf", type=Path)
    parser.add_argument("--results", type=Path, default=BASE / "cury_v27_results")
    parser.add_argument("--audit-output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--source-admission-only", action="store_true")
    mode.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        print(json.dumps(self_test(), indent=2))
        return
    if args.source_pdf is None:
        parser.error("--source-pdf is required except with --self-test")
    if args.source_admission_only:
        records, source = read_pdf(args.source_pdf)
        print(json.dumps({"status": "ADMISSION_PASS_NO_EFFECT_CALCULATION", "source": source,
                          "counts": admit(records, structures(records))}, indent=2))
        return
    destination = args.audit_output or args.results / "cury_v27_independent_audit.json"
    need(not destination.exists(), "Refusing to overwrite an existing independent audit")
    report = audit(args.source_pdf, args.results)
    with destination.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")
    print(json.dumps({"status": report["status"], "output": str(destination),
                      "fields_checked": report["fields_checked"],
                      "maximum_absolute_numeric_difference":
                          report["maximum_absolute_numeric_difference"]}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except AuditError as error:
        print(f"AUDIT FAIL: {error}", file=sys.stderr)
        raise SystemExit(1) from error
