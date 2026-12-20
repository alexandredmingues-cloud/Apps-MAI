# Migration Firebase vers Supabase — MON-AGENT

Date : 2026-12-01  
Branche : `migration/supabase-only-2026-12-01`  
Base de travail : `main` (`2b982ecc70a1844a4eb93dfc57726e9de31bc4ea`)

## Décision cible

Supprimer Firebase de l'écosystème MON-AGENT après remplacement fonctionnel de chaque usage par Supabase et les API métier FastAPI.

- **Identité** : Supabase Auth (email/mot de passe, récupération, vérification email; OAuth Google uniquement si souhaité).
- **Données** : PostgreSQL Supabase, migrations Alembic et politiques RLS multi-agences.
- **Fichiers** : Supabase Storage, déjà pris en charge par l'adaptateur backend existant.
- **Temps réel** : Supabase Realtime seulement pour les écrans qui en ont réellement besoin.
- **Métier** : FastAPI reste la couche serveur; les clients web/Android ne reçoivent jamais la clé `service_role`.
- **IA** : appels via Monty AI Core / fournisseurs configurés côté serveur; pas de Firebase AI Logic.

## État constaté sur `main`

### Firebase encore utilisé
- Android Gradle : plugins Google Services, Firebase BOM, Auth, Firestore, App Check et Firebase AI.
- Android : `MainActivity.kt`, `MontySaasApiClient.kt`, `MontyRepository.kt`, `SaasAgencyRepository.kt`, `SellerRepository.kt`, ViewModels et services IA dépendent encore de Firebase.
- Backend : `POST /api/v1/auth/firebase-exchange`, configuration `FIREBASE_PROJECT_ID` et résolution de rôles basée sur les claims Firebase.
- CI/docs : génération d'un faux `google-services.json` de CI et documentation Firebase.

### Socle Supabase déjà présent
- Configuration `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`.
- Adaptateur backend `app/core/storage.py` prenant en charge Supabase Storage.
- PostgreSQL/RLS, authentification FastAPI/PostgreSQL (`/api/v1/auth/register`, `register-client`, `login`) et JWT applicatifs déjà présents.
- Le stockage Supabase existant ne signifie pas encore que les comptes et données Firestore ont été migrés.

## Séquence obligatoire

1. **Socle Supabase** : confirmer le projet Supabase cible, utiliser sa base PostgreSQL, configurer Auth, URL, clés publiques et secrets serveur dans les environnements appropriés.
2. **Identité** : connecter Supabase Auth au backend; vérifier les JWT côté serveur et mapper les identités vers les utilisateurs, agences, rôles et adhésions existants. Prévoir une réinitialisation de mot de passe si les anciens hashes ne sont pas importables.
3. **Données** : inventorier les collections Firestore et leurs règles; créer les tables/migrations PostgreSQL et les politiques RLS équivalentes. Ne pas exposer la clé service_role aux applications.
4. **API** : fournir les endpoints FastAPI nécessaires pour les clients, biens, visites, offres, dossiers vendeurs, membres et invitations.
5. **Android** : remplacer les dépôts Firestore par des clients API/Supabase; conserver Room hors ligne et synchronisation contrôlée.
6. **IA** : remplacer Firebase AI Logic par les endpoints Monty AI Core.
7. **CI/docs** : supprimer les plugins, dépendances, secrets, fichiers et instructions Firebase uniquement lorsque plus aucun code ne les référence.
8. **Migration des données** : exporter Firestore, importer, comparer les volumes et contrôler les rattachements utilisateur/agence. Garder une sauvegarde source vérifiée.
9. **Validation** : tests unitaires, intégration PostgreSQL/RLS, authentification web et Android, tests d'isolation inter-agences, puis validation sur environnement de préproduction.

## Garde-fous

- Aucun changement sur `main`, aucune fusion et aucun déploiement dans cette phase.
- Ne pas supprimer le projet Firebase ni ses données avant export, import et rapprochement validés.
- Ne jamais commiter de clés Supabase, de mot de passe, de jeton ou de fichier de configuration secret.
- Toute route de migration doit échouer de manière fermée si l'identité, le tenant ou les permissions ne peuvent pas être vérifiés.
- La migration est terminée seulement après absence de dépendances Firebase dans le code actif et tests de bout en bout réussis.

## Blocages nécessitant les paramètres de l'environnement

- Projet Supabase cible et confirmation que sa base PostgreSQL est bien celle à utiliser en production.
- Accès/export des données Firestore pour préparer la migration sans perte.
- Configuration des secrets Supabase dans les environnements de préproduction et production (sans les transmettre dans GitHub en clair).
