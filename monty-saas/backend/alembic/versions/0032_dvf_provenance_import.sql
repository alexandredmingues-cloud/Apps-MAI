-- 0032 — Traçabilité des mutations DVF et journal des imports officiels.
-- Additif : aucune donnée utilisateur supprimée. Les lignes de démonstration historiques
-- (préfixes seed-/sec-/city-) sont conservées mais explicitement reclassées SYNTHETIC_DEMO
-- afin de ne plus jamais être exploitées comme comparables réels.

ALTER TABLE dvf_mutations_cache
    ADD COLUMN IF NOT EXISTS source_dataset varchar(160) NOT NULL DEFAULT 'dvf',
    ADD COLUMN IF NOT EXISTS source_url varchar(500),
    ADD COLUMN IF NOT EXISTS collected_at timestamptz,
    ADD COLUMN IF NOT EXISTS data_year integer,
    ADD COLUMN IF NOT EXISTS nature_mutation varchar(40),
    ADD COLUMN IF NOT EXISTS code_insee varchar(8),
    ADD COLUMN IF NOT EXISTS code_postal varchar(8),
    ADD COLUMN IF NOT EXISTS cadastral_refs text,
    ADD COLUMN IF NOT EXISTS rooms integer,
    ADD COLUMN IF NOT EXISTS land_surface_m2 integer,
    ADD COLUMN IF NOT EXISTS validation_status varchar(24) NOT NULL DEFAULT 'UNVERIFIED',
    ADD COLUMN IF NOT EXISTS data_kind varchar(24) NOT NULL DEFAULT 'UNKNOWN',
    ADD COLUMN IF NOT EXISTS updated_at timestamptz NOT NULL DEFAULT now();

UPDATE dvf_mutations_cache
SET collected_at = COALESCE(collected_at, synced_at),
    data_year = COALESCE(data_year, year),
    updated_at = COALESCE(updated_at, synced_at)
WHERE collected_at IS NULL OR data_year IS NULL;

-- Les anciens jeux de démonstration ne doivent plus être servis comme ventes réelles.
UPDATE dvf_mutations_cache
SET validation_status = 'SYNTHETIC_DEMO',
    data_kind = 'SYNTHETIC_DEMO'
WHERE mutation_id LIKE 'seed-%'
   OR mutation_id LIKE 'sec-%'
   OR mutation_id LIKE 'city-%'
   OR source IN ('referentiel_secteur', 'referentiel_ville', 'seed');

-- Les lignes officielles déjà importées avec coordonnées sont géolocalisées.
UPDATE dvf_mutations_cache
SET data_kind = 'GEOLOCATED',
    validation_status = CASE WHEN latitude IS NOT NULL AND longitude IS NOT NULL THEN 'VALIDATED' ELSE 'PARTIAL' END
WHERE data_kind = 'UNKNOWN'
  AND latitude IS NOT NULL
  AND longitude IS NOT NULL;

UPDATE dvf_mutations_cache
SET data_kind = 'OFFICIAL_IMPORTED',
    validation_status = CASE WHEN latitude IS NOT NULL AND longitude IS NOT NULL THEN 'VALIDATED' ELSE 'PARTIAL' END
WHERE data_kind = 'UNKNOWN';

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'dvf_validation_status_chk'
    ) THEN
        ALTER TABLE dvf_mutations_cache
            ADD CONSTRAINT dvf_validation_status_chk
            CHECK (validation_status IN ('VALIDATED', 'PARTIAL', 'REJECTED', 'UNVERIFIED', 'SYNTHETIC_DEMO'));
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'dvf_data_kind_chk'
    ) THEN
        ALTER TABLE dvf_mutations_cache
            ADD CONSTRAINT dvf_data_kind_chk
            CHECK (data_kind IN ('OFFICIAL_IMPORTED', 'GEOLOCATED', 'ENRICHED', 'SYNTHETIC_DEMO', 'UNKNOWN'));
    END IF;
END
$$;

CREATE INDEX IF NOT EXISTS idx_dvf_cache_validation
    ON dvf_mutations_cache (validation_status, data_kind);

CREATE INDEX IF NOT EXISTS idx_dvf_cache_commune_year
    ON dvf_mutations_cache (code_insee, data_year);

CREATE INDEX IF NOT EXISTS idx_dvf_cache_collected
    ON dvf_mutations_cache (collected_at DESC);

CREATE TABLE IF NOT EXISTS dvf_import_runs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    sector_code varchar(16) NOT NULL,
    code_insee varchar(8),
    data_year integer,
    source_dataset varchar(160) NOT NULL,
    source_url varchar(500),
    status varchar(24) NOT NULL CHECK (status IN ('RUNNING', 'COMPLETED', 'PARTIAL', 'FAILED')),
    rows_fetched integer NOT NULL DEFAULT 0,
    rows_accepted integer NOT NULL DEFAULT 0,
    rows_rejected integer NOT NULL DEFAULT 0,
    rows_duplicates integer NOT NULL DEFAULT 0,
    error_message text,
    started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz
);

CREATE INDEX IF NOT EXISTS idx_dvf_import_runs_sector_year
    ON dvf_import_runs (sector_code, data_year DESC, started_at DESC);
