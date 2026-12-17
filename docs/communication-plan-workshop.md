# Communication plan workshop — 40 minutes from chasing to covered

A facilitation script for building a communication plan with this
template. You need the Excel workbook on a shared screen, the
stakeholder list (or a blank wall and sticky notes), and the people who
will actually send the updates. The goal is not a list of audiences; it
is a plan where every audience knows who gets what, when, and from
whom — and where bad news goes.

## Before the session (10 minutes, facilitator only)

- Open `communication-plan-template.xlsx` and read the Instructions
  sheet.
- Run `sh examples/demo.sh` once so you have seen a plan with no
  sponsor, no project team, and no bad-news route fail: 17 errors and
  14 warnings, each one named.
- Bring the stakeholder register if you have one. Audiences hide in it:
  anyone who can stop the project, fund it, use its result, or support
  it afterwards belongs in the plan.
- Set the ground rule in the invite: every row leaves the room with one
  named owner and a feedback route, or it does not leave as Active.

## Minute 0–5 — Agree what counts as a communication

A row is not "keep stakeholders informed". A communication in this
template answers: which audience, why they need to hear from the
project (purpose, 20+ characters), the key message (20+ characters),
one primary channel, how often, one named owner, the format they
receive, how they reply, where bad news escalates, and the next due
date.

The rules below are identical in the README, the validator (`--help`),
and the Excel Instructions sheet:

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

## Minute 5–15 — Cover the audiences that fail the plan

Start with the rows the checker refuses to pass without, in this order:

1. **Sponsor** — the rhythm they actually want, not the one that looks
   good. Monthly one-page brief plus a meeting beats weekly noise.
2. **Project team** — how the people doing the work hear priorities and
   raise blockers.
3. **Steering group** and **Business users** — warnings when missing,
   because decisions get chased ad hoc and users hear about the change
   last.
4. Then vendor, support/operations, and regulator/external rows for
   every such audience that exists. Watch the Dashboard audience-types
   tile climb toward 8 — but only add types that are real.

One primary channel per row. If the sponsor needs a brief *and* a call,
that is two rows, each with its own owner and date.

## Minute 15–25 — Feedback routes and the bad-news route

This is the part most plans skip, so do it while the room is fresh.

- For every Active row, name the feedback route out loud: reply thread,
  questions in the session, a named mailbox, a ticket queue. If the
  honest answer is "none", the row is a broadcast — either give it a
  route or accept that the checker will call it one-way.
- Then the bad-news route: for the sponsor and steering group rows,
  agree where bad news goes, how fast, and through whom, *before* the
  problem exists. "Phone call to sponsor same day for go-live risks"
  is a route. "Escalate as needed" is a hope.
- Regulator/external rows get an escalation route too — the checker
  warns when one is missing, because a regulator concern is exactly
  the message that must not travel by corridor.

## Minute 25–33 — Owners, frequencies, and honest dates

- One named owner per row. `team`, `everyone`, `pmo`, and `tbd` are
  flagged as vague because they mean nobody sends it. If one person
  owns more than 70% of Active rows, spread the sending — one absence
  should not silence the plan.
- Sanity-check frequency against next_due: a Daily row due in three
  weeks, or a Monthly row due next quarter, means one of the two is
  wrong. The checker warns on both.
- Mark rows honestly: Planned for what has not started (it does not
  count toward coverage), Paused or Retired for what has stopped — and
  clear `next_due` when you pause or retire, so the plan does not
  promise a send that will not happen. A Once row still Active after
  its date has either happened or it has not; retire it or re-date it.

## Minute 33–40 — Run the checker and agree the review rhythm

Export the plan (click the **Communication Plan** sheet first, then
Save As CSV) and run:

```sh
python3 communication_plan_check.py your-plan.csv --strict
```

Fix every ERROR in the room. Read every WARNING out loud — a missing
business-users row, an overdue next_due, a vague owner, a duplicate
audience + message + frequency — and decide whether each is acceptable.
Then agree the rhythm: review the plan at every phase gate and whenever
an audience changes, update the Dashboard as-of date (a manual cell),
and chase the needs-attention counts to zero.

## What this workshop does not fix

The checker verifies coverage and routes, not truth or readership. It
cannot tell whether a message is honest or whether anyone opens it. A
feedback route nobody monitors passes every rule — that judgement is
the team's, and it is why the routes are agreed out loud, in the room,
with the owners present.
