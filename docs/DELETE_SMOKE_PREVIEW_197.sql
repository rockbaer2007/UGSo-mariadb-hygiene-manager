-- Prepared read-only inspection; NOT executed on .197.
-- No deletion statements, no persistent session settings, no credentials.
-- Confirm the actual Recorder server/database before using any result.
START TRANSACTION READ ONLY;

SET STATEMENT max_statement_time=5, innodb_lock_wait_timeout=2 FOR
SELECT DATABASE() AS recorder_database, @@server_id AS recorder_server_id,
       (SELECT MAX(schema_version) FROM schema_changes) AS recorder_schema;

SET STATEMENT max_statement_time=5, innodb_lock_wait_timeout=2 FOR
SELECT id, statistic_id
FROM statistics_meta
WHERE statistic_id = 'sensor.fake_wecker';

-- Counts all eligible old rows, not just the later one-row write limit.
SET STATEMENT max_statement_time=5, innodb_lock_wait_timeout=2 FOR
SELECT COUNT(*) AS eligible_short_term_rows
FROM statistics_short_term
WHERE metadata_id = (SELECT id FROM statistics_meta
                     WHERE statistic_id = 'sensor.fake_wecker')
  AND start_ts < 1795906800;

-- Record the first candidate and its successor before any later approval.
-- The deletion core orders candidates by primary key id, not by timestamp.
SET STATEMENT max_statement_time=5, innodb_lock_wait_timeout=2 FOR
SELECT id, metadata_id, start_ts, mean, min, max
FROM statistics_short_term
WHERE metadata_id = (SELECT id FROM statistics_meta
                     WHERE statistic_id = 'sensor.fake_wecker')
  AND start_ts < 1795906800
ORDER BY id LIMIT 2;

ROLLBACK;
