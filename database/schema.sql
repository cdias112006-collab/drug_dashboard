-- ============================================================
--  Drug Analysis Database Schema
--  Engine: SQLite (file: drug_analysis.db)
-- ============================================================

PRAGMA foreign_keys = ON;

-- Conditions / disease categories
CREATE TABLE IF NOT EXISTS conditions (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT    NOT NULL UNIQUE,
    icd_code  TEXT,
    category  TEXT
);

-- Manufacturers
CREATE TABLE IF NOT EXISTS manufacturers (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    name    TEXT NOT NULL UNIQUE,
    country TEXT DEFAULT 'India',
    city    TEXT
);

-- Core drugs table
CREATE TABLE IF NOT EXISTS drugs (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    name             TEXT    NOT NULL,
    generic_name     TEXT,
    condition_id     INTEGER REFERENCES conditions(id),
    manufacturer_id  INTEGER REFERENCES manufacturers(id),
    drug_class       TEXT,
    form             TEXT,          -- tablet, capsule, injection, cream
    dosage           TEXT,
    rating           REAL    CHECK(rating BETWEEN 0 AND 10),
    effectiveness    INTEGER CHECK(effectiveness BETWEEN 0 AND 100),
    satisfaction     INTEGER CHECK(satisfaction BETWEEN 0 AND 100),
    success_rate     INTEGER CHECK(success_rate BETWEEN 0 AND 100),
    prescriptions_m  REAL,          -- millions/year India market
    approved_year    INTEGER,
    created_at       DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Side effects (many-to-many via drug_side_effects)
CREATE TABLE IF NOT EXISTS side_effects (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL UNIQUE,
    severity  TEXT CHECK(severity IN ('mild','moderate','severe')) DEFAULT 'mild'
);

CREATE TABLE IF NOT EXISTS drug_side_effects (
    drug_id        INTEGER REFERENCES drugs(id) ON DELETE CASCADE,
    side_effect_id INTEGER REFERENCES side_effects(id) ON DELETE CASCADE,
    frequency      TEXT CHECK(frequency IN ('common','uncommon','rare')) DEFAULT 'common',
    PRIMARY KEY (drug_id, side_effect_id)
);

-- Indian state pharma data
CREATE TABLE IF NOT EXISTS state_pharma (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    state_name    TEXT NOT NULL UNIQUE,
    prescriptions REAL,   -- millions/year
    patients_m    REAL,   -- million patients
    hospitals     INTEGER,
    latitude      REAL,
    longitude     REAL
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_drugs_condition   ON drugs(condition_id);
CREATE INDEX IF NOT EXISTS idx_drugs_rating      ON drugs(rating DESC);
CREATE INDEX IF NOT EXISTS idx_drugs_presc       ON drugs(prescriptions_m DESC);
CREATE INDEX IF NOT EXISTS idx_dse_drug          ON drug_side_effects(drug_id);