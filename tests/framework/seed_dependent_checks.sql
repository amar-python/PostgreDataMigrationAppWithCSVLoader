-- =============================================================================
-- tests/framework/seed_dependent_checks.sql
-- Assertions that need the seed data build/te_seed_data.sql loads. The seed flag is
-- per environment (env_*.example.sql: dev and test true, staging and prod false).
-- In an unseeded environment tf_record() records these as SKIP with NOT RUN, not PASS,
-- and keeps the actual value. Seeded environments run every check.
-- Generated from the STAGING and PROD failure lists on 30 Nov 2026 (46 checks).
-- =============================================================================
CREATE TABLE IF NOT EXISTS seed_dependent_checks (
   suite     VARCHAR(100) NOT NULL,
   test_name TEXT         NOT NULL,
   PRIMARY KEY (suite, test_name)
);

INSERT INTO seed_dependent_checks (suite, test_name) VALUES
   ('defect_reports', 'O01 — Row count = 3'),
   ('defect_reports', 'O02 — DR-CYB-0001 (Audit Log gap) exists'),
   ('defect_reports', 'O03 — DR-CYB-0002 (TLS 1.2 gap) exists'),
   ('defect_reports', 'O04 — DR-CYB-0003 (Session Timeout) exists'),
   ('defect_reports', 'O06 — 2 major-severity defects seeded'),
   ('organisations', 'A01 — Seeded organisations present (5)'),
   ('organisations', 'A02 — CASG record exists'),
   ('organisations', 'A07 — At least one test_unit organisation exists'),
   ('personnel', 'C01 — Row count = 6'),
   ('personnel', 'C03 — At least one NV2-cleared person exists'),
   ('programs', 'E01 — Row count = 2'),
   ('programs', 'E03 — LAND400-P3 program present'),
   ('programs', 'E04 — All programs have a director assigned'),
   ('programs', 'E10 — CYB9131 classification is PROTECTED'),
   ('requirements', 'I01 — Row count = 8'),
   ('requirements', 'I02 — CYB9131 has 6 requirements'),
   ('requirements', 'I03 — LAND400-P3 has 2 requirements'),
   ('requirements', 'I11 — SYS-SEC-001 (MFA Enforcement) requirement exists'),
   ('temp_documents', 'G01 — Row count = 3'),
   ('temp_documents', 'G02 — CYB9131 has an approved TEMP'),
   ('temp_documents', 'G06 — At least one TEMP in active draft/review state'),
   ('test_cases', 'L01 — Row count = 8'),
   ('test_cases', 'L02 — All 8 test cases belong to CYB9131 OT&E phase'),
   ('test_cases', 'L04 — TC-OTE-001 (MFA valid TOTP) exists'),
   ('test_events', 'M01 — Row count = 3'),
   ('test_events', 'M03 — CYB9131-OTE-EV01 status is completed'),
   ('test_events', 'M04 — CYB9131-OTE-EV02 status is in_progress'),
   ('test_events', 'M05 — CYB9131-OTE-EV03 status is planned'),
   ('test_phases', 'H01 — Row count = 3'),
   ('test_phases', 'H02 — CYB9131 has DT&E and OT&E phases'),
   ('test_results', 'N01 — Row count = 7'),
   ('test_results', 'N02 — EV01 has 6 test results'),
   ('test_results', 'N03 — EV02 has 1 test result so far'),
   ('test_results', 'N04 — EV01 has 4 pass verdicts'),
   ('test_results', 'N05 — EV01 has 2 fail verdicts'),
   ('test_results', 'N06 — EV02 result verdict is inconclusive'),
   ('vcrm', 'K01 — VCRM row count = 8'),
   ('vcrm', 'K03 — SYS-SEC-001 (MFA) mapped to exactly 2 test cases'),
   ('vcrm', 'K04 — SYS-PERF-001 (Availability) mapped to exactly 1 test case'),
   ('vcrm', 'K10 — CYB9131 VCRM coverage is 100%'),
   ('programs', 'E02 — CYB9131 program present'),
   ('programs', 'F01 — Inverted date range rejected by CHECK constraint'),
   ('programs', 'F02 — Invalid classification rejected by CHECK constraint'),
   ('programs', 'F03 — Duplicate program_code rejected by UNIQUE constraint'),
   ('requirements', 'J01 — Priority outside 1–3 rejected by CHECK constraint'),
   ('requirements', 'J02 — Invalid verification_method rejected by CHECK')
ON CONFLICT DO NOTHING;
