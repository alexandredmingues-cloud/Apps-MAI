-- Monty SaaS — Migration 0014 (non destructive et réversible)
-- La clé d'objet du stockage distant devient une donnée persistée : sans elle,
-- la route de téléchargement reconstruisait `apk/<id>-<fichier>` à trois endroits
-- différents, et une version dont les métadonnées survivent en base ne pouvait
-- plus être servie après un redémarrage.

ALTER TABLE mobile_app_releases
  ADD COLUMN IF NOT EXISTS object_key varchar(300) NOT NULL DEFAULT '';

-- Reprise des lignes existantes : la convention historique de clé est conservée.
UPDATE mobile_app_releases
   SET object_key = 'apk/' || id || '-' || file_name
 WHERE object_key = '';

CREATE INDEX IF NOT EXISTS idx_mobile_releases_object_key
  ON mobile_app_releases (object_key);
