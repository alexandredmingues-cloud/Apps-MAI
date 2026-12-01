# MON-AGENT — Registre de Pilotage Centralisé

**Date de création / dernière mise à jour :** 2026-12-01
**Branche de travail :** `docs/master-progress-update-grok-2026-12-01-v2`
**Base :** `main` @ `2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`
**Auteur :** Agent Grok (audit autonome permanent)

## 1. État réel du projet

Plateforme immobilière multi-agences, multi-pays (FR prioritaire, PT isolé) :
- **Android** : Jetpack Compose + Room + Firebase (Firestore, Auth, App Check) + convergence SaaS.
- **Backend** : FastAPI + PostgreSQL 16/17 + RLS + Alembic (migrations jusqu'à ~0029 sur branches récentes) + Redis + Stripe + stockage objet (Supabase/S3).
- **Frontend** : Next.js 15 + React 19 + i18n.
- **Flutter** : migration progressive en cours (PR #4 ouverte en draft, non fusionnée — à conserver ainsi).

**Statut global :** Partiellement fonctionnel, sécurisation en cours via de nombreuses PR draft d'agents. Aucune fusion ni déploiement production effectué dans le cadre de cette mission.

## 2. Fonctionnalités (inventaire initial — à affiner)

| Domaine | Statut | Notes |
|---------|--------|-------|
| CRM (contacts, acquéreurs, vendeurs, Kanban) | Partiellement fonctionnelle | Code présent (Android + backend), tests partiels, isolation multi-agence à confirmer. |
| Estimation / DVF / Price Index | Partiellement fonctionnelle | Services Android + routers backend, caches géospatiaux. |
| DPE / Diagnostics ADEME | Partiellement fonctionnelle | Connecteur mentionné, réparations en cours dans audits. |
| Mandats / Visites / Offres | Non vérifiée | À auditer en profondeur. |
| Espace vendeur / acquéreur | Partiellement fonctionnelle | Vaults documents, portails UI Compose. |
| IA multi-fournisseurs / Chatbot | Partiellement fonctionnelle | Monty AI Core, audits en cours (PR #36). |
| Authentification / Multi-agences | En cours de durcissement | Firebase exchange, JWT, RLS, fail-fast production (PRs #56, #58, #54). |
| Stripe / Webhooks | Non vérifiée | Mentionné dans README, à auditer. |
| Flutter multiplateforme | En préparation | Squelette + CI, PR #4 draft. |
| Tests Android instrumentés | Partiellement OK | Échecs récents liés à config Firebase (project_id mismatch). |

**Légende :** Fonctionnelle et testée / Partiellement fonctionnelle / Simulée / Absente / Défectueuse / Non vérifiée.

## 3. Bugs / Risques ouverts prioritaires

1. **CI Android** : échecs sur mismatch `FIREBASE_EXPECTED_PROJECT_ID` vs `google-services.json` injecté (voir runs récents sur PR #58/#56). Secret à corriger par mainteneur.
2. **Isolation multi-agence** : garde-fous en cours (fail-fast PostgreSQL, RLS, stores mémoire interdits en prod).
3. **Migrations Alembic** : correctifs pour base vierge présents sur branches, à valider.
4. **Secrets / Config prod** : absence de secrets réels pour Firebase, Supabase, Stripe en CI/local.
5. **PR Flutter #4** : à laisser ouverte en draft.

## 4. Correctifs réalisés (référence branches/PRs)

- Nombreuses PR draft d'audit (security, CRM, backend, QA, Flutter) par agents précédents.
- PR #56 / #58 : durcissement P0/P1 fail-fast DB/stockage, isolation tenant, tests Android.
- Ce document : initialisation du registre.

## 5. Tests exécutés (extraits des PR)

- Backend : jusqu'à 383 tests OK sur PostgreSQL réel (PR #58).
- Frontend : lint/typecheck/build OK sur branches récentes.
- Android : unit tests + instrumentés partiels ; échecs config Firebase.
- Firestore rules : OK.

**Commandes types :**
```bash
# Backend
ENVIRONMENT=development ENABLE_DEV_AUTH=true \
DATABASE_URL_SYNC=postgresql+psycopg://postgres:postgres@127.0.0.1:5432/monty_test \
python -m unittest discover -s tests -v
```

## 6. Résultats CI récents

- Nombreux runs sur PRs : backend/frontend/firestore souvent verts ; Android instrumentés en échec config Firebase.
- Voir https://github.com/alexandredmingues-cloud/Apps-MAI/actions

## 7. PR et branches ouvertes (extrait)

- #4 : Flutter migration (draft, à conserver ouverte).
- #56, #58 : hardening P0/P1.
- #54 : audit web isolation tenant.
- Nombreuses autres drafts d'audit (48-52, etc.).

## 8. Risques de sécurité

- Isolation multi-tenant PostgreSQL/RLS et Firebase rules à confirmer end-to-end.
- Secrets non versionnés (correct), mais config CI à aligner.
- Pas de déploiement production dans le cadre de la mission.

## 9. Prochaines priorités

1. Corriger / documenter le mismatch Firebase CI (nécessite intervention secret).
2. Audit approfondi des routes API, modèles, migrations Alembic.
3. Vérification persistance CRM et isolation.
4. Stratégie de tests complète (unit, intégration, sécurité, e2e).
5. Recherche open source pertinente (CRM immo, carto, signatures) sans multiplications inutiles de deps.
6. Continuer améliorations isolées sur branches dédiées.

## 10. Historique des notes

- 2026-12-01 : Initialisation du registre par audit autonome. Comparaison aux audits précédents (PRs 48-58) : progrès sur fail-fast et isolation, CI Android encore bloquée par config.

---

**Règle :** Ce document est mis à jour après chaque correction significative. Ne jamais déclarer 100 % sans preuves reproductibles.
