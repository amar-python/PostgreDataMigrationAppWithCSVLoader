# Prompt 03: system tests remove the organisations they upload (root cause of the leftovers)
Status: NOT EXECUTED. Needs Amar's approval (test code change).

Leak: tests/system/test_loader_responses_golden.py (Alpha/Beta/Eta {t}), test_api_coverage.py (coverage_<pid>_...),
test_require_type_confirmation.py (REQ_...), test_import_counts.py (CNT_...). Each uploads organisations and never deletes them.

Prompt to run once approved:
> In each file above, delete the organisations the test created in tearDown (match by the test's tag), and confirm
> te_dev.organisations returns to tests/data/baseline/organisations.csv after the system tests run.
