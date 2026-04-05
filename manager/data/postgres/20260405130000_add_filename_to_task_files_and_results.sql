-- migrate:up
ALTER TABLE task_files ADD COLUMN filename TEXT;
UPDATE task_files
SET filename = COALESCE(NULLIF(regexp_replace(path, '^.*/', ''), ''), id::text)
WHERE filename IS NULL;
ALTER TABLE task_files ALTER COLUMN filename SET NOT NULL;

ALTER TABLE task_results ADD COLUMN filename TEXT;
UPDATE task_results
SET filename = COALESCE(NULLIF(regexp_replace(path, '^.*/', ''), ''), id::text)
WHERE filename IS NULL;
ALTER TABLE task_results ALTER COLUMN filename SET NOT NULL;

-- migrate:down
ALTER TABLE task_results DROP COLUMN filename;
ALTER TABLE task_files DROP COLUMN filename;
