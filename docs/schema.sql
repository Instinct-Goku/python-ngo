-- NGO Donation & Event Management System
-- Phase 2 — canonical DDL (three business tables only)
-- PostgreSQL 16+ recommended. Timestamps are TIMESTAMPTZ (UTC).

CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ---------------------------------------------------------------------------
-- users
-- ---------------------------------------------------------------------------
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name       VARCHAR(150) NOT NULL,
    email           VARCHAR(255) NOT NULL,
    phone           VARCHAR(20) NOT NULL,
    password_hash   TEXT NOT NULL,
    role            VARCHAR(20) NOT NULL,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT users_email_unique UNIQUE (email),
    CONSTRAINT users_role_check CHECK (role IN ('ADMIN', 'CLIENT')),
    CONSTRAINT users_full_name_not_blank CHECK (btrim(full_name) <> ''),
    CONSTRAINT users_email_not_blank CHECK (btrim(email) <> ''),
    CONSTRAINT users_phone_not_blank CHECK (btrim(phone) <> '')
);

CREATE INDEX idx_users_role ON users (role);
CREATE INDEX idx_users_is_active ON users (is_active);
CREATE INDEX idx_users_created_at ON users (created_at);

-- ---------------------------------------------------------------------------
-- payments  (donation declarations; no status / approval columns)
-- ---------------------------------------------------------------------------
CREATE TABLE payments (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    receipt_number          VARCHAR(50) NOT NULL,
    user_id                 UUID NOT NULL,
    amount                  NUMERIC(12, 2) NOT NULL,
    donation_type           VARCHAR(50) NOT NULL,
    payment_method          VARCHAR(30) NOT NULL,
    transaction_reference   VARCHAR(150) NULL,
    remarks                 TEXT NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT payments_receipt_number_unique UNIQUE (receipt_number),
    CONSTRAINT payments_user_fk
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    CONSTRAINT payments_amount_positive CHECK (amount > 0),
    CONSTRAINT payments_donation_type_check CHECK (
        donation_type IN (
            'General Donation',
            'Food Distribution',
            'Education Support',
            'Medical Support',
            'Festival Donation',
            'Other'
        )
    ),
    CONSTRAINT payments_payment_method_check CHECK (
        payment_method IN (
            'Cash',
            'UPI',
            'Bank Transfer',
            'Cheque',
            'Other'
        )
    )
);

CREATE INDEX idx_payments_user_id ON payments (user_id);
CREATE INDEX idx_payments_created_at ON payments (created_at);
CREATE INDEX idx_payments_donation_type ON payments (donation_type);
CREATE INDEX idx_payments_user_created ON payments (user_id, created_at DESC);

-- ---------------------------------------------------------------------------
-- events
-- ---------------------------------------------------------------------------
CREATE TABLE events (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title           VARCHAR(200) NOT NULL,
    description     TEXT NOT NULL,
    event_type      VARCHAR(50) NOT NULL,
    location        VARCHAR(255) NOT NULL,
    start_date      TIMESTAMPTZ NOT NULL,
    end_date        TIMESTAMPTZ NOT NULL,
    status          VARCHAR(20) NOT NULL,
    created_by      UUID NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT events_created_by_fk
        FOREIGN KEY (created_by) REFERENCES users (id) ON DELETE RESTRICT,
    CONSTRAINT events_date_range_check CHECK (end_date >= start_date),
    CONSTRAINT events_title_not_blank CHECK (btrim(title) <> ''),
    CONSTRAINT events_status_check CHECK (
        status IN ('DRAFT', 'PUBLISHED', 'CANCELLED', 'COMPLETED')
    ),
    CONSTRAINT events_event_type_check CHECK (
        event_type IN (
            'Community Program',
            'Fundraiser',
            'Volunteer Drive',
            'Awareness Campaign',
            'Festival',
            'Other'
        )
    )
);

CREATE INDEX idx_events_status ON events (status);
CREATE INDEX idx_events_start_date ON events (start_date);
CREATE INDEX idx_events_created_by ON events (created_by);
CREATE INDEX idx_events_status_start ON events (status, start_date);

-- ---------------------------------------------------------------------------
-- updated_at maintenance (functions/triggers are not business tables)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_users_set_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_events_set_updated_at
    BEFORE UPDATE ON events
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();
