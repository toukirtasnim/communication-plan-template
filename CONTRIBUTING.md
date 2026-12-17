# Contributing

Thanks for helping improve this communication plan template.

## Before you open an issue

- Run the demo: `sh examples/demo.sh` — the clean plan should say READY
  and the broken plan should say NOT READY.
- Run the tests: `python3 -m unittest discover -s tests -v`
- Search existing issues for the same problem.

## Pull requests

- Keep the validator Python standard library only — no new dependencies.
- Keep the rules identical everywhere they are stated: README, `--help`,
  the Excel Instructions sheet, and `docs/communication-plan-workshop.md`.
  A rule changed in one place and not the others will be sent back.
- Add or update a test for every rule change; all tests must pass.
- Use fictional example data only. No real project, company, or person
  names, and no secrets of any kind.
- Keep the Excel workbook and the CSV example in sync: the Communication
  Plan worked example must match `examples/clean-communication-plan.csv`
  row for row.

## What fits this repo

One job: a communication plan where every audience is covered, every
Active row can be answered, and the bad-news route is named. Sending
messages, scoring stakeholders, and sentiment analysis are out of
scope — see "What it does NOT do" in the README.
