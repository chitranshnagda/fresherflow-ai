-- Fresh Supabase database only. Run as the database owner in SQL Editor.
-- Generated from Alembic revisions 0001 through 0006. Existing tables
-- abort the transaction. For an existing schema, run Alembic instead.
-- Application tables are private to the backend database connection.

BEGIN;

SET LOCAL search_path = public, extensions;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE jobs (
    id VARCHAR(64) NOT NULL, 
    title VARCHAR(240) NOT NULL, 
    company VARCHAR(160) NOT NULL, 
    location VARCHAR(200) NOT NULL, 
    mode VARCHAR(32) NOT NULL, 
    kind VARCHAR(32) NOT NULL, 
    source VARCHAR(100) NOT NULL, 
    url VARCHAR(2000) NOT NULL, 
    posted VARCHAR(40), 
    verified VARCHAR(40) NOT NULL, 
    description TEXT NOT NULL, 
    skills JSON NOT NULL, 
    salary INTEGER, 
    currency VARCHAR(8), 
    period VARCHAR(16), 
    eligibility VARCHAR(220) NOT NULL, 
    category VARCHAR(32) NOT NULL, 
    active BOOLEAN NOT NULL, 
    demo BOOLEAN NOT NULL, 
    embedding VECTOR(384), 
    PRIMARY KEY (id)
);

CREATE INDEX ix_jobs_kind ON jobs (kind);

CREATE TABLE workspaces (
    subject VARCHAR(100) NOT NULL, 
    data JSON NOT NULL, 
    revision INTEGER NOT NULL, 
    PRIMARY KEY (subject)
);

INSERT INTO alembic_version (version_num) VALUES ('0001') RETURNING alembic_version.version_num;

-- Running upgrade 0001 -> 0002

CREATE TABLE alert_preferences (
    subject VARCHAR(100) NOT NULL, 
    email VARCHAR(254) NOT NULL, 
    cadence VARCHAR(10) NOT NULL, 
    since VARCHAR(40) NOT NULL, 
    PRIMARY KEY (subject)
);

UPDATE alembic_version SET version_num='0002' WHERE alembic_version.version_num = '0001';

-- Running upgrade 0002 -> 0003

ALTER TABLE jobs ADD COLUMN first_seen VARCHAR(40);

UPDATE jobs SET first_seen = verified;

UPDATE alembic_version SET version_num='0003' WHERE alembic_version.version_num = '0002';

-- Running upgrade 0003 -> 0004

CREATE TABLE audit_events (
    id SERIAL NOT NULL, 
    subject VARCHAR(100), 
    action VARCHAR(40) NOT NULL, 
    occurred VARCHAR(40) NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX ix_audit_events_subject ON audit_events (subject);

UPDATE alembic_version SET version_num='0004' WHERE alembic_version.version_num = '0003';

-- Running upgrade 0004 -> 0005

ALTER TABLE jobs ADD COLUMN deadline VARCHAR(40);

CREATE INDEX ix_jobs_category ON jobs (category);

UPDATE alembic_version SET version_num='0005' WHERE alembic_version.version_num = '0004';

-- Running upgrade 0005 -> 0006

CREATE TABLE message_subscriptions (
    subject VARCHAR(100) NOT NULL, 
    channel VARCHAR(12) NOT NULL, 
    destination VARCHAR(40), 
    challenge VARCHAR(64), 
    expires VARCHAR(40), 
    since VARCHAR(40) NOT NULL, 
    PRIMARY KEY (subject, channel), 
    UNIQUE (channel, destination), 
    UNIQUE (channel, challenge)
);

UPDATE alembic_version SET version_num='0006' WHERE alembic_version.version_num = '0005';

ALTER TABLE public.alembic_version ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.alert_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.message_subscriptions ENABLE ROW LEVEL SECURITY;

COMMIT;
