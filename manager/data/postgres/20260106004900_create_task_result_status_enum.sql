-- migrate:up
CREATE TYPE task_result_status AS ENUM (
    'CREATED',
    'SENT'
);

-- migrate:down
DROP TYPE task_result_status;
