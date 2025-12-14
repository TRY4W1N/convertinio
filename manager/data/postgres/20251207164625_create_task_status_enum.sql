-- migrate:up
CREATE TYPE task_status AS ENUM (
    'CREATED',
    'REJECT',
    'READY_TO_QUEUE',
    'IN_QUEUE',
    'PROCESSING',
    'SUCCESS',
    'ERROR'
);
-- migrate:down
DROP TYPE task_status;
