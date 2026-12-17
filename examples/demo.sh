#!/bin/sh
# One-command demo: a plan that covers everyone passes, a plan with no
# sponsor, no project team, and no bad-news route fails.
set -u
cd "$(dirname "$0")/.." || exit 2
echo "== Clean communication plan (expect READY, exit 0) =="
python3 communication_plan_check.py examples/clean-communication-plan.csv --today 2026-12-15 || exit 1
echo
echo "== Broken communication plan (expect NOT READY, exit 1) =="
python3 communication_plan_check.py examples/broken-communication-plan.csv --today 2026-12-15
code=$?
echo "exit=$code (1 means problems found, as expected)"
[ "$code" -eq 1 ]
