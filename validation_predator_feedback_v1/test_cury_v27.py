"""Small synthetic contract tests for v27; never open or score the biological PDF."""

import csv
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cury_v27 import (
    ANNOTATED_SOURCE_LINE, ProtocolError, SOURCE_BYTES, csv_bytes,
    ecosystem_statistics, exposure_groups, family_statistics, json_bytes,
    parse_layout_text, parse_record_line, read_pinned_pdf, run_analysis,
    scope_statistics, series_statistics, source_admission, source_membership,
)


def record(index, series, year, bird, prey, ecosystem="A", *, page=46, line=None):
    tokens = [str(year), "NA" if bird is None else str(bird), "NA" if prey is None else str(prey),
              ecosystem, "blue", f"bird {series}", f"prey series {series}", str(series)]
    source = ";".join("NA" if i in (1, 2) and value == "NA" else f'"{value}"'
                      for i, value in enumerate(tokens))
    return parse_record_line(source, record_index=index, pdf_page=page,
                             page_line=index + 8 if line is None else line)


def add_series(rows, series, ecosystem, low, high):
    for j, bird in enumerate(low):
        rows.append(record(len(rows) + 1, series, 2000 + j, bird, -(j + 1), ecosystem))
    for j, bird in enumerate(high):
        rows.append(record(len(rows) + 1, series, 2000 + len(low) + j, bird, j + 1, ecosystem))


def aggregates(rows, families, scopes):
    groups = exposure_groups(rows, families)
    series = series_statistics(rows, families, minimum_side_count=1)
    family_rows = family_statistics(rows, groups, families, minimum_side_count=1)
    ecosystems = ecosystem_statistics(series, family_rows)
    summaries, omissions = scope_statistics(ecosystems, scopes)
    return groups, series, family_rows, ecosystems, summaries, omissions


class ParserAndMembershipTests(unittest.TestCase):
    def test_parser_retains_exact_tokens_and_physical_identity(self):
        source = '"2001";NA;"-0.10000000000000001";"A";"blue";"bird 1";"prey series 1";"1"'
        row = parse_record_line(source, record_index=7, pdf_page=47, page_line=13)
        self.assertEqual(row.fields, ("2001", "NA", "-0.10000000000000001", "A", "blue", "bird 1", "prey series 1", "1"))
        self.assertEqual((row.source_record_index, row.source_pdf_page, row.source_page_line), (7, 47, 13))
        self.assertIsNone(row.bird_z)
        self.assertEqual(row.prey_category, "below_zero")
        self.assertFalse(row.complete)

    def test_only_verified_annotation_at_exact_location_is_removed(self):
        corrected = parse_record_line(ANNOTATED_SOURCE_LINE, record_index=51, pdf_page=46, page_line=59)
        self.assertTrue(corrected.annotation_corrected)
        self.assertEqual(corrected.source_series_id, 3)
        self.assertEqual(corrected.fields[0:3], ("1994", "2.09971226149545", "-0.862536972858416"))
        with self.assertRaisesRegex(ProtocolError, "unexpected source location"):
            parse_record_line(ANNOTATED_SOURCE_LINE, record_index=50, pdf_page=46, page_line=58)
        with self.assertRaises(ProtocolError):
            parse_record_line(ANNOTATED_SOURCE_LINE[:-1] + "3", record_index=51, pdf_page=46, page_line=59)
        # The unannotated row is parsed without inventing a correction; the real
        # source admission gate separately requires the one frozen correction.
        plain = parse_record_line(ANNOTATED_SOURCE_LINE[:-1], record_index=51, pdf_page=46, page_line=59)
        self.assertFalse(plain.annotation_corrected)

    def test_parser_rejects_missing_extra_unquoted_and_nonfinite_fields(self):
        valid = '"2000";"1";"-1";"A";"blue";"bird";"prey";"1"'
        malformed = [valid.rsplit(";", 1)[0], valid + ';"extra"', valid.replace('"2000"', '2000'),
                     valid.replace(';"1";', ';"nan";', 1), valid.replace(';"1";', ';"inf";', 1),
                     valid.replace(';"1";', ';"1e9999";', 1), valid.replace(';"1";', ';"NA";', 1),
                     valid + "2", valid[:-1]]
        for text in malformed:
            with self.subTest(text=text), self.assertRaises(ProtocolError):
                parse_record_line(text, record_index=1, pdf_page=46, page_line=9)

    def test_layout_preserves_printed_order_pages_and_blank_line_offsets(self):
        one = '"2000";"1";"-1";"A";"blue";"bird";"prey";"1"'
        two = one.replace('"2000"', '"2001"')
        three = one.replace('"2000"', '"2002"')
        page46 = "35\n\n\n\nHeader\nSynthetic prose one\nSynthetic prose two\nSynthetic prose three\n" + one + "\n" + two
        page47 = "36\n\n" + three
        text = "\f".join([""] * 45 + [page46, page47])
        rows, layout = parse_layout_text(text, pages=(46, 47))
        self.assertEqual([(r.source_record_index, r.source_pdf_page, r.source_page_line) for r in rows],
                         [(1, 46, 9), (2, 46, 10), (3, 47, 3)])
        self.assertEqual(layout["records_per_page"], [2, 1])
        self.assertEqual(layout["annotation_decisions"], [])
        with self.assertRaisesRegex(ProtocolError, "Unexpected text"):
            parse_layout_text(text + "\nunrecognized record fragment", pages=(46, 47))

    def test_all_missingness_patterns_keep_membership_and_exposure_support(self):
        rows = [record(1, 1, 2000, 1, -1), record(2, 1, 2001, 3, 1),
                record(3, 1, 2002, None, -2), record(4, 1, 2003, 999, None),
                record(5, 1, 2004, None, None)]
        admission = source_admission(rows, ((1,),), minimum_side_count=1)
        self.assertEqual((admission["n_records"], admission["n_complete"], admission["n_incomplete"]), (5, 2, 3))
        self.assertEqual((admission["per_series"][0]["missing_bird"], admission["per_series"][0]["missing_prey"]), (2, 2))
        groups = exposure_groups(rows, ((1,),))
        self.assertEqual((len(groups), sum(bool(g.observed) for g in groups)), (3, 2))
        membership = source_membership(rows, groups, ((1,),))
        self.assertEqual([r["source_record_index"] for r in membership], [1, 2, 3, 4, 5])
        self.assertEqual([r["missing_reason"] for r in membership],
                         ["complete", "complete", "bird_missing", "prey_missing", "bird_and_prey_missing"])
        self.assertEqual(membership[2]["exposure_group_id"], "f01_g003")
        self.assertEqual(membership[3]["exposure_group_id"], "")
        self.assertEqual(membership[4]["exposure_group_id"], "")
        self.assertEqual(groups[2].public_row()["source_record_ids"], [3])
        self.assertEqual(groups[2].public_row()["observed_record_ids"], [])
        self.assertFalse(groups[2].public_row()["included"])
        self.assertNotIn("bird_z", membership[0])
        self.assertNotIn("prey_z", groups[0].public_row())
        self.assertNotIn("mean_bird", groups[0].public_row())

    def test_incomplete_response_cannot_hide_within_series_collision(self):
        rows = [record(1, 1, 2004, 2, -1), record(2, 1, 2004, None, -1)]
        with self.assertRaisesRegex(ProtocolError, "Within-series exact exposure key collision"):
            exposure_groups(rows, ((1,),))

    def test_exposure_keys_use_exact_token_year_and_family_without_rounding(self):
        rows = [record(1, 1, 2004, 0, "-0.1"), record(2, 1, 2004, 1, "-0.10000000000000001"),
                record(3, 2, 2004, 2, "-0.1"), record(4, 2, 2005, 3, "-0.1"),
                record(5, 3, 2004, 4, "-0.1")]
        groups = exposure_groups(rows, ((1, 2), (3,)))
        self.assertEqual([g.public_row()["source_record_ids"] for g in groups], [[1, 3], [2], [4], [5]])
        self.assertEqual([g.exposure_group_id for g in groups], ["f01_g001", "f01_g002", "f01_g003", "f02_g001"])
        self.assertNotEqual(groups[0].public_row()["prey_token_sha256"], groups[1].public_row()["prey_token_sha256"])
        numerically_equal = [record(1, 1, 2004, 0, "-1"), record(2, 2, 2004, 1, "-1.0")]
        with self.assertRaisesRegex(ProtocolError, "Numerically equal prey values"):
            exposure_groups(numerically_equal, ((1, 2),))


class AggregationTests(unittest.TestCase):
    def test_primary_weights_series_then_ecosystems_and_omits_arithmetically(self):
        rows = []
        add_series(rows, 1, "A", [0], [2])                 # Contrast 2, two observations.
        add_series(rows, 2, "A", [2, 2, 2], [8])           # Contrast 6, four observations.
        add_series(rows, 3, "B", [5, 5], [3, 3, 3, 3])     # Contrast -2, six observations.
        values = aggregates(rows, ((1,), (2,), (3,)), {"toy": ("A", "B")})
        ecosystem = {(r["weighting"], r["ecosystem"]): r for r in values[3]}
        self.assertEqual(ecosystem[("equal_series", "A")]["contrast"], 4)
        self.assertEqual(ecosystem[("equal_series", "B")]["contrast"], -2)
        scope = next(r for r in values[4] if r["weighting"] == "equal_series")
        self.assertEqual(scope["mean_contrast"], 1)
        self.assertEqual((scope["n_records"], scope["n_series"], scope["n_ecosystems"]), (12, 3, 2))
        self.assertEqual((scope["positive_ecosystems"], scope["negative_ecosystems"], scope["zero_ecosystems"]), (1, 1, 0))
        self.assertEqual((scope["leave_one_out_min"], scope["leave_one_out_max"]), (-2, 4))
        self.assertEqual([(r["omitted_ecosystem"], r["mean_contrast"]) for r in values[5]
                          if r["weighting"] == "equal_series"], [("A", -2), ("B", 4)])
        # A much longer first series still gets the same series/ecosystem weights.
        longer = []
        add_series(longer, 1, "A", [0] * 10, [2] * 10)
        add_series(longer, 2, "A", [2, 2, 2], [8])
        add_series(longer, 3, "B", [5, 5], [3, 3, 3, 3])
        prolonged = aggregates(longer, ((1,), (2,), (3,)), {"toy": ("A", "B")})
        self.assertEqual(prolonged[4][0]["mean_contrast"], 1)

    def test_shared_exposure_averages_available_birds_then_groups_and_families(self):
        rows = []
        # Exposure means in family 1 are low:5,0 and high:8,8; hence 8-2.5=5.5.
        # Missing observations change the bird count, not each exposure's weight.
        for sid, birds in ((1, (0, 0, 8, 8, None)), (2, (10, None, 8, None, None))):
            for year, prey, bird in zip(range(2000, 2005), (-1, -2, 1, 2, 3), birds):
                rows.append(record(len(rows) + 1, sid, year, bird, prey))
        add_series(rows, 3, "A", [4], [0])      # Separate family contrast -4.
        add_series(rows, 4, "B", [0], [1])      # Separate ecosystem contrast 1.
        groups, series, families, ecosystems, scopes, _ = aggregates(
            rows, ((1, 2), (3,), (4,)), {"toy": ("A", "B")})
        family = families[0]
        self.assertEqual((family["n_records"], family["n_complete"], family["n_groups"]), (10, 6, 4))
        self.assertEqual((family["n_low"], family["n_high"]), (2, 2))
        self.assertEqual((family["mean_bird_low"], family["mean_bird_high"], family["contrast"]), (2.5, 8, 5.5))
        self.assertEqual(groups[4].public_row()["n_observed_members"], 0)
        self.assertFalse(groups[4].public_row()["included"])
        shared_a = next(r for r in ecosystems if r["ecosystem"] == "A" and r["weighting"] == "shared_exposure")
        self.assertEqual(shared_a["contrast"], 0.75)  # Equal families: (5.5-4)/2.
        shared_scope = next(r for r in scopes if r["weighting"] == "shared_exposure")
        self.assertEqual(shared_scope["mean_contrast"], 0.875)  # Equal ecosystems: (0.75+1)/2.
        ordinary_scope = next(r for r in scopes if r["weighting"] == "equal_series")
        self.assertAlmostEqual(ordinary_scope["mean_contrast"], 5 / 6)
        self.assertEqual([r["contrast"] for r in series], [8, -2, -4, 1])

    def test_original_zero_and_supplied_response_scale_survive_missingness(self):
        rows = [record(1, 1, 2000, 0, -100), record(2, 1, 2001, 2, -0.1),
                record(3, 1, 2002, 10, 0), record(4, 1, 2003, 14, 1),
                record(5, 1, 2004, None, 10000), record(6, 1, 2005, 999, None)]
        result = series_statistics(rows, ((1,),), minimum_side_count=1)[0]
        self.assertEqual((result["n_low"], result["n_high"], result["n_complete"]), (2, 2, 4))
        self.assertEqual((result["mean_bird_low"], result["mean_bird_high"], result["contrast"]), (1, 12, 11))
        self.assertEqual(rows[2].prey_category, "at_or_above_zero")
        # Recentering complete prey would move -0.1 to the high group; using
        # all prey would instead move every complete record to the low group.
        # Re-estimating the bird SD would also change the expected 11.

    def test_frozen_minimum_support_is_required_before_aggregation(self):
        rows = []
        add_series(rows, 1, "A", [0] * 4, [1] * 5)
        with self.assertRaisesRegex(ProtocolError, "Insufficient frozen side support"):
            source_admission(rows, ((1,),))
        with self.assertRaisesRegex(ProtocolError, "Insufficient observations"):
            series_statistics(rows, ((1,),))


class ExecutionBoundaryTests(unittest.TestCase):
    def test_pinned_source_and_existing_output_fail_before_analysis(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            pdf = directory / "synthetic.pdf"
            pdf.write_bytes(b"0" * SOURCE_BYTES)
            with patch("cury_v27.subprocess.run") as extraction:
                with self.assertRaisesRegex(ProtocolError, "SHA256 mismatch"):
                    read_pinned_pdf(pdf)
                extraction.assert_not_called()
            out = directory / "completed"
            out.mkdir()
            marker = out / "cury_v27_summary.json"
            marker.write_bytes(b'{"status":"complete"}\n')
            with patch("cury_v27.frozen_execution_metadata") as metadata:
                with self.assertRaisesRegex(ProtocolError, "never overwritten"):
                    run_analysis(pdf, out)
                metadata.assert_not_called()
            self.assertEqual(marker.read_bytes(), b'{"status":"complete"}\n')
            self.assertEqual(list(out.iterdir()), [marker])

    def test_output_serialization_rejects_nonfinite_and_preserves_list_membership(self):
        with self.assertRaises(ValueError):
            json_bytes({"contrast": float("nan")})
        with self.assertRaises(ValueError):
            csv_bytes([{"contrast": float("inf")}])
        payload = csv_bytes([{"source_record_ids": [1, 4, 9], "included": True, "n_observed_members": 3}])
        parsed = next(csv.DictReader(io.StringIO(payload.decode("utf-8"))))
        self.assertEqual(parsed, {"source_record_ids": "[1,4,9]", "included": "True", "n_observed_members": "3"})


if __name__ == "__main__":
    unittest.main()
