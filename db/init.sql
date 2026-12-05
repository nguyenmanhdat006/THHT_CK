CREATE DATABASE academic_db;
CREATE DATABASE finance_db;

\connect academic_db

CREATE TABLE tuition_requests (
    request_id    UUID PRIMARY KEY,
    mode          TEXT NOT NULL,           -- SYNC / ASYNC
    student_id    TEXT NOT NULL,
    semester      TEXT NOT NULL,
    amount        BIGINT NOT NULL,
    status        TEXT NOT NULL,
    http_status   INT,
    error         TEXT,
    sent_at       TIMESTAMPTZ NOT NULL,
    responded_at  TIMESTAMPTZ
);

\connect finance_db

CREATE TABLE tuition_fees (
    id            BIGSERIAL PRIMARY KEY,
    request_id    UUID NOT NULL UNIQUE,    -- chống xử lý lặp
    student_id    TEXT NOT NULL,
    semester      TEXT NOT NULL,
    amount        BIGINT NOT NULL CHECK (amount > 0),
    mode          TEXT NOT NULL,
    sent_at       TIMESTAMPTZ,
    received_at   TIMESTAMPTZ NOT NULL,
    processed_at  TIMESTAMPTZ NOT NULL
);

CREATE TABLE processing_log (
    id            BIGSERIAL PRIMARY KEY,
    request_id    UUID,
    mode          TEXT NOT NULL,
    event         TEXT NOT NULL,           -- PROCESSED / DUPLICATE / INVALID
    redelivered   BOOLEAN,
    at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    detail        TEXT
);
