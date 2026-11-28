# Suivi qualité, tests et performances — MON-AGENT

Dernière mise à jour : 2026-11-29.

## 1. Tests exécutés

| Périmètre | Commande | Résultat | Environnement |
|---|---|---|---|
| Backend complet | `pytest -q` | 174 passed, 13 skipped (sans base) | Python 3.12, sans PostgreSQL. |
| Backend complet + PostgreSQL | `pytest -q` avec `DATABASE_URL` | 189 passed, 3 skipped | PostgreSQL 16 local, migrations 0001→0021. |
| RLS inter-agences | `pytest tests/test_rls_cross_agency_bypass.py` | 9 passed | Rôle SQL `NOSUPERUSER NOBYPASSRLS`. |
| Isolation tenant | `pytest tests/test_rls_tenant_isolation.py` | 3 passed | PostgreSQL réel. |
| Revalidation de session | `pytest tests/test_auth_session_revalidation.py` | 1 passed | PostgreSQL réel. |
| Migrations | `alembic upgrade head` | 21 révisions appliquées | Base vierge. |
| URL Alembic brute | `alembic upgrade head` avec `postgresql://` | Succès après correctif | PostgreSQL 16. |
| Validation runtime | Script `verify_fixes.py` sous `mon_agent_app` | Pack Vendeur, publicité admin, Price Index OK | Rôle non privilégié. |

## 2. Invariants vérifiés

| Invariant | Requête | Résultat |
|---|---|---|
| Aucune policy ne lit un GUC falsifiable | `pg_policies WHERE qual LIKE '%current_setting%'` | 0 ligne. |
| Toutes les tables applicatives forcent la RLS | `pg_class WHERE relkind='r' AND NOT relforcerowsecurity` | Seule `alembic_version` est hors RLS. |
| Aucune policy `USING (true)` | `pg_policies WHERE qual='true' OR with_check='true'` | 0 ligne. |
| Toutes les tables à `agency_id` ont une policy tenant ou super-admin | jointure `information_schema.columns` / `pg_policies` | 0 table manquante. |

## 3. Performances

| Mesure | Valeur constatée | Seuil |
|---|---|---|
| Santé API, 80 requêtes concurrentes | p95 < 2 000 ms (smoke CI) | 2 000 ms. |
| Tests backend complets | ~10 s | — |
| Migrations sur base vierge | < 30 s | — |
| Charge réelle multi-agences | Non mesurée | À planifier avec k6 ou Locust. |

Aucun test de charge représentatif n'existe encore. Le smoke test de santé ne remplace pas une mesure de débit sur les routes métier.

## 4. Grille de notation honnête

Les notes ci-dessous sont des constats au 2026-11-29, pas des objectifs.

| Domaine | Note constatée | Justification |
|---|---:|---|
| Sécurité | 6/10 | P0 GUC corrigé et testé, mais PR non fusionnée, endpoints publics non limités, validation staging absente. |
| Isolation multi-agences | 8/10 | RLS forcée sur toutes les tables, 0 GUC, 13 tests réels ; validation HTTP sous rôle runtime incomplète. |
| Fiabilité backend | 7/10 | 189 tests verts, migrations reproductibles ; dépendances externes et workers peu testés. |
| Fonctionnalités métier | 4/10 | Nombreux modules présents, très peu de parcours E2E prouvés. |
| Flutter multiplateforme | 3/10 | PR #4 brouillon, CI verte, aucune validation fonctionnelle. |
| UX/UI | Non auditée | Pas d'audit accessibilité ni de test visuel. |
| Performances | 4/10 | Smoke de santé uniquement, aucun test de charge métier. |
| Tests et CI/CD | 7/10 | Bonne base backend et RLS ; CI Android/Flutter lourde, tests frontend limités. |
| Documentation | 6/10 | Architecture, sécurité et déploiement documentés ; registres désormais présents. |

## 5. Conditions de passage avant toute annonce de « production ready »

1. PR #11 et #12 relues, testées et fusionnées dans l'ordre de la pile.
2. Secret `RLS_CONTEXT_SECRET` provisionné des deux côtés et vérifié en staging.
3. Rôle `mon_agent_app` `NOSUPERUSER NOBYPASSRLS` validé par le health check.
4. Parcours Stripe Pack Vendeur et Pass RNIC testés en mode test.
5. Sauvegarde et restauration testées sur une base de staging.
6. PR #4 Flutter validée fonctionnellement ou explicitement reportée.
7. Aucun test neutralisé, aucune erreur masquée.
