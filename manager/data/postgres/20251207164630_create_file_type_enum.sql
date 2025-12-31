-- migrate:up
CREATE TYPE file_type AS ENUM ('VIDEO', 'SUBTITLE', 'RESULT');

-- migrate:down
DROP TYPE file_type;
