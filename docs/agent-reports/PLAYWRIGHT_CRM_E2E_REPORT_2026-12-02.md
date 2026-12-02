# Rapport — parcours CRM Playwright

Date : 2026-12-02
Branche : `test/playwright-crm-e2e-2026-12-02`
Base : `fix/site-completion-2026-12-02` (`c3f2b1f`)

Aucun merge dans #64, aucune modification de `main`, aucun déploiement Vercel/Supabase, aucune modification du comportement métier.

## Objet

Exécuter les parcours utilisateur réels dans Chromium contre l'API FastAPI et PostgreSQL :

- inscription d'une agence ;
- création d'un acquéreur ;
- modification de ses critères ;
- rechargement de la page ;
- déconnexion et reconnexion ;
- création et modification d'un vendeur ;
- gestion d'une erreur API ;
- rejet d'un jeton invalide par le backend ;
- isolation des contacts entre deux agences.

## Fichiers ajoutés/modifiés

```text
.github/workflows/web-crm-validation.yml
.gitignore
monty-saas/frontend/package.json
monty-saas/frontend/package-lock.json
monty-saas/frontend/playwright.config.ts
monty-saas/frontend/e2e/crm.spec.ts
```

La CI ajoute un job `Playwright CRM end-to-end` avec PostgreSQL 16, Redis 7, API FastAPI, Next.js et publication des rapports.

## Exécution locale

Environnement :

- PostgreSQL 16, base `monty_test` ;
- rôle applicatif `monty_app` `NOSUPERUSER` / `NOBYPASSRLS` ;
- API FastAPI `http://127.0.0.1:18000` ;
- frontend Next.js `http://127.0.0.1:3100` ;
- Playwright 1.65.2, Chromium 159 ;
- migrations jusqu'à `0031_signed_rls_policy_residuals`.

Commandes :

```text
$ npm run typecheck
$ npm run lint
$ PLAYWRIGHT_BASE_URL=http://127.0.0.1:3100 \
  PLAYWRIGHT_API_BASE_URL=http://127.0.0.1:18000 \
  npx playwright test --project=chromium --reporter=list

Running 2 tests using 1 worker

✓ 1 acquéreur et vendeur : création, critères, session, rechargement et erreurs API (8.0s)
✓ 2 isolation multi-agence : les contacts d'une agence ne sont pas visibles dans une autre (2.3s)

2 passed (10.9s)
```

Captures générées :

```text
test-results/crm-acquéreur-et-vendeur-.../crm-buyer-seller.png
test-results/crm-isolation-multi-agence-.../crm-cross-agency.png
```

## Détail des scénarios

### Scénario 1

1. Inscription UI d'une agence directrice.
2. Navigation vers le CRM.
3. Création d'un acquéreur avec secteur, budget et critères.
4. Modification des critères : `parking, terrasse, ascenseur`, budget max `520000`.
5. Rechargement complet de la page et vérification de la persistance.
6. Déconnexion puis reconnexion avec les mêmes identifiants.
7. Création d'un vendeur avec secteur, surface, prix et adresse.
8. Modification du prix souhaité à `595000`.
9. Interception réseau d'une réponse `503` sur `/api/v1/crm/contacts` : l'interface affiche l'avertissement API sans planter.
10. Injection d'un jeton invalide dans `sessionStorage` : le backend répond `401`, l'interface efface la session et affiche `Déconnecté`.

Le point 9 est une simulation réseau explicite, pas une panne backend réelle. Le point 10 utilise le vrai endpoint `/auth/me` et un vrai rejet `401`.

### Scénario 2

1. Création de l'agence A et de l'agence B via l'API réelle.
2. Création d'un contact dans chaque agence.
3. Connexion UI à l'agence A : le contact A est visible, le contact B est absent.
4. Déconnexion, connexion UI à l'agence B : le contact B est visible, le contact A est absent.

## Limites

- Aucun test contre la production ni contre Supabase distant.
- Aucun test Android dans ce rapport.
- La panne `503` est simulée par interception Playwright ; seule la réponse `401` du jeton invalide est une erreur backend réelle.
- Vercel n'est pas concerné par cette preuve.
- La CI doit confirmer le résultat sur le HEAD poussé.
