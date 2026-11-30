-- 0027 — clé d'objet persistée pour les releases APK (porté de #21 0014).
ALTER TABLE mobile_app_releases
  ADD COLUMN IF NOT EXISTS object_key varchar(300) NOT NULL DEFAULT '';

UPDATE mobile_app_releases
   SET object_key = 'apk/' || id || '-' || file_name
 WHERE object_key = '';

CREATE INDEX IF NOT EXISTS idx_mobile_releases_object_key
  ON mobile_app_releases (object_key);
