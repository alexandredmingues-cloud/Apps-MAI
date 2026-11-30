-- 0029 — géolocalisation des mutations DVF importées (additif, sans suppression de cache).
ALTER TABLE dvf_mutations_cache
    ADD COLUMN IF NOT EXISTS latitude double precision,
    ADD COLUMN IF NOT EXISTS longitude double precision,
    ADD COLUMN IF NOT EXISTS source varchar(80) NOT NULL DEFAULT 'dvf',
    ADD COLUMN IF NOT EXISTS address_label varchar(180);

CREATE INDEX IF NOT EXISTS idx_dvf_cache_geo
    ON dvf_mutations_cache (latitude, longitude);

CREATE INDEX IF NOT EXISTS idx_dvf_cache_sector_type_date
    ON dvf_mutations_cache (sector_code, property_type, date_mutation DESC);
