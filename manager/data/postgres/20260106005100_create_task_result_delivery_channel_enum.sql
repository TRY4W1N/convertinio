-- migrate:up
CREATE TYPE task_result_delivery_channel AS ENUM (
    'TELEGRAM'
);

-- migrate:down
DROP TYPE task_result_delivery_channel;
