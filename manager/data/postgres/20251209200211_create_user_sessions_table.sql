-- migrate:up
CREATE TABLE user_sessions (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL,
    token_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT fk_user_sessions_users FOREIGN KEY (user_id) REFERENCES users (id)
);

CREATE UNIQUE INDEX uniq_user_sessions_token_hash
    ON user_sessions (token_hash);

CREATE INDEX idx_user_sessions_user_id
    ON user_sessions (user_id);

-- migrate:down
DROP TABLE user_sessions;
