-- migrate:up
CREATE TABLE task_results (
    id UUID NOT NULL,
    task_id UUID NOT NULL,
    path TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT pk_task_results PRIMARY KEY (id),
    CONSTRAINT uq_task_results_task_id_path UNIQUE (task_id, path),
    CONSTRAINT fk_task_results_tasks FOREIGN KEY (task_id) REFERENCES tasks (id) ON DELETE CASCADE
);

CREATE INDEX idx_task_results_task_id ON task_results (task_id);

-- migrate:down
DROP TABLE task_results;
