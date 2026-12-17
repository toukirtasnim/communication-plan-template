#!/usr/bin/env python3
"""Validate a communication plan CSV so nobody is left chasing updates.

A communication plan fails in a quiet way: the sponsor hears bad news
last, the project team has no regular update, every message is one-way
with no feedback route, and nobody knows where an escalation goes.
This checker reads one CSV plan (one row per communication) and says
READY or NOT READY, naming every problem: a missing sponsor or
project-team row, no bad-news (escalation) route at all, ownerless or
one-way communications, and overdue next_due dates.

Offline, Python standard library only, read-only unless --report is used.
"""
import argparse
import csv
import io
import json
import os
import re
import sys
from datetime import date

REQUIRED_COLUMNS = [
    "id", "audience", "audience_type", "purpose", "message", "channel",
    "frequency", "owner", "format", "feedback_route", "escalation_route",
    "next_due", "status",
]
AUDIENCE_TYPES = [
    "Sponsor", "Steering group", "Project team", "Business users",
    "Vendor", "Support/operations", "Regulator/external", "Other",
]
CHANNELS = [
    "Meeting", "Email", "Dashboard/report", "Chat", "Intranet",
    "Workshop", "Phone/video call", "Other",
]
FREQUENCIES = [
    "Daily", "Weekly", "Every two weeks", "Monthly", "Per milestone",
    "On trigger", "Once",
]
STATUSES = ["Active", "Planned", "Paused", "Retired"]
RECURRING_FREQUENCIES = {"Daily", "Weekly", "Every two weeks", "Monthly"}
FAR_DUE_LIMITS = {
    "Daily": 7,
    "Weekly": 14,
    "Every two weeks": 28,
    "Monthly": 62,
}
EMPTY_ROUTES = {"none", "n/a", "-"}
VAGUE_OWNERS = {"tbd", "team", "everyone", "pmo", "n/a", "-"}
MIN_PURPOSE_MESSAGE_CHARS = 20
OWNER_CONCENTRATION_PERCENT = 70
OWNER_CONCENTRATION_MIN_ACTIVE = 5
MAX_FILE_BYTES = 10_000_000
MAX_ROWS = 10_000
MAX_FIELD_CHARS = 10_000
MAX_HEADER_COLUMNS = 100

RULES_TEXT = (
    "Rules: Every row needs a unique id; an audience, purpose, message, "
    "owner, format, and feedback_route; and valid audience_type (Sponsor, "
    "Steering group, Project team, Business users, Vendor, "
    "Support/operations, Regulator/external, Other), channel (Meeting, "
    "Email, Dashboard/report, Chat, Intranet, Workshop, Phone/video "
    "call, Other -- one primary channel per row; add a row for a second "
    "channel), frequency (Daily, Weekly, Every two weeks, Monthly, Per "
    "milestone, On trigger, Once), and status (Active, Planned, Paused, "
    "Retired). Enum values are matched case-insensitively. A "
    "feedback_route of none, n/a, or - on an Active row is a one-way "
    "error. escalation_route is required on Active Sponsor and Steering "
    "group rows (blank, none, n/a, or - counts as missing). Whole-plan "
    "errors: no Active rows; no Active Sponsor row; no Active Project "
    "team row; no Active row with an escalation_route at all (no "
    "bad-news route). An Active row with a recurring frequency (Daily, "
    "Weekly, Every two weeks, Monthly) needs next_due; any next_due "
    "present must be a valid YYYY-MM-DD date. Warnings: no Active "
    "Business users row; no Active Steering group row; overdue next_due "
    "on an Active row; next_due implausibly far for its frequency "
    "(Daily more than 7 days, Weekly more than 14 days, Every two "
    "weeks more than 28 days, Monthly more than 62 days after today); "
    "Once with a past next_due still Active; a Paused or Retired row "
    "with next_due still set; a vague owner (tbd, team, everyone, pmo, "
    "n/a, or -); purpose or message under 20 characters; duplicate "
    "audience + message + frequency; one owner on more than 70% of "
    "Active rows (when there are at least 5 Active rows); "
    "escalation_route missing on an Active Regulator/external row. "
    "Summary definitions: audience types covered counts distinct "
    "audience_type values among Active rows (of 8); distinct owners "
    "counts distinct owners among Active rows; overdue counts Active "
    "rows with next_due before today; missing-escalation counts Active "
    "rows with no escalation_route; by audience_type, frequency, and "
    "status count all rows with a valid value."
)


def _normalise(value):
    return " ".join((value or "").strip().casefold().split())


def _lookup(values):
    return {_normalise(value): value for value in values}


AUDIENCE_TYPE_LOOKUP = _lookup(AUDIENCE_TYPES)
CHANNEL_LOOKUP = _lookup(CHANNELS)
FREQUENCY_LOOKUP = _lookup(FREQUENCIES)
STATUS_LOOKUP = _lookup(STATUSES)


def parse_date(value):
    """Strict YYYY-MM-DD only; return a date or None."""
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or ""):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _field(row, name):
    return (row.get(name) or "").strip()


def _route_missing(value):
    return not value or _normalise(value) in EMPTY_ROUTES


def check(rows, today):
    """Return (errors, warnings, counts) for parsed CSV rows (list of dicts)."""
    errors, warnings = [], []
    counts = {
        "total": len(rows),
        "active": 0,
        "audience_types_covered": 0,
        "audience_types_total": len(AUDIENCE_TYPES),
        "distinct_owners_active": 0,
        "overdue": 0,
        "missing_escalation_active": 0,
        "one_way_active": 0,
        "active_sponsor": 0,
        "active_project_team": 0,
        "by_audience_type": {value: 0 for value in AUDIENCE_TYPES},
        "by_frequency": {value: 0 for value in FREQUENCIES},
        "by_status": {value: 0 for value in STATUSES},
    }
    seen_ids = {}
    seen_communications = {}
    active_types = set()
    active_owners = {}
    active_owner_display = {}
    any_active_escalation = False

    for line, row in enumerate(rows, start=2):
        row_id = _field(row, "id")
        label = row_id or f"row {line}"

        if not row_id:
            errors.append(f"row {line}: missing id -- give every "
                          "communication a short unique id, e.g. CP-01")
        elif _normalise(row_id) in seen_ids:
            errors.append(
                f"{label}: duplicate id (first on row "
                f"{seen_ids[_normalise(row_id)]}) -- ids are how "
                "communications get referenced, so they must be unique")
        else:
            seen_ids[_normalise(row_id)] = line

        audience = _field(row, "audience")
        if not audience:
            errors.append(f"{label}: missing audience -- who is this "
                          "communication for?")

        audience_type = AUDIENCE_TYPE_LOOKUP.get(
            _normalise(_field(row, "audience_type")))
        if audience_type is None:
            errors.append(
                f"{label}: invalid audience_type "
                f"'{_field(row, 'audience_type')}' (use one of: "
                f"{', '.join(AUDIENCE_TYPES)})")
        else:
            counts["by_audience_type"][audience_type] += 1

        purpose = _field(row, "purpose")
        if not purpose:
            errors.append(f"{label}: missing purpose -- why does this "
                          "audience need to hear from the project?")
        elif len(purpose) < MIN_PURPOSE_MESSAGE_CHARS:
            warnings.append(
                f"{label}: purpose is {len(purpose)} characters (under "
                f"{MIN_PURPOSE_MESSAGE_CHARS}) -- too vague to judge "
                "whether the message lands")

        message = _field(row, "message")
        if not message:
            errors.append(f"{label}: missing message -- what is the key "
                          "message this audience receives?")
        elif len(message) < MIN_PURPOSE_MESSAGE_CHARS:
            warnings.append(
                f"{label}: message is {len(message)} characters (under "
                f"{MIN_PURPOSE_MESSAGE_CHARS}) -- too vague to send; "
                "say what the audience will actually hear")

        channel = CHANNEL_LOOKUP.get(_normalise(_field(row, "channel")))
        if channel is None:
            errors.append(
                f"{label}: invalid channel '{_field(row, 'channel')}' "
                f"(use one of: {', '.join(CHANNELS)}; one primary "
                "channel per row -- add a row for a second channel)")

        frequency = FREQUENCY_LOOKUP.get(
            _normalise(_field(row, "frequency")))
        if frequency is None:
            errors.append(
                f"{label}: invalid frequency '{_field(row, 'frequency')}' "
                f"(use one of: {', '.join(FREQUENCIES)})")
        else:
            counts["by_frequency"][frequency] += 1

        owner = _field(row, "owner")
        if not owner:
            errors.append(f"{label}: missing owner -- name one person "
                          "who sends this, not a team")
        elif _normalise(owner) in VAGUE_OWNERS:
            warnings.append(
                f"{label}: vague owner '{owner}' -- name one person; "
                "'team', 'everyone', or 'tbd' means nobody sends it")

        if not _field(row, "format"):
            errors.append(f"{label}: missing format -- what does the "
                          "audience actually receive, e.g. one-page "
                          "brief, dashboard link, slide deck?")

        feedback_route = _field(row, "feedback_route")
        if not feedback_route:
            errors.append(f"{label}: missing feedback_route -- how does "
                          "this audience reply, ask, or push back?")

        escalation_route = _field(row, "escalation_route")
        escalation_missing = _route_missing(escalation_route)

        status = STATUS_LOOKUP.get(_normalise(_field(row, "status")))
        if status is None:
            errors.append(
                f"{label}: invalid status '{_field(row, 'status')}' "
                f"(use one of: {', '.join(STATUSES)})")
        else:
            counts["by_status"][status] += 1
        is_active = status == "Active"

        raw_due = _field(row, "next_due")
        due = parse_date(raw_due) if raw_due else None
        if raw_due and due is None:
            errors.append(
                f"{label}: invalid next_due '{raw_due}' (use YYYY-MM-DD)")

        if audience and message:
            key = (_normalise(audience), _normalise(message),
                   frequency or _normalise(_field(row, "frequency")))
            if key in seen_communications:
                warnings.append(
                    f"{label}: duplicate audience + message + frequency "
                    f"(first on row {seen_communications[key]}) -- merge "
                    "the rows, or say what is different this time")
            else:
                seen_communications[key] = line

        if is_active:
            counts["active"] += 1
            if audience_type is not None:
                active_types.add(audience_type)
            if audience_type == "Sponsor":
                counts["active_sponsor"] += 1
            if audience_type == "Project team":
                counts["active_project_team"] += 1
            if owner:
                owner_key = _normalise(owner)
                active_owners[owner_key] = active_owners.get(owner_key, 0) + 1
                active_owner_display.setdefault(owner_key, owner)
            if escalation_missing:
                counts["missing_escalation_active"] += 1
            else:
                any_active_escalation = True

            if _normalise(feedback_route) in EMPTY_ROUTES:
                counts["one_way_active"] += 1
                errors.append(
                    f"{label}: feedback_route '{feedback_route}' on an "
                    "Active row -- this communication is one-way; name "
                    "how the audience replies, asks, or pushes back")
            if audience_type in ("Sponsor", "Steering group") \
                    and escalation_missing:
                errors.append(
                    f"{label}: Active {audience_type} row with no "
                    "escalation_route -- where does bad news go before "
                    "it becomes a surprise?")
            if audience_type == "Regulator/external" and escalation_missing:
                warnings.append(
                    f"{label}: Active Regulator/external row with no "
                    "escalation_route -- name where a regulator concern "
                    "gets escalated, before one arrives")
            if frequency in RECURRING_FREQUENCIES and not raw_due:
                errors.append(
                    f"{label}: Active {frequency} communication with no "
                    "next_due -- a recurring update with no next date "
                    "quietly stops happening")
            if due is not None and due < today:
                counts["overdue"] += 1
                warnings.append(
                    f"{label}: next_due {raw_due} is overdue (today is "
                    f"{today.isoformat()}) and the row is still Active "
                    "-- send it, re-date it with a reason, or pause it")
                if frequency == "Once":
                    warnings.append(
                        f"{label}: Once communication with past next_due "
                        f"{raw_due} still Active -- it has happened or "
                        "it has not; retire it or re-date it")
            if due is not None and frequency in FAR_DUE_LIMITS:
                limit = FAR_DUE_LIMITS[frequency]
                if (due - today).days > limit:
                    warnings.append(
                        f"{label}: next_due {raw_due} is "
                        f"{(due - today).days} days away for a {frequency} "
                        f"communication (more than {limit} days) -- the "
                        "date or the frequency is probably wrong")

        if status in ("Paused", "Retired") and raw_due:
            warnings.append(
                f"{label}: status {status} but next_due {raw_due} is "
                "still set -- clear the date, or the plan promises a "
                "send that will not happen")

    counts["audience_types_covered"] = len(active_types)
    counts["distinct_owners_active"] = len(active_owners)

    if counts["active"] == 0:
        errors.append(
            "whole plan: no Active rows -- a plan with nothing active "
            "communicates nothing; mark the live communications Active")
    if counts["active_sponsor"] == 0:
        errors.append(
            "whole plan: no Active Sponsor row -- the sponsor is hearing "
            "about this project from someone else, or not at all")
    if counts["active_project_team"] == 0:
        errors.append(
            "whole plan: no Active Project team row -- the people doing "
            "the work have no regular update in this plan")
    if not any_active_escalation:
        errors.append(
            "whole plan: no Active row has an escalation_route -- there "
            "is no bad-news route, so problems travel by corridor "
            "instead of by plan")

    if "Business users" not in active_types:
        warnings.append(
            "whole plan: no Active Business users row -- the people who "
            "will live with the result hear about it last")
    if "Steering group" not in active_types:
        warnings.append(
            "whole plan: no Active Steering group row -- decisions will "
            "be chased ad hoc instead of made on a rhythm")
    if counts["active"] >= OWNER_CONCENTRATION_MIN_ACTIVE and active_owners:
        owner_key, owner_rows = max(active_owners.items(),
                                    key=lambda item: item[1])
        if owner_rows * 100 > OWNER_CONCENTRATION_PERCENT * counts["active"]:
            percent = round(owner_rows * 100 / counts["active"])
            warnings.append(
                f"whole plan: owner '{active_owner_display[owner_key]}' "
                f"owns {owner_rows} of {counts['active']} Active rows "
                f"({percent}%, more than "
                f"{OWNER_CONCENTRATION_PERCENT}%) -- one absence silences "
                "the whole plan; spread the sending")

    return errors, warnings, counts


def verdict(errors, warnings, strict=False):
    if errors or (strict and warnings):
        return "NOT READY"
    return "READY"


def summary_line(counts):
    return (
        f"{counts['total']} communication(s) -- {counts['active']} "
        f"active, {counts['audience_types_covered']} of "
        f"{counts['audience_types_total']} audience types covered "
        f"(Active), {counts['distinct_owners_active']} distinct "
        f"owner(s) (Active), {counts['overdue']} overdue, "
        f"{counts['missing_escalation_active']} Active row(s) missing "
        "an escalation route")


def render_text(errors, warnings, counts, strict=False):
    lines = [f"{verdict(errors, warnings, strict)}: {summary_line(counts)}"]
    for error in errors:
        lines.append(f"  ERROR: {error}")
    for warning in warnings:
        lines.append(f"  WARNING: {warning}")
    if not errors and not warnings:
        lines.append("  Sponsor and project team are covered, every "
                     "Active row can be answered, and the bad-news route "
                     "is named. Nobody has to chase.")
    elif not errors and not strict:
        lines.append("  No errors. Warnings above are worth a look before "
                     "you share it (use --strict to fail on warnings).")
    return "\n".join(lines)


def render_report(errors, warnings, counts, strict=False):
    lines = [
        "# Communication plan check",
        "",
        f"**Verdict: {verdict(errors, warnings, strict)}** -- "
        f"{summary_line(counts)}",
        "",
        f"- Total communications: {counts['total']}",
        f"- Active: {counts['active']}",
        f"- Audience types covered (Active, of "
        f"{counts['audience_types_total']}): "
        f"{counts['audience_types_covered']}",
        f"- Distinct owners (Active): {counts['distinct_owners_active']}",
        f"- Overdue (Active, next_due before today): {counts['overdue']}",
        f"- Active rows missing an escalation route: "
        f"{counts['missing_escalation_active']}",
        f"- One-way Active rows (feedback_route none/n/a/-): "
        f"{counts['one_way_active']}",
        f"- Active Sponsor rows: {counts['active_sponsor']}",
        f"- Active Project team rows: {counts['active_project_team']}",
        "",
        "## By audience type (all rows)",
        "",
    ]
    lines += [f"- {name}: {counts['by_audience_type'][name]}"
              for name in AUDIENCE_TYPES]
    lines += ["", "## By frequency (all rows)", ""]
    lines += [f"- {name}: {counts['by_frequency'][name]}"
              for name in FREQUENCIES]
    lines += ["", "## By status (all rows)", ""]
    lines += [f"- {name}: {counts['by_status'][name]}" for name in STATUSES]
    lines += ["", "## Errors", ""]
    lines += [f"- {error}" for error in errors] or ["- None."]
    lines += ["", "## Warnings", ""]
    lines += [f"- {warning}" for warning in warnings] or ["- None."]
    lines.append("")
    return "\n".join(lines)


def load_rows(path):
    """Return (rows, error_message). Exactly one of the two is not None.

    The file is read with a hard size cap and parsed with row, field,
    and header-width caps, so malformed or hostile input fails cleanly
    with exit code 2 instead of a traceback or unbounded memory use.
    A header-only (blank) file is an input error, not a plan verdict.
    """
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_FILE_BYTES + 1)
    except FileNotFoundError:
        return None, f"{path}: file not found"
    except IsADirectoryError:
        return None, f"{path}: is a directory, not a CSV file"
    except OSError as exc:
        return None, f"{path}: cannot read file ({exc.strerror or exc})"
    if len(raw) > MAX_FILE_BYTES:
        return None, (f"{path}: file is larger than {MAX_FILE_BYTES} bytes "
                      "-- a communication plan should not be; check the "
                      "export")
    if not raw.strip():
        return None, (f"{path}: file is empty -- expected a CSV with "
                      "header: " + ",".join(REQUIRED_COLUMNS))
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, f"{path}: not valid UTF-8 text -- save the CSV as UTF-8"
    if "\x00" in text:
        return None, (f"{path}: cannot parse CSV (contains a NUL byte -- "
                      "this looks like a binary file, not a CSV export)")

    csv.field_size_limit(MAX_FIELD_CHARS * 10)
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""))
        if reader.fieldnames is None:
            return None, (f"{path}: file is empty -- expected a CSV with "
                          "header: " + ",".join(REQUIRED_COLUMNS))
        header = [(name or "").strip() for name in reader.fieldnames]
        lowered = [name.casefold() for name in header]
        if len(header) > MAX_HEADER_COLUMNS:
            return None, (f"{path}: header has {len(header)} columns "
                          f"(more than {MAX_HEADER_COLUMNS}) -- expected "
                          f"the {len(REQUIRED_COLUMNS)} template columns")
        seen, duplicates = set(), set()
        for name in lowered:
            if name and name in seen:
                duplicates.add(name)
            seen.add(name)
        duplicates = sorted(duplicates)
        if duplicates:
            return None, (f"{path}: duplicate column(s) in header: "
                          f"{', '.join(duplicates)}")
        canonical = {name.casefold(): name for name in REQUIRED_COLUMNS}
        missing = [name for name in REQUIRED_COLUMNS
                   if name.casefold() not in lowered]
        if missing:
            return None, (f"{path}: missing column(s): {', '.join(missing)} "
                          f"(expected header: {','.join(REQUIRED_COLUMNS)})")
        rows = []
        for raw_row in reader:
            if None in raw_row:
                return None, (f"{path}: row {reader.line_num} has more "
                              "fields than the header -- check for an "
                              "unquoted comma")
            row = {}
            for key, value in raw_row.items():
                name = canonical.get((key or "").strip().casefold(),
                                     (key or "").strip())
                row[name] = value or ""
            for value in row.values():
                if len(value) > MAX_FIELD_CHARS:
                    return None, (f"{path}: row {reader.line_num} has a "
                                  f"field longer than {MAX_FIELD_CHARS} "
                                  "characters -- shorten it; a plan row "
                                  "is not a report")
            if any(value.strip() for value in row.values()):
                rows.append(row)
                if len(rows) > MAX_ROWS:
                    return None, (f"{path}: more than {MAX_ROWS} "
                                  "communications -- split the plan by "
                                  "programme or year")
        if not rows:
            return None, (f"{path}: header only -- no communication rows "
                          "yet; add at least one row (start with the "
                          "sponsor and the project team)")
        return rows, None
    except csv.Error as exc:
        return None, f"{path}: cannot parse CSV ({exc})"


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Validate a communication plan CSV so the sponsor, "
                    "the project team, and the bad-news route are never "
                    "missing. Exit codes: 0 READY, 1 NOT READY, "
                    "2 usage or input error.",
        epilog=RULES_TEXT)
    parser.add_argument("csv_file", help="communication plan CSV to check")
    parser.add_argument("--today", default=None,
                        help="treat this date as today, YYYY-MM-DD "
                             "(default: the real today; mainly for tests "
                             "and demos)")
    parser.add_argument("--strict", action="store_true",
                        help="warnings also make the verdict NOT READY")
    parser.add_argument("--json", action="store_true",
                        help="print machine-readable JSON instead of text")
    parser.add_argument("--report", default=None, metavar="PATH",
                        help="also write a Markdown check report to PATH "
                             "(the only mode that writes a file; it never "
                             "overwrites the input CSV)")
    args = parser.parse_args(argv)

    today = date.today()
    if args.today:
        today = parse_date(args.today)
        if today is None:
            parser.error(f"--today '{args.today}' is not a valid YYYY-MM-DD date")

    if args.report and (
            os.path.realpath(args.report) == os.path.realpath(args.csv_file)
            or (os.path.exists(args.report) and os.path.exists(args.csv_file)
                and os.path.samefile(args.report, args.csv_file))):
        parser.error("--report must not overwrite the input CSV")

    rows, load_error = load_rows(args.csv_file)
    if load_error:
        print(f"ERROR: {load_error}", file=sys.stderr)
        return 2

    errors, warnings, counts = check(rows, today)
    result = verdict(errors, warnings, args.strict)

    if args.report:
        try:
            with open(args.report, "w", encoding="utf-8") as handle:
                handle.write(render_report(errors, warnings, counts,
                                           args.strict))
        except OSError as exc:
            print(f"ERROR: cannot write report to {args.report} "
                  f"({exc.strerror or exc})", file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps({
            "verdict": result,
            "counts": counts,
            "errors": errors,
            "warnings": warnings,
        }, indent=2))
    else:
        print(render_text(errors, warnings, counts, args.strict))
    return 0 if result == "READY" else 1


if __name__ == "__main__":
    sys.exit(main())
