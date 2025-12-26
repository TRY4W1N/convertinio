-- migrate:up
CREATE TABLE users (
    id UUID PRIMARY KEY,
    provider user_identity_provider NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- migrate:down
DROP TABLE users;
