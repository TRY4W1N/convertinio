-- migrate:up
CREATE TABLE task_files (
    id UUID PRIMARY KEY,
    task_id UUID NOT NULL,
    typeof file_type NOT NULL,
    path TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_task_files_tasks FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
);

-- migrate:down
DROP TABLE task_files;
