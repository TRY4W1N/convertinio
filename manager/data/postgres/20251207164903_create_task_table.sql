-- migrate:up
CREATE TABLE tasks (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL,
    type task_type NOT NULL,
    params JSONB NOT NULL,
    status task_status NOT NULL,
    error TEXT,
    msg TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_tasks_users FOREIGN KEY (user_id) REFERENCES users (id)
);

-- migrate:down
DROP TABLE tasks;
