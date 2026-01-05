-- migrate:up
CREATE TABLE task_results (
    task_id UUID NOT NULL,
    path TEXT NOT NULL,
    status task_result_status NOT NULL DEFAULT 'CREATED',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT pk_task_results PRIMARY KEY (task_id, path),
    CONSTRAINT fk_task_results_tasks FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
);

CREATE INDEX idx_task_results_status_task_id ON task_results (status, task_id);

-- migrate:down
DROP TABLE task_results;
