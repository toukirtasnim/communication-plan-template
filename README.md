# Communication Plan Template

![Communication plan template: sponsor, steering group, project team and business users covered, every Active row with a feedback route, and a named bad-news escalation route](assets/communication-plan.svg)

A free communication plan template for project managers: an automated
Excel workbook with a live dashboard, plus CSV + Markdown and a
validator that catches the silent failures — no sponsor row, no
project-team row, one-way messages, and no bad-news route. No sign-up.

[![tests](https://github.com/toukirtasnim/communication-plan-template/actions/workflows/test.yml/badge.svg)](https://github.com/toukirtasnim/communication-plan-template/actions/workflows/test.yml)

**Before:** stakeholders chase the project for updates, the sponsor
hears bad news last, and every message is a broadcast nobody can reply
to.
**After:** one row per communication answering who gets what, when, and
from whom — with a feedback route on every Active row and a named
escalation route for bad news, checked before you share the plan.

## Excel workbook — start here

Open `communication-plan-template.xlsx`. It has three sheets:

| Sheet | What it does |
|---|---|
| **Dashboard** | Manual as-of date, live KPI tiles (total, active, audience types covered of 8, distinct owners, overdue, missing escalation, one-way, bad-news routes), needs-attention table, and charts by audience type and frequency — all formula-driven from the Communication Plan sheet |
| **Communication Plan** | The plan itself, pre-filled with the fictional worked example and formatted for 100 rows. Audience type, channel, frequency, and status are dropdowns; dates are validated; the Flag column calculates itself |
| **Instructions** | Two-minute guide: what to type, what never to type over, the rules, and how to export for the checker |

Colour does the chasing: an overdue Active row turns red, retired rows
go grey italic, a one-way feedback route and a missing sponsor/steering
escalation route flag red, a vague owner flags amber, and the Dashboard
Overdue, Missing escalation, and One-way tiles and needs-attention
counts turn red above zero. Filters are on, headers are frozen, and the
sheets print fit-to-width — print the Dashboard for the steering
meeting.

## Quickstart (one command)

```sh
sh examples/demo.sh
```

That runs the validator on a clean plan that covers every audience type
(READY) and a broken plan with no sponsor, no project team, and no
bad-news route (NOT READY, every problem named). To check your own plan:

```sh
cp communication-plan.csv my-plan.csv   # edit it, then:
python3 communication_plan_check.py my-plan.csv --today 2026-12-15
```

Python 3 standard library only. No install, nothing uploaded, read-only
unless you pass `--report`. No `chmod` step — everything runs through
`python3` or `sh`.

Clean example output (exact output, `--today 2026-12-15`):

```text
READY: 10 communication(s) -- 10 active, 8 of 8 audience types covered (Active), 8 distinct owner(s) (Active), 0 overdue, 0 Active row(s) missing an escalation route
  Sponsor and project team are covered, every Active row can be answered, and the bad-news route is named. Nobody has to chase.
```

Broken example output (first lines; the full run names 17 errors and
14 warnings):

```text
NOT READY: 6 communication(s) -- 5 active, 5 of 8 audience types covered (Active), 4 distinct owner(s) (Active), 2 overdue, 5 Active row(s) missing an escalation route
  ERROR: CP-01: missing audience -- who is this communication for?
  ERROR: CP-01: invalid channel 'Carrier pigeon' (use one of: Meeting, Email, Dashboard/report, Chat, Intranet, Workshop, Phone/video call, Other; one primary channel per row -- add a row for a second channel)
  ERROR: CP-01: missing format -- what does the audience actually receive, e.g. one-page brief, dashboard link, slide deck?
  ...
  ERROR: whole plan: no Active Sponsor row -- the sponsor is hearing about this project from someone else, or not at all
  ERROR: whole plan: no Active Project team row -- the people doing the work have no regular update in this plan
  ERROR: whole plan: no Active row has an escalation_route -- there is no bad-news route, so problems travel by corridor instead of by plan
```

## The rules

These rules are identical in the validator (`--help`), the Excel
Instructions sheet, and the
[workshop guide](docs/communication-plan-workshop.md):

- Every row needs a unique id; an audience, purpose, message, owner,
  format, and feedback_route; and valid audience_type (Sponsor,
  Steering group, Project team, Business users, Vendor,
  Support/operations, Regulator/external, Other), channel (Meeting,
  Email, Dashboard/report, Chat, Intranet, Workshop, Phone/video call,
  Other — one primary channel per row; add a row for a second channel),
  frequency (Daily, Weekly, Every two weeks, Monthly, Per milestone,
  On trigger, Once), and status (Active, Planned, Paused, Retired).
  Enum values are matched case-insensitively.
- A feedback_route of none, n/a, or - on an Active row is a one-way
  error. escalation_route is required on Active Sponsor and Steering
  group rows (blank, none, n/a, or - counts as missing).
- Whole-plan errors: no Active rows; no Active Sponsor row; no Active
  Project team row; no Active row with an escalation_route at all (no
  bad-news route).
- An Active row with a recurring frequency (Daily, Weekly, Every two
  weeks, Monthly) needs next_due; any next_due present must be a valid
  YYYY-MM-DD date.
- Warnings: no Active Business users row; no Active Steering group
  row; overdue next_due on an Active row; next_due implausibly far for
  its frequency (Daily more than 7 days, Weekly more than 14 days,
  Every two weeks more than 28 days, Monthly more than 62 days after
  today); Once with a past next_due still Active; a Paused or Retired
  row with next_due still set; a vague owner (tbd, team, everyone,
  pmo, n/a, or -); purpose or message under 20 characters; duplicate
  audience + message + frequency; one owner on more than 70% of Active
  rows (when there are at least 5 Active rows); escalation_route
  missing on an Active Regulator/external row.
- Summary definitions: audience types covered counts distinct
  audience_type values among Active rows (of 8); distinct owners counts
  distinct owners among Active rows; overdue counts Active rows with
  next_due before today; missing-escalation counts Active rows with no
  escalation_route; by audience_type, frequency, and status count all
  rows with a valid value.

## Make it yours

1. Open `communication-plan-template.xlsx` and replace the fictional
   example rows (or copy `communication-plan.csv` /
   `communication-plan.md` if your team lives in docs).
2. Keep one row per communication and one primary channel per row — add
   a row for a second channel. Do not delete finished rows — mark them
   Paused or Retired and clear `next_due`, so the history stays honest.
3. Review the plan at every phase gate and whenever an audience changes.
   Update the Dashboard as-of date (it is a manual cell) and chase the
   needs-attention counts to zero.
4. Run the validator before you share the plan, or in CI with
   `--strict`. From Excel: click the **Communication Plan** sheet
   first, then Save As CSV — Excel exports only the active sheet, and
   the checker needs the plan, not the Dashboard. The Flag column can
   stay; the checker ignores extra columns.

## Field guide

| Column | What to write | Watch out for |
|---|---|---|
| `id` | Short unique id, e.g. `CP-01` | Reused ids make communications unreferenceable |
| `audience` | The named group, e.g. clinic reception staff | "Stakeholders" is not an audience |
| `audience_type` | Sponsor, Steering group, Project team, Business users, Vendor, Support/operations, Regulator/external, or Other | Coverage is counted on Active rows — a Planned sponsor row covers nobody yet |
| `purpose` | Why this audience needs to hear from the project, 20+ characters | "Update" tells nobody why they are reading |
| `message` | The key message they receive, 20+ characters | If you cannot state it, the send will wander |
| `channel` | Meeting, Email, Dashboard/report, Chat, Intranet, Workshop, Phone/video call, or Other | One primary channel per row — add a row for a second channel |
| `frequency` | Daily, Weekly, Every two weeks, Monthly, Per milestone, On trigger, or Once | A Daily row due next month means the date or the frequency is wrong |
| `owner` | One named person who sends it | `team`, `everyone`, or `tbd` means nobody sends it |
| `format` | What they actually receive: one-page brief, dashboard link, slide deck | Channel is where; format is what lands |
| `feedback_route` | How the audience replies, asks, or pushes back | `none` on an Active row is a one-way error |
| `escalation_route` | Where bad news goes for this audience | Required on Active Sponsor and Steering group rows; blank/none/n/a/- counts as missing |
| `next_due` | `YYYY-MM-DD` of the next send | Required for Active recurring rows; clear it when Paused or Retired |
| `status` | Active, Planned, Paused, or Retired | Only Active rows count toward coverage — Planned is a promise, not coverage |

## Checker options

```text
python3 communication_plan_check.py PLAN.csv [options]

--today YYYY-MM-DD   treat this date as today (tests and demos)
--strict             warnings also make the verdict NOT READY
--json               machine-readable JSON instead of text
--report PATH        also write a Markdown check report to PATH
                     (never overwrites the input CSV)
```

| Exit code | Meaning |
|---|---|
| 0 | READY — no errors (and no warnings under `--strict`) |
| 1 | NOT READY — errors found, each one named |
| 2 | Usage or input error — missing/blank/header-only/malformed file, duplicate header, oversized field, bad `--today` |

## Files

| File | What it is |
|---|---|
| `communication-plan-template.xlsx` | Automated workbook: Dashboard, Communication Plan, Instructions |
| `communication-plan.csv` / `.md` | The same worked example for CSV/Markdown teams |
| `communication_plan_check.py` | The validator (Python standard library only) |
| `examples/clean-communication-plan.csv` | Every audience covered — READY |
| `examples/broken-communication-plan.csv` | No sponsor, no team, no bad-news route — NOT READY, 17 errors |
| `examples/blank-communication-plan.csv` | Header only — your starting point |
| `examples/demo.sh` | One-command demo of both examples |
| `docs/communication-plan-workshop.md` | 40-minute team workshop to build this |
| `tests/test_communication_plan_check.py` | 94 tests: `python3 -m unittest discover -s tests -v` |

## FAQ

### Is there a free communication plan template I can download?

Yes — this one. The Excel workbook, CSV, and Markdown versions are all
here under the MIT licence. No sign-up, no email gate, nothing uploaded.

### What should a project communication plan include?

For each audience: who they are, why they need to hear from the
project, the key message, one primary channel, how often, one named
owner who sends it, the format they receive, how they can reply, where
bad news escalates, and the next due date. If any of those is blank,
the communication depends on someone remembering — which is how
stakeholders end up chasing.

### Who should be in a communication plan?

At minimum the sponsor and the project team — the checker treats a
missing Active row for either as an error, not a style choice. Steering
group and business users are warnings when missing, because decisions
and the people who live with the result should not hear about the
project last. Vendor, support/operations, and regulator/external rows
belong in the plan whenever those audiences exist.

### What is an escalation route, and why does it matter?

It is the named path bad news travels — who gets told, how, and how
fast — agreed before the problem arrives. A plan where no Active row
has an escalation route has no bad-news route at all, so problems
travel by corridor and reach the sponsor as surprises. That is why the
validator fails it.

### How often should a communication plan be updated?

At every phase gate, whenever an audience, owner, or channel changes,
and whenever a `next_due` goes overdue. The Dashboard as-of date is a
manual cell: update it at each review, chase the needs-attention counts
to zero, and run the validator before sharing the plan.

### What is the difference between a stakeholder register and a communication plan?

A stakeholder register says who matters and what they need; a
communication plan says who gets what message, through which channel,
how often, from whom, and where bad news goes. This template is the
second — pair it with the
[stakeholder-register-template](https://github.com/toukirtasnim/stakeholder-register-template)
for the first.

### Can I use this in LibreOffice?

Yes. The workbook uses standard formulas, dropdowns, conditional formatting, and charts, and is set to recalculate on open. Its dashboard values were verified by recalculating the worked example in LibreOffice Calc before release. Google Sheets has not been verified.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `ERROR: ... file not found` (exit 2) | The CSV path is wrong. Run from the repo root, or pass the full path |
| `ERROR: ... missing column(s)` (exit 2) | The header row was edited. Restore it to the 13 columns in the field guide above |
| `ERROR: ... header only` (exit 2) | The CSV has a header but no rows. Add at least one communication — start with the sponsor and the project team |
| `ERROR: ... more fields than the header` (exit 2) | An unquoted comma in a text field. Quote fields containing commas, or export from Excel |
| Everything is suddenly overdue | The checker uses the real today. Pass `--today` for demos, or update the due dates — and check the Dashboard as-of date in Excel, which is a manual cell |
| Dashboard numbers look frozen | A formula cell was typed over. Re-download the workbook and paste your rows into the Communication Plan sheet only |
| READY but stakeholders still feel surprised | The checker verifies coverage and routes, not truth or readership. A message nobody opens passes every rule — check the feedback route is real, not just named |

## What it does NOT do

- It does not judge whether a message is true, well written, or
  actually read — only whether every audience is covered, every Active
  row has an owner and a feedback route, and the bad-news route is
  named.
- It does not send anything. No email, chat, or calendar integration —
  the plan says who sends what; the sending is still yours.
- No sentiment analysis of replies, and no stakeholder scoring — that
  belongs in a stakeholder register.
- One plan per project. There is no portfolio roll-up across
  programmes.

## More from this series

- [stakeholder-register-template](https://github.com/toukirtasnim/stakeholder-register-template) —
  who needs what from the project, and how often.
- [project-status-report-template](https://github.com/toukirtasnim/project-status-report-template) —
  the status report your sponsor and steering rows will send.
- [decision-log-template](https://github.com/toukirtasnim/decision-log-template) —
  every decision with an owner, a reason, and a review date.
- [raci-matrix-template](https://github.com/toukirtasnim/raci-matrix-template) —
  who is responsible, accountable, consulted, and informed.
- [lessons-learned-template](https://github.com/toukirtasnim/lessons-learned-template) —
  lessons that get applied, not filed and forgotten.

## Licence

MIT — see [LICENSE](LICENSE). The worked example (Riverside Clinic
appointment-system rollout, and its people) is fictional.
