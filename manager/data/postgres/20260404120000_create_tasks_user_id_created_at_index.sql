-- migrate:up
CREATE INDEX idx_tasks_user_id_created_at_desc
    ON tasks (user_id, created_at DESC);

-- migrate:down
DROP INDEX idx_tasks_user_id_created_at_desc;
