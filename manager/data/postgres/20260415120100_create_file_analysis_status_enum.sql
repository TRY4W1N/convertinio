-- migrate:up
CREATE TYPE file_analysis_status AS ENUM (
    'READY_TO_QUEUE',
    'IN_QUEUE',
    'PROCESSING',
    'SUCCESS',
    'ERROR'
);

-- migrate:down
DROP TYPE IF EXISTS file_analysis_status;
