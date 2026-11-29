-- Monty SaaS — Vérification RLS réelle sur PostgreSQL 16 (exécutée en une seule transaction)
-- Usage : psql -1 -v ON_ERROR_STOP=1 -U postgres -d monty -f verify_rls_postgres.sql
-- Un superuser contourne toujours la RLS (même FORCE) : le script crée donc un rôle
-- applicatif non privilégié `monty_app` et exécute les assertions sous ce rôle.

\set ON_ERROR_STOP on

-- 0. Rôle applicatif non privilégié
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'monty_app') THEN
    CREATE ROLE monty_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
  END IF;
END $$;
GRANT USAGE ON SCHEMA public TO monty_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO monty_app;

-- 1. Données de test (insérées en superuser : la RLS ne s'applique pas)
INSERT INTO agencies (id, name, slug) VALUES
  ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'Agence A', 'agence-a'),
  ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', 'Agence B', 'agence-b');

INSERT INTO users (id, email, password_hash, display_name) VALUES
  ('11111111-1111-1111-1111-111111111111', 'a@a.fr', 'x', 'User A'),
  ('22222222-2222-2222-2222-222222222222', 'b@b.fr', 'x', 'User B'),
  ('33333333-3333-3333-3333-333333333333', 'buyer@b.fr', 'x', 'Buyer');

INSERT INTO agency_memberships (agency_id, user_id, role) VALUES
  ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '11111111-1111-1111-1111-111111111111', 'AGENT'),
  ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', '22222222-2222-2222-2222-222222222222', 'AGENT');

INSERT INTO properties (agency_id, assigned_agent_id, title, sector, property_type, price_euro, surface_m2, publication_status) VALUES
  ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '11111111-1111-1111-1111-111111111111', 'Bien A', 'S1', 'Appartement', 200000, 50, 'PUBLIEE'),
  ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', '22222222-2222-2222-2222-222222222222', 'Bien B', 'S2', 'Appartement', 300000, 60, 'PUBLIEE'),
  ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '11111111-1111-1111-1111-111111111111', 'Brouillon A', 'S1', 'Appartement', 210000, 52, 'BROUILLON');

INSERT INTO crm_contacts (agency_id, created_by_user_id, assigned_to_user_id, full_name, contact_type) VALUES
  ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', '11111111-1111-1111-1111-111111111111', '11111111-1111-1111-1111-111111111111', 'Contact A', 'Autre'),
  ('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', '22222222-2222-2222-2222-222222222222', '22222222-2222-2222-2222-222222222222', 'Contact B', 'Autre');

INSERT INTO rnic_access_passes (user_id, buyer_email, pass_token, expires_at) VALUES
  ('11111111-1111-1111-1111-111111111111', 'a@a.fr', 'pass-a', now() + interval '30 days'),
  ('22222222-2222-2222-2222-222222222222', 'b@b.fr', 'pass-b', now() + interval '30 days');

INSERT INTO seller_pack_orders (order_id, dossier_id, buyer_user_id, buyer_email, status) VALUES
  ('sp-a', 'doss-a', '11111111-1111-1111-1111-111111111111', 'a@a.fr', 'PAID'),
  ('sp-b', 'doss-b', '22222222-2222-2222-2222-222222222222', 'b@b.fr', 'PAID');

WITH src AS (
  INSERT INTO news_sources (name, domain, base_url) VALUES ('Source', 's.fr', 'https://s.fr') RETURNING id
)
INSERT INTO news_articles (slug, source_id, source_url, category, audience_scope, title, status)
SELECT v.slug, src.id, v.url, 'MARCHE_LOCAL', v.scope, v.title, v.status
FROM src, (VALUES
  ('art-public', 'https://s.fr/1', 'BOTH', 'Public', 'PUBLISHED'),
  ('art-pro', 'https://s.fr/2', 'PRO_ONLY', 'Pro', 'PUBLISHED'),
  ('art-draft', 'https://s.fr/3', 'BOTH', 'Brouillon', 'DRAFT')
) AS v(slug, url, scope, title, status);

INSERT INTO audit_logs (agency_id, actor_role, action_type) VALUES ('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'AGENT', 'TEST');

-- 2. Assertions d'isolation sous le rôle applicatif non privilégié
SET ROLE monty_app;

DO $$
DECLARE n int;
BEGIN
  -- 2.1 Agence A / AGENT : un seul bien, un seul contact, pas de fuite inter-agences
  PERFORM set_config('app.current_agency_id', 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', true);
  PERFORM set_config('app.current_user_id', '11111111-1111-1111-1111-111111111111', true);
  PERFORM set_config('app.current_role', 'AGENT', true);
  SELECT count(*) INTO n FROM properties;
  IF n <> 2 THEN RAISE EXCEPTION 'FAIL agence A voit % biens (attendu 2 : publié + brouillon)', n; END IF;
  IF EXISTS (SELECT 1 FROM properties WHERE title = 'Bien B') THEN
    RAISE EXCEPTION 'FAIL fuite inter-agences properties';
  END IF;
  SELECT count(*) INTO n FROM crm_contacts;
  IF n <> 1 THEN RAISE EXCEPTION 'FAIL agence A voit % contacts (attendu 1)', n; END IF;

  -- 2.2 Agence B / AGENT
  PERFORM set_config('app.current_agency_id', 'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', true);
  PERFORM set_config('app.current_user_id', '22222222-2222-2222-2222-222222222222', true);
  SELECT count(*) INTO n FROM properties;
  IF n <> 1 THEN RAISE EXCEPTION 'FAIL agence B voit % biens (attendu 1)', n; END IF;
  IF EXISTS (SELECT 1 FROM properties WHERE title = 'Bien A') THEN
    RAISE EXCEPTION 'FAIL fuite inter-agences properties B';
  END IF;

  -- 2.3 Sans contexte (portail public anonyme) : uniquement les annonces PUBLIÉES,
  --     jamais les brouillons, et aucune donnée CRM.
  PERFORM set_config('app.current_agency_id', '', true);
  PERFORM set_config('app.current_user_id', '', true);
  PERFORM set_config('app.current_role', '', true);
  SELECT count(*) INTO n FROM properties;
  IF n <> 2 THEN RAISE EXCEPTION 'FAIL portail public voit % biens (attendu 2 publiés)', n; END IF;
  IF EXISTS (SELECT 1 FROM properties WHERE title = 'Brouillon A') THEN
    RAISE EXCEPTION 'FAIL portail public expose un brouillon';
  END IF;
  SELECT count(*) INTO n FROM crm_contacts;
  IF n <> 0 THEN RAISE EXCEPTION 'FAIL sans contexte voit % contacts', n; END IF;

  -- 2.4 Contexte NON-UUID (Firebase `fb:<uid>` / slug d'agence) : fail-closed sans erreur
  PERFORM set_config('app.current_agency_id', 'agence-france-reseau', true);
  PERFORM set_config('app.current_user_id', 'fb:firebase-uid', true);
  PERFORM set_config('app.current_role', 'BUYER', true);
  SELECT count(*) INTO n FROM properties;
  IF n <> 0 THEN RAISE EXCEPTION 'FAIL contexte non-uuid voit % biens', n; END IF;
END $$;

-- 3. Pass RNIC & commandes Pack Vendeur : isolement par titulaire + accès service
DO $$
DECLARE n int;
BEGIN
  PERFORM set_config('app.current_agency_id', '', true);
  PERFORM set_config('app.current_user_id', '11111111-1111-1111-1111-111111111111', true);
  PERFORM set_config('app.current_role', 'BUYER', true);
  SELECT count(*) INTO n FROM rnic_access_passes;
  IF n <> 1 THEN RAISE EXCEPTION 'FAIL pass RNIC : titulaire A voit % lignes (attendu 1)', n; END IF;
  IF NOT EXISTS (SELECT 1 FROM rnic_access_passes WHERE pass_token = 'pass-a') THEN
    RAISE EXCEPTION 'FAIL pass RNIC : titulaire ne voit pas son propre pass';
  END IF;
  IF EXISTS (SELECT 1 FROM rnic_access_passes WHERE pass_token = 'pass-b') THEN
    RAISE EXCEPTION 'FAIL pass RNIC : fuite du pass de B vers A';
  END IF;

  PERFORM set_config('app.current_user_id', '22222222-2222-2222-2222-222222222222', true);
  SELECT count(*) INTO n FROM rnic_access_passes;
  IF n <> 1 THEN RAISE EXCEPTION 'FAIL pass RNIC : titulaire B voit % lignes', n; END IF;

  PERFORM set_config('app.current_user_id', '', true);
  PERFORM set_config('app.current_role', '', true);
  SELECT count(*) INTO n FROM rnic_access_passes;
  IF n <> 0 THEN RAISE EXCEPTION 'FAIL pass RNIC : sans contexte voit % lignes', n; END IF;
  SELECT count(*) INTO n FROM seller_pack_orders;
  IF n <> 0 THEN RAISE EXCEPTION 'FAIL commandes : sans contexte voit % lignes', n; END IF;

  PERFORM set_config('app.current_role', 'SERVICE', true);
  SELECT count(*) INTO n FROM rnic_access_passes;
  IF n <> 2 THEN RAISE EXCEPTION 'FAIL pass RNIC : service voit % lignes (attendu 2)', n; END IF;
  SELECT count(*) INTO n FROM seller_pack_orders;
  IF n <> 2 THEN RAISE EXCEPTION 'FAIL commandes : service voit % lignes (attendu 2)', n; END IF;

  -- Un acheteur ne voit que sa propre commande
  PERFORM set_config('app.current_role', 'BUYER', true);
  PERFORM set_config('app.current_user_id', '11111111-1111-1111-1111-111111111111', true);
  SELECT count(*) INTO n FROM seller_pack_orders;
  IF n <> 1 THEN RAISE EXCEPTION 'FAIL commandes : acheteur A voit % lignes', n; END IF;
  IF EXISTS (SELECT 1 FROM seller_pack_orders WHERE order_id = 'sp-b') THEN
    RAISE EXCEPTION 'FAIL commandes : fuite de la commande de B';
  END IF;
END $$;

-- 4. Actualités : brouillons et PRO_ONLY jamais exposés au public
DO $$
DECLARE n int;
BEGIN
  PERFORM set_config('app.current_role', '', true);
  SELECT count(*) INTO n FROM news_articles;
  IF n <> 1 THEN RAISE EXCEPTION 'FAIL actualités publiques : % visibles (attendu 1)', n; END IF;

  PERFORM set_config('app.current_role', 'AGENT', true);
  SELECT count(*) INTO n FROM news_articles;
  IF n <> 2 THEN RAISE EXCEPTION 'FAIL actualités pro : % visibles (attendu 2)', n; END IF;

  PERFORM set_config('app.current_role', 'DIRECTOR', true);
  SELECT count(*) INTO n FROM news_articles;
  IF n <> 3 THEN RAISE EXCEPTION 'FAIL actualités admin : % visibles (attendu 3)', n; END IF;
END $$;

-- 5. Immuabilité du journal d'audit
DO $$
DECLARE blocked boolean := false;
BEGIN
  -- Le trigger ne s'applique qu'aux lignes visibles : on se place dans le contexte de l'agence A.
  PERFORM set_config('app.current_agency_id', 'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', true);
  PERFORM set_config('app.current_role', 'DIRECTOR', true);
  BEGIN
    UPDATE audit_logs SET detail = 'altéré' WHERE action_type = 'TEST';
  EXCEPTION WHEN others THEN
    blocked := true;
  END;
  IF NOT blocked THEN RAISE EXCEPTION 'FAIL audit_logs a accepté un UPDATE'; END IF;
END $$;

-- 6. FORCE ROW LEVEL SECURITY sur toutes les tables multi-tenant
DO $$
DECLARE t text; m text[] := ARRAY[
  'agencies','agency_memberships','agency_invites','crm_contacts','advisor_private_notes',
  'contact_exchanges','follow_up_tasks','buyer_dossiers','properties','dvf_valuations',
  'visits','offers','seller_dossiers','seller_documents','ai_usage_logs','audit_logs',
  'agent_execution_logs','scout_proposals','pre_etat_date_dossiers','authorized_listing_feeds',
  'authorized_feed_items','public_inbound_leads','agency_notary_contacts','notary_transmissions',
  'agency_notifications','agency_feature_flags','client_portal_favorites','client_documents',
  'monty_ai_memories','monty_ai_conversations','monty_ai_pending_actions','monty_ai_audit_events',
  'agency_module_flags','lead_keyword_rules','monty_price_index_configs','monty_price_index_history',
  'rnic_access_passes','seller_pack_orders'
];
BEGIN
  FOREACH t IN ARRAY m LOOP
    IF NOT EXISTS (SELECT 1 FROM pg_class WHERE relname = t AND relforcerowsecurity) THEN
      RAISE EXCEPTION 'FAIL % sans FORCE ROW LEVEL SECURITY', t;
    END IF;
  END LOOP;
END $$;

RESET ROLE;
\echo 'RLS PostgreSQL : toutes les assertions ont réussi.'
