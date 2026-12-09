-- =============================================================================
-- Removes rows the test process wrote (origin = 'test') from the mutable T&E tables.
-- Run by tests/run_tests.sh before the suites, for seeded environments only.
--
-- Usage (the runner passes the schema):
--   psql ... -v schema=te_dev -v ON_ERROR_STOP=1 -f tests/cleanup/clear_test_rows.sql
--
-- Safety:
--   1. Refuses (and deletes nothing) if any app-tagged row references a test-tagged row.
--      ON DELETE CASCADE would otherwise remove that app row silently.
--   2. Children are deleted before parents, so no foreign key is broken.
--   3. Append-only tables (uploads, audit_log, ...) are not touched, by design.
-- =============================================================================
\set ON_ERROR_STOP on
SELECT set_config('te.clear_schema', :'schema', false);

BEGIN;

DO $$
DECLARE
   mutable text[] := ARRAY['organisations','personnel','test_programs','temp_documents','test_phases',
                           'requirements','test_cases','vcrm_entries','test_events','test_results',
                           'defect_reports','evidence_artifacts'];
   r        record;
   n        bigint;
   problems text := '';
BEGIN
   FOR r IN
      SELECT cl.relname AS child, pl.relname AS parent,
             (SELECT string_agg(format('c.%I = p.%I', a1.attname, a2.attname), ' AND ')
                FROM unnest(con.conkey, con.confkey) AS k(ck, pk)
                JOIN pg_attribute a1 ON a1.attrelid = con.conrelid  AND a1.attnum = k.ck
                JOIN pg_attribute a2 ON a2.attrelid = con.confrelid AND a2.attnum = k.pk) AS cond
        FROM pg_constraint con
        JOIN pg_class cl ON cl.oid = con.conrelid
        JOIN pg_class pl ON pl.oid = con.confrelid
        JOIN pg_namespace ns ON ns.oid = cl.relnamespace
       WHERE con.contype = 'f'
         AND ns.nspname = current_setting('te.clear_schema')
         AND cl.relname = ANY (mutable) AND pl.relname = ANY (mutable)
   LOOP
      EXECUTE format(
         'SELECT count(*) FROM %I.%I c JOIN %I.%I p ON %s WHERE c.origin = ''app'' AND p.origin = ''test''',
         current_setting('te.clear_schema'), r.child, current_setting('te.clear_schema'), r.parent, r.cond)
         INTO n;
      IF n > 0 THEN
         problems := problems || format(E'\n   %s rows: %s.origin=app reference %s.origin=test (%s)',
                                        n, r.child, r.parent, r.cond);
      END IF;
   END LOOP;
   IF problems <> '' THEN
      RAISE EXCEPTION 'Test cleanup refused: app rows depend on test rows. Nothing was deleted.%', problems;
   END IF;
END
$$;

DELETE FROM :"schema".defect_reports     WHERE origin = 'test';
DELETE FROM :"schema".evidence_artifacts WHERE origin = 'test';
DELETE FROM :"schema".vcrm_entries       WHERE origin = 'test';
DELETE FROM :"schema".test_results       WHERE origin = 'test';
DELETE FROM :"schema".test_events        WHERE origin = 'test';
DELETE FROM :"schema".test_cases         WHERE origin = 'test';
DELETE FROM :"schema".requirements       WHERE origin = 'test';
DELETE FROM :"schema".test_phases        WHERE origin = 'test';
DELETE FROM :"schema".temp_documents     WHERE origin = 'test';
DELETE FROM :"schema".test_programs      WHERE origin = 'test';
DELETE FROM :"schema".personnel          WHERE origin = 'test';
DELETE FROM :"schema".organisations      WHERE origin = 'test';

COMMIT;
