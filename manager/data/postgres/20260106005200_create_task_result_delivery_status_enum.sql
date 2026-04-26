-- migrate:up
CREATE TYPE task_result_delivery_status AS ENUM (
    'PENDING',
    'SENT',
    'FAILED'
);

-- migrate:down
DROP TYPE task_result_delivery_status;
