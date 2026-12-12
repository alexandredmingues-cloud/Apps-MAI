# PR #82 — Durcissement du routage des prospects publics

Date : 10 décembre 2026
Branche : `fix/public-lead-routing-security-2026-12-10`
PR : [#82](https://github.com/alexandredmingues-cloud/Apps-MAI/pull/82), brouillon, base `fix/mon-agent-stabilization-2026-12-05`
SHA de départ : `8b3339bb7ce28779673b0a133d1e51aec9bac920`
SHA de code : `2077f3815103f838ab6e10b398c975407d59ae10`
SHA de déploiement : `54ee8d68434525b6c5b153b05b9e32629473df63`
SHA de documentation : HEAD de la branche après ce fichier

## 1. Objet

La PR #82 corrige un défaut de sécurité du formulaire public : une agence cible inconnue, mal formée ou non autorisée pouvait faire retomber la demande sur un tenant implicite, ou provoquer une erreur serveur. Le routage est désormais fail-closed, sans agence devinée.

## 2. Changements livrés

- `POST /api/v1/marketplace/public-leads` :
  - `agency_id` absent ou vide → prospect conservé dans la file neutre, `agency_id = NULL`, aucun contact CRM ;
  - `agency_id` mal formé → **400** ;
  - agence inexistante, non opt-in, tenant public ou abonnement `CANCELED` → **400** ;
  - agence valide opt-in → création du lead, du contact CRM, de la tâche et de la notification.
- Le service mémoire ne crée plus de contact CRM quand aucune agence n'est ciblée.
- Le dépôt PostgreSQL traduit les erreurs métier de la fonction `SECURITY DEFINER` en refus contrôlé, sans exposer le SQL.
- La fonction `monty_submit_public_lead` exige `accepts_public_leads = true` et exclut les agences `CANCELED`.
- Le workflow `MON-AGENT Web CRM Validation` se déclenche aussi sur les PR empilées vers `fix/**`.
- Le profil Coolify fait confiance à `X-Forwarded-For` uniquement parce que le backend n'est pas publié et reste derrière le reverse proxy ; la limite par IP ne s'effondre plus en une limite globale.
- En-tête public responsive : plus de débordement horizontal desktop/mobile ; test Playwright ajouté.

## 3. Preuves exécutées

| Contrôle | Résultat |
|---|---|
| Suite backend complète, PostgreSQL 16 + Redis, rôle `monty_app` | **503 tests exécutés, 0 échec, 8 ignorés** (APK uniquement) |
| Tests ciblés prospects publics | **17/17** |
| Tests PostgreSQL de la fonction de routage | **14/14** |
| Frontend `lint` / `typecheck` / build production | **0 / 0 / 0** |
| Playwright E2E | **18/18** (12 parcours CRM + 6 responsive desktop/mobile) |
| Compose Coolify | **5 services healthy** (`postgres`, `redis`, `backend`, `worker`, `frontend`) |
| Santé production du stack | `rls_enforced=true`, `database_reachable=true`, `redis_reachable=true`, `dev_auth_enabled=false`, stockage persistant |
| Smoke production | agence mal formée **400**, agence inconnue **400**, sans agence **201** avec `agency_id=null` |
| Rate limit production | 5 demandes acceptées, 6e **429** |
| File neutre en base | **3 leads**, **0 contact CRM**, `agency_id NULL` |
| Sauvegarde/restauration | dump PostgreSQL puis restauration scratch : **mêmes comptes, même révision 0038** |
| CI PR #81 | **verte** après relance du run annulé |
| Fusion #81 puis #82 sur `main` | **aucun conflit** (vérification locale, sans commit sur `main`) |

## 4. Sécurité constatée

- RLS PostgreSQL appliquée par le rôle runtime `monty_app` (`NOSUPERUSER`, `NOBYPASSRLS`) ; aucun accès SQL libre depuis le modèle.
- Les routes publiques ne révèlent pas l'existence d'une agence : refus uniforme **400**.
- La file neutre ne crée aucun contact CRM et n'est pas visible depuis une agence.
- Aucun secret de production utilisé ; le stack local utilise des secrets de test.
- Aucune PR fusionnée, aucun déploiement, aucune donnée de production modifiée.

## 5. Limites et problèmes ouverts

### P1

- **File neutre non exploitable dans l'interface** : les prospects sans agence sont bien stockés, mais aucun écran ou endpoint platform-admin ne permet de les consulter ou de les affecter. Les formulaires « alerte recherche » et « avis vendeur » n'envoient pas d'`agency_id` : leurs demandes restent donc neutres.
- **Aucune agence métier dans le jeu de données de démonstration** : la base fraîche ne contient que les tenants publics France/Portugal. Un test de routage réel vers une agence nécessite une inscription agence préalable.

### P2

- Les 8 tests APK restent ignorés localement faute de `apksigner`/`openssl` ; l'image Docker les installe, mais le runner local ne les exécute pas.
- Le stack Compose n'embarque pas Ollama : l'IA répond en mode dégradé ou refuse, sans succès simulé. La validation d'un modèle local reste à refaire sur l'hôte bêta.
- Le cache DVF n'est pas peuplé : les estimations DVF renvoient explicitement `DONNEES_INSUFFISANTES`.

### P3

- Le déclenchement CI des PR empilées vers `fix/**` est désormais couvert ; les autres bases d'intégration restent à vérifier.
- Le header desktop utilise une navigation scrollable à 1440 px ; une revue visuelle humaine reste recommandée.

## 6. Coût et ressources

- Aucune API payante appelée pour ces tests.
- Stack Compose au repos : environ **285 MiB** de RAM pour les cinq services, sans modèle local.
- Le coût par message en mode Ollama reste matériel (CPU/GPU/RAM), pas facturé à l'API.

## 7. Verdict

Le routage public est **FUNCTIONAL** et fail-closed sur le périmètre testé. La bêta privée peut recevoir des prospects sans fuite inter-agences ni création de contact fantôme. Elle n'est pas encore complète pour exploiter la file neutre : c'est le prochain chantier P1.
