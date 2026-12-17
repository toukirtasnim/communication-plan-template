import csv
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import communication_plan_check as checker  # noqa: E402

TODAY = date(2026, 12, 15)
HEADER = checker.REQUIRED_COLUMNS


def row(**overrides):
    base = {
        "id": "CP-01",
        "audience": "Project sponsor",
        "audience_type": "Sponsor",
        "purpose": "Keep the sponsor informed on progress and decisions",
        "message": "Progress, top risks, and decisions needed this month",
        "channel": "Meeting",
        "frequency": "Monthly",
        "owner": "Maya Chen",
        "format": "One-page brief",
        "feedback_route": "Decisions recorded in meeting notes",
        "escalation_route": "Phone call to sponsor same day",
        "next_due": "2027-01-12",
        "status": "Active",
    }
    base.update(overrides)
    return base


def valid_plan():
    """Sponsor + steering + team + business users: READY, no warnings."""
    return [
        row(),
        row(id="CP-02", audience="Steering group members",
            audience_type="Steering group",
            purpose="Agree readiness and budget with clinic leads",
            message="Milestone status and readiness criteria this fortnight",
            frequency="Every two weeks", owner="Jonas Weber",
            next_due="2026-12-29"),
        row(id="CP-03", audience="Project delivery team",
            audience_type="Project team",
            purpose="Keep the delivery team aligned on blockers",
            message="Priorities, blockers, and who owns each fix this week",
            channel="Chat", frequency="Weekly", owner="Priya Shah",
            next_due="2026-12-19"),
        row(id="CP-04", audience="Clinic reception staff",
            audience_type="Business users",
            purpose="Prepare reception staff for new booking screens",
            message="What changes at the front desk and where to get help",
            channel="Workshop", frequency="Weekly", owner="Sara Lindqvist",
            next_due="2026-12-22"),
    ]


def check(rows):
    return checker.check(rows, TODAY)


def has(messages, fragment):
    return any(fragment in message for message in messages)


class ValidPlanTests(unittest.TestCase):
    def test_valid_plan_is_ready_with_no_warnings(self):
        errors, warnings, counts = check(valid_plan())
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])
        self.assertEqual(checker.verdict(errors, warnings), "READY")
        self.assertEqual(counts["total"], 4)
        self.assertEqual(counts["active"], 4)

    def test_counts_definitions(self):
        _, _, counts = check(valid_plan())
        self.assertEqual(counts["audience_types_covered"], 4)
        self.assertEqual(counts["audience_types_total"], 8)
        self.assertEqual(counts["distinct_owners_active"], 4)
        self.assertEqual(counts["overdue"], 0)
        self.assertEqual(counts["missing_escalation_active"], 0)
        self.assertEqual(counts["one_way_active"], 0)
        self.assertEqual(counts["active_sponsor"], 1)
        self.assertEqual(counts["active_project_team"], 1)
        self.assertEqual(counts["by_audience_type"]["Sponsor"], 1)
        self.assertEqual(counts["by_frequency"]["Weekly"], 2)
        self.assertEqual(counts["by_status"]["Active"], 4)

    def test_enum_matching_is_case_insensitive(self):
        rows = valid_plan()
        rows[0]["audience_type"] = "sponsor"
        rows[0]["channel"] = "MEETING"
        rows[0]["frequency"] = "monthly"
        rows[0]["status"] = "active"
        errors, warnings, _ = check(rows)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_enum_whitespace_is_collapsed(self):
        rows = valid_plan()
        rows[1]["frequency"] = "  Every   two weeks "
        errors, _, _ = check(rows)
        self.assertEqual(errors, [])

    def test_planned_sponsor_does_not_cover_active_sponsor(self):
        rows = valid_plan()
        rows[0]["status"] = "Planned"
        errors, _, counts = check(rows)
        self.assertTrue(has(errors, "no Active Sponsor row"))
        self.assertEqual(counts["audience_types_covered"], 3)

    def test_by_counts_include_non_active_rows(self):
        rows = valid_plan()
        rows.append(row(id="CP-05", audience="Old vendor update",
                        audience_type="Vendor", status="Retired",
                        next_due="", owner="Ana Costa",
                        purpose="Vendor release alignment for the rollout",
                        message="Defect priorities and release dates weekly"))
        _, _, counts = check(rows)
        self.assertEqual(counts["by_audience_type"]["Vendor"], 1)
        self.assertEqual(counts["by_status"]["Retired"], 1)
        # Covered types are Active-only, so Vendor does not add coverage.
        self.assertEqual(counts["audience_types_covered"], 4)


class RowErrorTests(unittest.TestCase):
    def test_missing_id(self):
        rows = valid_plan(); rows[0]["id"] = ""
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "missing id"))

    def test_duplicate_id(self):
        rows = valid_plan(); rows[1]["id"] = "CP-01"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "duplicate id (first on row 2)"))

    def test_duplicate_id_is_case_insensitive(self):
        rows = valid_plan(); rows[1]["id"] = "cp-01"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "duplicate id"))

    def test_missing_audience(self):
        rows = valid_plan(); rows[0]["audience"] = " "
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "missing audience"))

    def test_missing_purpose(self):
        rows = valid_plan(); rows[0]["purpose"] = ""
        errors, warnings, _ = check(rows)
        self.assertTrue(has(errors, "missing purpose"))
        self.assertFalse(has(warnings, "purpose is"))

    def test_missing_message(self):
        rows = valid_plan(); rows[0]["message"] = ""
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "missing message"))

    def test_missing_owner(self):
        rows = valid_plan(); rows[0]["owner"] = ""
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "missing owner"))

    def test_missing_format(self):
        rows = valid_plan(); rows[0]["format"] = ""
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "missing format"))

    def test_missing_feedback_route(self):
        rows = valid_plan(); rows[0]["feedback_route"] = ""
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "missing feedback_route"))

    def test_invalid_audience_type(self):
        rows = valid_plan(); rows[0]["audience_type"] = "Boss"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "invalid audience_type 'Boss'"))

    def test_invalid_channel_names_one_primary_rule(self):
        rows = valid_plan(); rows[0]["channel"] = "Email and meeting"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "invalid channel"))
        self.assertTrue(has(errors, "one primary channel per row"))

    def test_invalid_frequency(self):
        rows = valid_plan(); rows[0]["frequency"] = "Fortnightly"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "invalid frequency 'Fortnightly'"))

    def test_invalid_status(self):
        rows = valid_plan(); rows[0]["status"] = "Live"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "invalid status 'Live'"))

    def test_blank_enum_is_invalid(self):
        rows = valid_plan(); rows[0]["channel"] = ""
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "invalid channel ''"))

    def test_one_way_feedback_none_on_active(self):
        rows = valid_plan(); rows[2]["feedback_route"] = "none"
        errors, _, counts = check(rows)
        self.assertTrue(has(errors, "one-way"))
        self.assertEqual(counts["one_way_active"], 1)

    def test_one_way_feedback_empty_routes_case_insensitive(self):
        for value in ("N/A", "-", "None"):
            with self.subTest(value=value):
                rows = valid_plan(); rows[2]["feedback_route"] = value
                errors, _, _ = check(rows)
                self.assertTrue(has(errors, "one-way"))

    def test_empty_route_feedback_on_paused_is_not_one_way_error(self):
        rows = valid_plan()
        rows.append(row(id="CP-05", audience="Old vendor update",
                        audience_type="Vendor", status="Paused",
                        feedback_route="none", next_due="",
                        owner="Ana Costa",
                        purpose="Vendor release alignment for the rollout",
                        message="Defect priorities and release dates weekly"))
        errors, _, _ = check(rows)
        self.assertFalse(has(errors, "one-way"))

    def test_sponsor_missing_escalation_is_error(self):
        rows = valid_plan(); rows[0]["escalation_route"] = ""
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "Active Sponsor row with no "
                                    "escalation_route"))

    def test_steering_missing_escalation_is_error(self):
        rows = valid_plan(); rows[1]["escalation_route"] = "n/a"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "Active Steering group row with no "
                                    "escalation_route"))

    def test_team_missing_escalation_is_counted_not_row_error(self):
        rows = valid_plan(); rows[2]["escalation_route"] = "-"
        errors, _, counts = check(rows)
        self.assertEqual(errors, [])
        self.assertEqual(counts["missing_escalation_active"], 1)

    def test_recurring_active_missing_next_due(self):
        for frequency in ("Daily", "Weekly", "Every two weeks", "Monthly"):
            with self.subTest(frequency=frequency):
                rows = valid_plan()
                rows[2]["frequency"] = frequency
                rows[2]["next_due"] = ""
                errors, _, _ = check(rows)
                self.assertTrue(has(errors, "with no next_due"))

    def test_non_recurring_active_may_omit_next_due(self):
        for frequency in ("Per milestone", "On trigger", "Once"):
            with self.subTest(frequency=frequency):
                rows = valid_plan()
                rows[2]["frequency"] = frequency
                rows[2]["next_due"] = ""
                errors, warnings, _ = check(rows)
                self.assertEqual(errors, [])
                self.assertEqual(warnings, [])

    def test_invalid_next_due(self):
        rows = valid_plan(); rows[0]["next_due"] = "12/01/2027"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "invalid next_due '12/01/2027'"))

    def test_compact_next_due_rejected(self):
        rows = valid_plan(); rows[0]["next_due"] = "20270112"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "invalid next_due '20270112'"))

    def test_impossible_next_due_rejected(self):
        rows = valid_plan(); rows[0]["next_due"] = "2027-02-30"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "invalid next_due"))

    def test_parse_date_strictness(self):
        self.assertEqual(checker.parse_date("2026-12-15"), TODAY)
        self.assertIsNone(checker.parse_date("20261215"))
        self.assertIsNone(checker.parse_date("2026-2-5"))
        self.assertIsNone(checker.parse_date(""))


class WholePlanErrorTests(unittest.TestCase):
    def test_no_active_rows(self):
        rows = valid_plan()
        for item in rows:
            item["status"] = "Planned"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "no Active rows"))

    def test_no_active_sponsor(self):
        rows = valid_plan()[1:]
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "no Active Sponsor row"))

    def test_no_active_project_team(self):
        rows = [r for r in valid_plan()
                if r["audience_type"] != "Project team"]
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "no Active Project team row"))

    def test_no_bad_news_route_at_all(self):
        rows = valid_plan()
        for item in rows:
            item["escalation_route"] = ""
        errors, _, counts = check(rows)
        self.assertTrue(has(errors, "no bad-news route"))
        self.assertEqual(counts["missing_escalation_active"], 4)

    def test_empty_route_escalation_is_no_bad_news_route(self):
        rows = valid_plan()
        for item in rows:
            item["escalation_route"] = "none"
        errors, _, _ = check(rows)
        self.assertTrue(has(errors, "no bad-news route"))

    def test_empty_rows_report_whole_plan_errors(self):
        errors, _, counts = check([])
        self.assertTrue(has(errors, "no Active rows"))
        self.assertEqual(counts["total"], 0)


class WarningTests(unittest.TestCase):
    def test_no_business_users_warning(self):
        rows = [r for r in valid_plan()
                if r["audience_type"] != "Business users"]
        errors, warnings, _ = check(rows)
        self.assertEqual(errors, [])
        self.assertTrue(has(warnings, "no Active Business users row"))

    def test_no_steering_group_warning(self):
        rows = [r for r in valid_plan()
                if r["audience_type"] != "Steering group"]
        errors, warnings, _ = check(rows)
        self.assertEqual(errors, [])
        self.assertTrue(has(warnings, "no Active Steering group row"))

    def test_overdue_active_warning_and_count(self):
        rows = valid_plan(); rows[2]["next_due"] = "2026-12-14"
        _, warnings, counts = check(rows)
        self.assertTrue(has(warnings, "is overdue"))
        self.assertEqual(counts["overdue"], 1)

    def test_due_today_is_not_overdue(self):
        rows = valid_plan(); rows[2]["next_due"] = "2026-12-15"
        _, warnings, counts = check(rows)
        self.assertEqual(warnings, [])
        self.assertEqual(counts["overdue"], 0)

    def test_overdue_planned_row_not_counted(self):
        rows = valid_plan()
        rows[2]["status"] = "Planned"
        rows[2]["next_due"] = "2026-12-01"
        _, warnings, counts = check(rows)
        self.assertEqual(counts["overdue"], 0)
        self.assertFalse(has(warnings, "is overdue"))

    def test_far_due_limits_per_frequency(self):
        cases = [("Daily", "2026-12-23", 7), ("Weekly", "2026-12-30", 14),
                 ("Every two weeks", "2027-01-13", 28),
                 ("Monthly", "2027-02-16", 62)]
        for frequency, due, limit in cases:
            with self.subTest(frequency=frequency):
                rows = valid_plan()
                rows[2]["frequency"] = frequency
                rows[2]["next_due"] = due
                _, warnings, _ = check(rows)
                self.assertTrue(has(warnings, f"more than {limit} days"))

    def test_due_exactly_at_far_limit_is_fine(self):
        rows = valid_plan()
        rows[2]["frequency"] = "Daily"
        rows[2]["next_due"] = "2026-12-22"
        _, warnings, _ = check(rows)
        self.assertEqual(warnings, [])

    def test_once_past_due_still_active_warns_twice(self):
        rows = valid_plan()
        rows[2]["frequency"] = "Once"
        rows[2]["next_due"] = "2026-12-01"
        _, warnings, _ = check(rows)
        self.assertTrue(has(warnings, "is overdue"))
        self.assertTrue(has(warnings, "Once communication with past"))

    def test_paused_with_next_due_warns(self):
        rows = valid_plan()
        rows.append(row(id="CP-05", audience="Old vendor update",
                        audience_type="Vendor", status="Paused",
                        next_due="2026-12-20", owner="Ana Costa",
                        purpose="Vendor release alignment for the rollout",
                        message="Defect priorities and release dates weekly"))
        _, warnings, _ = check(rows)
        self.assertTrue(has(warnings, "status Paused but next_due"))

    def test_retired_with_next_due_warns(self):
        rows = valid_plan()
        rows.append(row(id="CP-05", audience="Old vendor update",
                        audience_type="Vendor", status="Retired",
                        next_due="2026-12-20", owner="Ana Costa",
                        purpose="Vendor release alignment for the rollout",
                        message="Defect priorities and release dates weekly"))
        _, warnings, _ = check(rows)
        self.assertTrue(has(warnings, "status Retired but next_due"))

    def test_vague_owners_warn(self):
        for owner in ("tbd", "Team", "EVERYONE", "PMO", "n/a", "-"):
            with self.subTest(owner=owner):
                rows = valid_plan(); rows[2]["owner"] = owner
                _, warnings, _ = check(rows)
                self.assertTrue(has(warnings, "vague owner"))

    def test_short_purpose_warns(self):
        rows = valid_plan(); rows[0]["purpose"] = "Update"
        _, warnings, _ = check(rows)
        self.assertTrue(has(warnings, "purpose is 6 characters"))

    def test_short_message_warns(self):
        rows = valid_plan(); rows[0]["message"] = "Soon"
        _, warnings, _ = check(rows)
        self.assertTrue(has(warnings, "message is 4 characters"))

    def test_twenty_char_purpose_is_fine(self):
        rows = valid_plan(); rows[0]["purpose"] = "x" * 20
        _, warnings, _ = check(rows)
        self.assertEqual(warnings, [])

    def test_duplicate_audience_message_frequency_warns(self):
        rows = valid_plan()
        rows.append(dict(rows[2], id="CP-05", owner="Tom Alvarez"))
        _, warnings, _ = check(rows)
        self.assertTrue(has(warnings, "duplicate audience + message"))

    def test_same_audience_different_frequency_is_not_duplicate(self):
        rows = valid_plan()
        rows.append(dict(rows[2], id="CP-05", owner="Tom Alvarez",
                         frequency="Daily", next_due="2026-12-16"))
        _, warnings, _ = check(rows)
        self.assertFalse(has(warnings, "duplicate audience"))

    def test_owner_concentration_over_70_percent_warns(self):
        rows = valid_plan()
        rows.append(row(id="CP-05", audience="Software vendor",
                        audience_type="Vendor", owner="Maya Chen",
                        purpose="Keep vendor fixes aligned to go-live plan",
                        message="Defect priorities and release dates weekly",
                        frequency="Weekly", next_due="2026-12-18"))
        for item in rows:
            item["owner"] = "Maya Chen"
        rows[4]["owner"] = "Ana Costa"
        _, warnings, _ = check(rows)
        self.assertTrue(has(warnings, "owns 4 of 5 Active rows (80%"))

    def test_owner_concentration_needs_five_active_rows(self):
        rows = valid_plan()
        for item in rows:
            item["owner"] = "Maya Chen"
        _, warnings, _ = check(rows)
        self.assertFalse(has(warnings, "owns 4 of 4"))

    def test_owner_concentration_at_70_percent_is_fine(self):
        rows = valid_plan()
        for index in range(6):
            rows.append(row(
                id=f"CP-1{index}", audience=f"Audience number {index}",
                audience_type="Other",
                purpose=f"Purpose for audience number {index} in plan",
                message=f"Message for audience number {index} in plan",
                frequency="Weekly", next_due="2026-12-19",
                owner="Maya Chen" if index < 4 else f"Owner {index}"))
        for item in rows[:4]:
            item["owner"] = "Maya Chen" if item["id"] != "CP-04" else "Sara Lindqvist"
        # 7 of 10 Active rows owned by Maya Chen = exactly 70%.
        _, warnings, _ = check(rows)
        self.assertFalse(has(warnings, "more than 70%"))

    def test_regulator_missing_escalation_warns_not_errors(self):
        rows = valid_plan()
        rows.append(row(id="CP-05", audience="Regulator contact",
                        audience_type="Regulator/external",
                        escalation_route="", owner="David Kim",
                        purpose="Show data handling meets requirements",
                        message="Data protection checks and audit evidence",
                        frequency="Monthly", next_due="2027-01-09"))
        errors, warnings, _ = check(rows)
        self.assertEqual(errors, [])
        self.assertTrue(has(warnings, "Regulator/external row with no "
                                      "escalation_route"))

    def test_strict_turns_warnings_into_not_ready(self):
        rows = valid_plan(); rows[2]["next_due"] = "2026-12-01"
        errors, warnings, _ = check(rows)
        self.assertEqual(checker.verdict(errors, warnings), "READY")
        self.assertEqual(checker.verdict(errors, warnings, strict=True),
                         "NOT READY")


def csv_text(rows, header=HEADER):
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=header, lineterminator="\n",
                            extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


class LoadRowsTests(unittest.TestCase):
    def load(self, content, name="plan.csv"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / name
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        return checker.load_rows(str(path))

    def test_loads_valid_csv(self):
        rows, error = self.load(csv_text(valid_plan()))
        self.assertIsNone(error)
        self.assertEqual(len(rows), 4)

    def test_bom_is_handled(self):
        rows, error = self.load(b"\xef\xbb\xbf" +
                                csv_text(valid_plan()).encode())
        self.assertIsNone(error)
        self.assertEqual(rows[0]["id"], "CP-01")

    def test_missing_file(self):
        rows, error = checker.load_rows("/nonexistent/plan.csv")
        self.assertIsNone(rows)
        self.assertIn("file not found", error)

    def test_directory_is_input_error(self):
        rows, error = checker.load_rows(str(ROOT))
        self.assertIsNone(rows)
        self.assertIn("is a directory", error)

    def test_empty_file(self):
        rows, error = self.load("")
        self.assertIsNone(rows)
        self.assertIn("file is empty", error)

    def test_header_only_is_input_error(self):
        rows, error = self.load(csv_text([]))
        self.assertIsNone(rows)
        self.assertIn("header only", error)

    def test_header_plus_blank_lines_is_input_error(self):
        rows, error = self.load(csv_text([]) + "\n\n")
        self.assertIsNone(rows)
        self.assertIn("header only", error)

    def test_missing_columns_are_named(self):
        header = [c for c in HEADER if c not in ("owner", "status")]
        rows, error = self.load(csv_text(valid_plan(), header))
        self.assertIsNone(rows)
        self.assertIn("missing column(s): owner, status", error)

    def test_duplicate_header_rejected(self):
        rows, error = self.load(csv_text(valid_plan(), HEADER + ["owner"]))
        self.assertIsNone(rows)
        self.assertIn("duplicate column(s) in header: owner", error)

    def test_extra_column_is_ignored(self):
        text = csv_text(valid_plan(), HEADER + ["Flag"])
        rows, error = self.load(text)
        self.assertIsNone(error)
        self.assertEqual(len(rows), 4)

    def test_extra_field_in_row_rejected(self):
        text = csv_text(valid_plan()).replace("Active\n", "Active,extra\n", 1)
        rows, error = self.load(text)
        self.assertIsNone(rows)
        self.assertIn("more fields than the header", error)

    def test_header_width_cap(self):
        header = HEADER + [f"extra_{i}" for i in range(100)]
        rows, error = self.load(csv_text(valid_plan(), header))
        self.assertIsNone(rows)
        self.assertIn("header has", error)

    def test_field_length_cap(self):
        rows_in = valid_plan()
        rows_in[0]["message"] = "x" * 50
        with mock.patch.object(checker, "MAX_FIELD_CHARS", 40):
            rows, error = self.load(csv_text(rows_in))
        self.assertIsNone(rows)
        self.assertIn("field longer than 40 characters", error)

    def test_row_count_cap(self):
        with mock.patch.object(checker, "MAX_ROWS", 3):
            rows, error = self.load(csv_text(valid_plan()))
        self.assertIsNone(rows)
        self.assertIn("more than 3 communications", error)

    def test_file_size_cap(self):
        with mock.patch.object(checker, "MAX_FILE_BYTES", 100):
            rows, error = self.load(csv_text(valid_plan()))
        self.assertIsNone(rows)
        self.assertIn("file is larger than 100 bytes", error)

    def test_nul_byte_rejected(self):
        rows, error = self.load(b"id,audience\x00\n")
        self.assertIsNone(rows)
        self.assertIn("NUL byte", error)

    def test_invalid_utf8_rejected(self):
        rows, error = self.load(b"\xff\xfe\xfd")
        self.assertIsNone(rows)
        self.assertIn("not valid UTF-8", error)

    def test_header_case_is_insensitive(self):
        lines = csv_text(valid_plan()).splitlines()
        lines[0] = lines[0].upper()
        rows, error = self.load("\n".join(lines) + "\n")
        self.assertIsNone(error)
        self.assertEqual(rows[0]["audience_type"], "Sponsor")


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "communication_plan_check.py"),
             *args], capture_output=True, text=True, cwd=ROOT)

    def write_plan(self, rows):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "plan.csv"
        path.write_text(csv_text(rows), encoding="utf-8")
        return tmp, path

    def test_clean_example_ready_exit_0(self):
        result = self.run_cli("examples/clean-communication-plan.csv",
                              "--today", "2026-12-15")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("READY: 10 communication(s)", result.stdout)
        self.assertIn("8 of 8 audience types covered", result.stdout)
        self.assertNotIn("WARNING", result.stdout)

    def test_root_csv_matches_clean_example(self):
        self.assertEqual((ROOT / "communication-plan.csv").read_bytes(),
                         (ROOT / "examples" /
                          "clean-communication-plan.csv").read_bytes())

    def test_broken_example_not_ready_exit_1(self):
        result = self.run_cli("examples/broken-communication-plan.csv",
                              "--today", "2026-12-15")
        self.assertEqual(result.returncode, 1)
        self.assertIn("NOT READY: 6 communication(s)", result.stdout)
        self.assertIn("no Active Sponsor row", result.stdout)
        self.assertIn("no Active Project team row", result.stdout)
        self.assertIn("no bad-news route", result.stdout)

    def test_blank_example_exit_2(self):
        result = self.run_cli("examples/blank-communication-plan.csv",
                              "--today", "2026-12-15")
        self.assertEqual(result.returncode, 2)
        self.assertIn("header only", result.stderr)

    def test_missing_file_exit_2(self):
        result = self.run_cli("no-such-plan.csv")
        self.assertEqual(result.returncode, 2)
        self.assertIn("file not found", result.stderr)

    def test_bad_today_exit_2(self):
        result = self.run_cli("examples/clean-communication-plan.csv",
                              "--today", "15-12-2026")
        self.assertEqual(result.returncode, 2)

    def test_compact_today_exit_2(self):
        result = self.run_cli("examples/clean-communication-plan.csv",
                              "--today", "20261215")
        self.assertEqual(result.returncode, 2)

    def test_strict_flag_fails_on_warnings(self):
        rows = valid_plan(); rows[2]["next_due"] = "2026-12-01"
        _, path = self.write_plan(rows)
        relaxed = self.run_cli(str(path), "--today", "2026-12-15")
        strict = self.run_cli(str(path), "--today", "2026-12-15", "--strict")
        self.assertEqual(relaxed.returncode, 0)
        self.assertEqual(strict.returncode, 1)
        self.assertIn("NOT READY", strict.stdout)

    def test_json_shape(self):
        result = self.run_cli("examples/clean-communication-plan.csv",
                              "--today", "2026-12-15", "--json")
        self.assertEqual(result.returncode, 0)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["verdict"], "READY")
        self.assertEqual(payload["errors"], [])
        self.assertEqual(payload["warnings"], [])
        counts = payload["counts"]
        self.assertEqual(counts["total"], 10)
        self.assertEqual(counts["active"], 10)
        self.assertEqual(counts["audience_types_covered"], 8)
        self.assertEqual(counts["distinct_owners_active"], 8)
        self.assertEqual(counts["by_status"]["Active"], 10)
        self.assertEqual(set(counts["by_audience_type"]),
                         set(checker.AUDIENCE_TYPES))
        self.assertEqual(set(counts["by_frequency"]),
                         set(checker.FREQUENCIES))

    def test_json_broken_has_errors(self):
        result = self.run_cli("examples/broken-communication-plan.csv",
                              "--today", "2026-12-15", "--json")
        self.assertEqual(result.returncode, 1)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["verdict"], "NOT READY")
        self.assertTrue(payload["errors"])
        self.assertTrue(payload["warnings"])

    def test_report_written(self):
        tmp, path = self.write_plan(valid_plan())
        report = Path(tmp.name) / "report.md"
        result = self.run_cli(str(path), "--today", "2026-12-15",
                              "--report", str(report))
        self.assertEqual(result.returncode, 0, result.stderr)
        text = report.read_text(encoding="utf-8")
        self.assertIn("# Communication plan check", text)
        self.assertIn("**Verdict: READY**", text)
        self.assertIn("## By audience type (all rows)", text)

    def test_report_refuses_to_overwrite_input(self):
        _, path = self.write_plan(valid_plan())
        before = path.read_bytes()
        result = self.run_cli(str(path), "--report", str(path))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(path.read_bytes(), before)

    def test_report_refuses_symlink_alias_of_input(self):
        tmp, path = self.write_plan(valid_plan())
        alias = Path(tmp.name) / "alias.md"
        try:
            os.symlink(path, alias)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks unavailable")
        before = path.read_bytes()
        result = self.run_cli(str(path), "--report", str(alias))
        self.assertEqual(result.returncode, 2)
        self.assertEqual(path.read_bytes(), before)

    def test_report_to_missing_directory_exit_2(self):
        tmp, path = self.write_plan(valid_plan())
        result = self.run_cli(str(path), "--report",
                              str(Path(tmp.name) / "nope" / "report.md"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot write report", result.stderr)

    def test_help_states_rules(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("one primary channel per row", result.stdout)
        self.assertIn("no bad-news route", result.stdout)
        self.assertIn("more than 70%", result.stdout)

    def test_no_arguments_exit_2(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)

    def test_demo_script(self):
        result = subprocess.run(["sh", "examples/demo.sh"],
                                capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("READY", result.stdout)
        self.assertIn("NOT READY", result.stdout)


if __name__ == "__main__":
    unittest.main()
