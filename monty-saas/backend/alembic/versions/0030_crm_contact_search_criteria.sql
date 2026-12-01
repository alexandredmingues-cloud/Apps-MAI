-- 0030 — critères de recherche et de qualification immobilière CRM.
-- Colonne additive : les contacts existants conservent un objet vide.
ALTER TABLE crm_contacts
    ADD COLUMN IF NOT EXISTS search_criteria jsonb NOT NULL DEFAULT '{}'::jsonb;
