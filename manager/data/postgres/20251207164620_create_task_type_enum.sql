-- migrate:up
CREATE TYPE task_type AS ENUM ('CONVERTATION', 'COMPRESSION', 'SUBTITLING', 'VIDEO_JOINING', 'VIDEO_CUTTING');

-- migrate:down
DROP TYPE task_type;
