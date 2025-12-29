-- migrate:up
CREATE TABLE users_web (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL,
    email TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_users_web_users FOREIGN KEY (user_id) REFERENCES users (id)
);

CREATE UNIQUE INDEX uniq_users_web_email
    ON users_web (email);

CREATE UNIQUE INDEX uniq_users_web_user_id
    ON users_web (user_id);

-- migrate:down
DROP TABLE users_web;
