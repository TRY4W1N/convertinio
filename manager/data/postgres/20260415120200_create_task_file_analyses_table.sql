-- migrate:up
CREATE TABLE task_file_analyses (
    id UUID PRIMARY KEY,
    task_file_id UUID NOT NULL,
    analysis_type file_analysis_type NOT NULL,
    status file_analysis_status NOT NULL,
    payload JSONB,
    error TEXT,
    msg TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_task_file_analyses_task_files
        FOREIGN KEY (task_file_id) REFERENCES task_files (id) ON DELETE CASCADE,
    CONSTRAINT uq_task_file_analyses_task_file_id_analysis_type
        UNIQUE (task_file_id, analysis_type)
);

-- migrate:down
DROP TABLE IF EXISTS task_file_analyses;
