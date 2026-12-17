# Communication plan

The fictional worked example from `communication-plan.csv` (Riverside Clinic
appointment-system rollout), for teams that live in Markdown. Same columns,
same rules — see the README.

| id | audience | audience_type | purpose | message | channel | frequency | owner | format | feedback_route | escalation_route | next_due | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CP-01 | Project sponsor (clinic director) | Sponsor | Keep sponsor informed on rollout progress and decisions needed | Progress against go-live date, top risks, and decisions needed this month | Meeting | Monthly | Maya Chen | One-page brief plus 30-minute meeting | Decisions recorded in meeting notes | Phone call to sponsor same day for go-live risks | 2027-01-12 | Active |
| CP-02 | Steering group members | Steering group | Agree scope, budget and go-live readiness with clinic leads | Milestone status, budget variance, and readiness criteria for each clinic | Meeting | Every two weeks | Jonas Weber | Slide deck with decision log | Actions and decisions minuted in the meeting | Escalate to sponsor within one working day | 2026-12-29 | Active |
| CP-03 | Project delivery team | Project team | Keep delivery team aligned on priorities and blockers | This week priorities, blockers needing help, and who owns each fix | Chat | Weekly | Priya Shah | Team chat post with task board link | Reply in thread or raise in daily stand-up | Raise to project manager in same-day stand-up | 2026-12-19 | Active |
| CP-04 | Developers and testers | Project team | Surface blockers early so fixes are not left to go-live week | Yesterday progress, today plan, and blockers needing a decision | Dashboard/report | Daily | Tom Alvarez | Blocker board updated each morning | Comment on blocker card or message owner | Escalate blocked items to project manager by noon | 2026-12-16 | Active |
| CP-05 | Clinic reception staff | Business users | Prepare reception staff for new booking screens and scripts | What changes at the front desk, training dates, and where to get help | Workshop | Weekly | Sara Lindqvist | 45-minute hands-on training session | Questions in session and feedback form after | Escalate training gaps to clinic operations lead | 2026-12-22 | Active |
| CP-06 | Patients with upcoming appointments | Business users | Tell patients how booking and reminders will change | New appointment reminders, how to reschedule, and phone number for help | Email | Per milestone | David Kim | Plain-language email and waiting-room poster | Reply to patient helpline email or phone | Escalate patient complaints to clinic manager | 2027-01-20 | Active |
| CP-07 | Appointment software vendor | Vendor | Keep vendor fixes and releases aligned to the go-live plan | Defect priorities, release dates, and test evidence needed from vendor | Phone/video call | Weekly | Ana Costa | 30-minute call with shared defect list | Vendor replies on defect list within one day | Escalate missed fixes to vendor account manager | 2026-12-18 | Active |
| CP-08 | IT support and help desk | Support/operations | Prepare support team for go-live questions and incidents | Known issues, workaround scripts, and escalation contacts for go-live | Dashboard/report | Every two weeks | Peter Novak | Support readiness dashboard and runbook | Log gaps in support readiness tracker | Escalate readiness gaps to IT service manager | 2026-12-30 | Active |
| CP-09 | Health data regulator contact | Regulator/external | Show patient data handling meets regulatory requirements | Data protection checks completed and audit evidence available on request | Email | Monthly | Maya Chen | Formal letter with evidence pack link | Regulator replies to named compliance mailbox | Escalate regulator concerns to sponsor same day | 2027-01-09 | Active |
| CP-10 | All clinic staff | Other | Alert all staff when go-live or a major incident happens | Go-live timing, what to do differently, and where updates will appear | Intranet | On trigger | Jonas Weber | Intranet news post pinned on homepage | Staff comments on intranet post or to manager | Escalate urgent issues to on-call project lead |  | Active |

One primary channel per row — add a row for a second channel. An Active row
with `feedback_route` of none, n/a, or - is one-way and fails the check.
Active Sponsor and Steering group rows need an `escalation_route`: the
bad-news route is part of the plan, not an afterthought.
