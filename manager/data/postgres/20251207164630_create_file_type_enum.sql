-- migrate:up
CREATE TYPE file_type AS ENUM ('VIDEO', 'SUBTITLE');

-- migrate:down
DROP TYPE file_type;
