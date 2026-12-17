# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-15

### Added

- Automated Excel workbook (`communication-plan-template.xlsx`):
  Dashboard with manual as-of date, live KPI tiles, needs-attention
  table and charts by audience type and frequency; Communication Plan
  sheet with dropdowns, date validation, conditional formatting and a
  formula Flag column; Instructions sheet. Worked fictional example
  filled in.
- CSV and Markdown versions of the same communication plan.
- `communication_plan_check.py` validator (Python standard library
  only): sponsor/project-team coverage, one-way feedback, bad-news
  (escalation) route, owner and next_due rules, `--today`, `--strict`,
  `--json`, `--report`, exit codes 0/1/2.
- Clean, broken (no sponsor, no team, no bad-news route), and blank
  examples, one-command demo, 40-minute workshop guide, and a 94-test
  suite.
