-- FraudShield Memory — system of record schema (PostgreSQL / YSQL compatible, PG15+).
-- All statements are valid in both PostgreSQL and YugabyteDB (YSQL).
-- No PostgreSQL-only features are used except BIGSERIAL/JSONB, both of which YSQL supports.

CREATE TABLE IF NOT EXISTS customers (
    customer_id     TEXT PRIMARY KEY,
    full_name       TEXT NOT NULL,
    segment         TEXT NOT NULL,               -- e.g. salaried, self_employed, senior, student
    home_city       TEXT NOT NULL,
    home_country    TEXT NOT NULL DEFAULT 'IN',
    risk_tier       TEXT NOT NULL DEFAULT 'standard',
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS accounts (
    account_id      TEXT PRIMARY KEY,
    customer_id     TEXT NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    account_type    TEXT NOT NULL DEFAULT 'savings',
    balance_inr     NUMERIC(14,2) NOT NULL DEFAULT 0,
    opened_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS devices (
    device_id           TEXT PRIMARY KEY,
    customer_id         TEXT NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    device_fingerprint  TEXT NOT NULL,
    device_label        TEXT NOT NULL,          -- e.g. 'Pixel 8 (Android 15)'
    first_seen          TIMESTAMPTZ NOT NULL,
    last_seen           TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS beneficiaries (
    beneficiary_id  TEXT PRIMARY KEY,
    customer_id     TEXT NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    account_id      TEXT NOT NULL REFERENCES accounts(account_id),
    name            TEXT NOT NULL,
    bank            TEXT NOT NULL,
    account_last4   TEXT NOT NULL,
    added_at        TIMESTAMPTZ NOT NULL
);

-- One row per synthetic investigation scenario (attack or control).
CREATE TABLE IF NOT EXISTS cases (
    case_id             TEXT PRIMARY KEY,
    customer_id         TEXT NOT NULL REFERENCES customers(customer_id),
    scenario            TEXT NOT NULL,          -- 'ato_kill_chain' | 'benign_new_device' | ...
    is_attack           BOOLEAN NOT NULL,
    ground_truth        TEXT NOT NULL,          -- 'ATO' | 'BENIGN' | 'OTHER_FRAUD'
    notes               TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS events (
    event_id        TEXT PRIMARY KEY,
    case_id         TEXT REFERENCES cases(case_id) ON DELETE SET NULL,
    customer_id     TEXT NOT NULL REFERENCES customers(customer_id),
    account_id      TEXT REFERENCES accounts(account_id),
    event_type      TEXT NOT NULL,
        -- login | new_device_login | device_change | recovery_email_change | recovery_phone_change
        -- beneficiary_added | transfer_attempt | beneficiary_transfer | password_reset
        -- card_not_present | logout | support_contact
    ts              TIMESTAMPTZ NOT NULL,
    channel         TEXT NOT NULL,              -- web | mobile | branch | atm | upi
    device_id       TEXT REFERENCES devices(device_id),
    ip_prefix       TEXT NOT NULL,              -- pseudonymous: first 3 octets /24
    amount_inr      NUMERIC(14,2),              -- NULL unless monetary
    metadata        JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS idx_events_customer_ts ON events(customer_id, ts);
CREATE INDEX IF NOT EXISTS idx_events_case ON events(case_id);
CREATE INDEX IF NOT EXISTS idx_events_type ON events(event_type);

CREATE TABLE IF NOT EXISTS fraud_patterns (
    pattern_code    TEXT PRIMARY KEY,           -- e.g. ATO-017
    title           TEXT NOT NULL,
    required_signals TEXT[] NOT NULL,
    optional_signals TEXT[] NOT NULL DEFAULT '{}',
    sequence        JSONB NOT NULL,             -- ordered list of event_types
    risk_weight     NUMERIC(4,2) NOT NULL,
    action          TEXT NOT NULL,              -- step_up | hold | block
    status          TEXT NOT NULL DEFAULT 'confirmed',  -- confirmed | disputed | expired
    provenance      JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS graph_edges (
    edge_id     BIGSERIAL PRIMARY KEY,
    case_id     TEXT REFERENCES cases(case_id) ON DELETE CASCADE,
    src_type    TEXT NOT NULL,
    src_id      TEXT NOT NULL,
    dst_type    TEXT NOT NULL,
    dst_id      TEXT NOT NULL,
    rel         TEXT NOT NULL,                  -- device_of | ip_of | beneficiary_of | account_of | shares_device
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_graph_edges_case ON graph_edges(case_id);

CREATE TABLE IF NOT EXISTS decisions (
    decision_id         BIGSERIAL PRIMARY KEY,
    case_id             TEXT NOT NULL UNIQUE REFERENCES cases(case_id),
    risk_score          NUMERIC(5,4) NOT NULL,
    risk_level          TEXT NOT NULL,          -- low | elevated | high | critical
    recommended_action  TEXT NOT NULL,          -- allow | step_up | hold | block
    rule_ids            TEXT[] NOT NULL,
    evidence_event_ids  TEXT[] NOT NULL,
    retrieved_memory_ids TEXT[] NOT NULL DEFAULT '{}',
    explanation         TEXT NOT NULL,
    engine_version      TEXT NOT NULL DEFAULT 'weighted-rules-1.0',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS evidence_refs (
    ref_id      BIGSERIAL PRIMARY KEY,
    decision_id BIGINT NOT NULL REFERENCES decisions(decision_id) ON DELETE CASCADE,
    kind        TEXT NOT NULL,                  -- event | memory | rule | pattern
    ref         TEXT NOT NULL,
    note        TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_evidence_refs_decision ON evidence_refs(decision_id);

CREATE TABLE IF NOT EXISTS analyst_reviews (
    review_id           BIGSERIAL PRIMARY KEY,
    case_id             TEXT NOT NULL REFERENCES cases(case_id),
    analyst             TEXT NOT NULL,
    verdict             TEXT NOT NULL,          -- approve_step_up | approve_hold | clear | dispute
    notes               TEXT NOT NULL DEFAULT '',
    promoted_memory_ids TEXT[] NOT NULL DEFAULT '{}',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS memory_ingestion_log (
    log_id      BIGSERIAL PRIMARY KEY,
    case_id     TEXT NOT NULL,
    claim_hash  TEXT NOT NULL,
    meko_memory_id TEXT,
    datapack    TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (case_id, claim_hash, datapack)
);

CREATE TABLE IF NOT EXISTS audit_log (
    log_id      BIGSERIAL PRIMARY KEY,
    ts          TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor       TEXT NOT NULL,
    action      TEXT NOT NULL,
    detail      JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS benchmark_results (
    result_id   BIGSERIAL PRIMARY KEY,
    run_id      TEXT NOT NULL,
    mode        TEXT NOT NULL,                  -- memory_on | memory_off
    metric      TEXT NOT NULL,
    value       NUMERIC(18,6) NOT NULL,
    detail      JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_benchmark_run ON benchmark_results(run_id, mode);
