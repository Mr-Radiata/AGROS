-- ============================================================================
-- AGROS Platform · PostgreSQL 16 + PostGIS + Indexed Schema (postgres.sql)
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;

-- 1. Organizations (Multi-tenant root)
CREATE TABLE IF NOT EXISTS organizations (
    id      SERIAL PRIMARY KEY,
    name    VARCHAR(120) NOT NULL,
    kind    VARCHAR(30),
    demo    BOOLEAN NOT NULL DEFAULT FALSE,
    plan    VARCHAR(30) NOT NULL DEFAULT 'Basic'
);
CREATE INDEX IF NOT EXISTS idx_organizations_demo ON organizations (demo) WHERE demo = TRUE;
CREATE INDEX IF NOT EXISTS idx_organizations_plan ON organizations (plan);

-- 2. Users
CREATE TABLE IF NOT EXISTS users (
    id       SERIAL PRIMARY KEY,
    org      INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email    VARCHAR(180) NOT NULL UNIQUE,
    password VARCHAR(255),
    role     VARCHAR(24) NOT NULL DEFAULT 'viewer'
);
CREATE INDEX IF NOT EXISTS idx_users_org_role ON users (org, role);
CREATE INDEX IF NOT EXISTS idx_users_email_lower ON users (LOWER(email));

-- 3. Unified JSONB Records (fields, satellite, device, reading, allocation, etc.)
CREATE TABLE IF NOT EXISTS records (
    id      SERIAL PRIMARY KEY,
    org     INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    kind    VARCHAR(24) NOT NULL,
    data    JSONB NOT NULL,
    created TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Core composite B-Tree index for fast workspace & tenant-scoped queries
CREATE INDEX IF NOT EXISTS idx_records_org_kind_id ON records (org, kind, id);
CREATE INDEX IF NOT EXISTS idx_records_org_kind_created ON records (org, kind, created DESC);

-- GIN index on JSONB payload for fast containment (@>) & key filtering
CREATE INDEX IF NOT EXISTS idx_records_data_gin ON records USING GIN (data jsonb_path_ops);

-- Partial expression indexes for high-frequency analytical queries
CREATE INDEX IF NOT EXISTS idx_records_reading_day_field
    ON records (org, (data->>'day'), ((data->>'field')::INTEGER))
    WHERE kind = 'reading';

CREATE INDEX IF NOT EXISTS idx_records_field_ec
    ON records (org, ((data->>'ec')::DOUBLE PRECISION))
    WHERE kind = 'field';

CREATE INDEX IF NOT EXISTS idx_records_satellite_field_day
    ON records (org, ((data->>'field')::INTEGER), (data->>'day'))
    WHERE kind = 'satellite';

-- 4. Idempotent IoT Telemetry Events
CREATE TABLE IF NOT EXISTS telemetry_events (
    device INTEGER NOT NULL REFERENCES records(id) ON DELETE CASCADE,
    event  VARCHAR(100) NOT NULL,
    PRIMARY KEY (device, event)
);

-- 5. Pricing Catalog (AGROS Plans)
CREATE TABLE IF NOT EXISTS catalog (
    plan  VARCHAR(30) PRIMARY KEY,
    price INTEGER
);
INSERT INTO catalog (plan, price) VALUES
    ('Basic', 0),
    ('Agro Analytics', 150000),
    ('Smart Farm', 300000),
    ('Enterprise', 1500000)
ON CONFLICT (plan) DO UPDATE SET price = EXCLUDED.price;

-- 6. Support, Recovery, Onboarding & Invitations
CREATE TABLE IF NOT EXISTS contact_requests (
    id      SERIAL PRIMARY KEY,
    name    VARCHAR(120),
    email   VARCHAR(180),
    message VARCHAR(2000)
);
CREATE INDEX IF NOT EXISTS idx_contact_requests_email ON contact_requests (email);

CREATE TABLE IF NOT EXISTS password_resets (
    digest  VARCHAR(64) PRIMARY KEY,
    uid     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_password_resets_uid ON password_resets (uid);
CREATE INDEX IF NOT EXISTS idx_password_resets_expires ON password_resets (expires);

CREATE TABLE IF NOT EXISTS onboarding_profiles (
    org  INTEGER PRIMARY KEY REFERENCES organizations(id) ON DELETE CASCADE,
    data JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS team_invitations (
    id      SERIAL PRIMARY KEY,
    org     INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email   VARCHAR(180),
    role    VARCHAR(30),
    digest  VARCHAR(64) UNIQUE,
    expires INTEGER,
    status  VARCHAR(30)
);
CREATE INDEX IF NOT EXISTS idx_team_invitations_org_status ON team_invitations (org, status);
CREATE INDEX IF NOT EXISTS idx_team_invitations_expires ON team_invitations (expires);

-- 7. Demo JSONB Snapshot Store (stores full demo_seed.json inside PostgreSQL)
CREATE TABLE IF NOT EXISTS demo_snapshots (
    id         SERIAL PRIMARY KEY,
    key        VARCHAR(64) NOT NULL UNIQUE,
    payload    JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_demo_snapshots_payload_gin ON demo_snapshots USING GIN (payload jsonb_path_ops);

-- 8. PostGIS Spatial View for Fields
CREATE OR REPLACE VIEW field_geometries AS
SELECT
    id,
    org,
    data->>'name' AS field_name,
    (data->>'ec')::DOUBLE PRECISION AS ec,
    ST_SetSRID(ST_MakePoint((data->>'lon')::DOUBLE PRECISION, (data->>'lat')::DOUBLE PRECISION), 4326) AS point,
    CASE
        WHEN data->>'boundary' IS NOT NULL
        THEN ST_SetSRID(ST_GeomFromGeoJSON(data->>'boundary'), 4326)
    END AS boundary
FROM records
WHERE kind = 'field';
