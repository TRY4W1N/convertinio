-- migrate:up
CREATE TYPE user_identity_provider AS ENUM (
    'TELEGRAM',
    'WEB'
);

-- migrate:down
DROP TYPE user_identity_provider;
