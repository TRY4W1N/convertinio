-- migrate:up
CREATE TABLE users_telegram (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL,
    telegram_user_id BIGINT NOT NULL,
    username TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_users_telegram_users FOREIGN KEY (user_id) REFERENCES users (id)
);

CREATE UNIQUE INDEX uniq_users_telegram_telegram_user_id
    ON users_telegram (telegram_user_id);

CREATE UNIQUE INDEX uniq_users_telegram_user_id
    ON users_telegram (user_id);

-- migrate:down
DROP TABLE users_telegram;
