-- migrate:up
CREATE TYPE file_analysis_type AS ENUM ('MEDIA_INFO');

-- migrate:down
DROP TYPE IF EXISTS file_analysis_type;
