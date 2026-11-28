# Tableau de parité Kotlin ↔ Flutter — MON-AGENT

**Source Kotlin (référence)** : arborescence `app/src/main/java/com/example/` (~54 fichiers métier).  
**Source Flutter (PR #4, draft, non fusionnée)** : `monty-saas/mobile/` — 11 fichiers Dart.  
**Règle** : ne pas retirer Kotlin tant que la parité fonctionnelle n’est pas démontrée.

Légende : ✅ porté · 🟡 partiel / socle · ❌ absent · ⬜ non applicable

| Domaine fonctionnel | Kotlin (référence) | Flutter (`monty-saas/mobile`) | Statut |
|---|---|---|---|
| Socle app / navigation | `MainActivity`, Compose UI | `lib/main.dart` | 🟡 |
| Auth / session | Firebase Auth + App Check | `features/auth/data/session_repository.dart` | 🟡 |
| CRM contacts / dossiers | `MontyRepository`, `Acquereurs*` | `features/crm/*` (modèles + écran + tests) | 🟡 |
| Biens / portfolio | UI advisor + repositories | — | ❌ |
| Visites | ViewModels / repos Kotlin | — | ❌ |
| Offres | Kotlin data/UI | — | ❌ |
| Matching acquéreur–bien | logique Kotlin | — | ❌ |
| Documents / pièces | flux Kotlin | — | ❌ |
| Estimation DVF | `DvfValuationService` | — | ❌ |
| Cartographie / urbanisme | `AdvisorMapUrbanismTab`, geo services | — | ❌ |
| IA conseiller | `MontyAiService`, onglets AI | — | ❌ |
| Espace vendeur | `SellerRepository` / UI seller | — | ❌ |
| SaaS agence multi-tenant | `SaasAgencyRepository`, `SaasViewModel` | — | ❌ |
| Sécurité / RGPD client | `AppSecurityManager`, `RgpdComplianceManager` | — | ❌ |
| Sync offline Room | `MontyLocalDatabase` / DAOs | — | ❌ |
| Firestore nommé Android | `FirebaseFirestore.getInstance(databaseId)` | non branché | ❌ |
| CI mobile | Gradle assemble + unit tests | workflow Flutter sur PR #4 (analyse/tests/builds) | 🟡 |

## Inventaire quantitatif (PR #4 head `b808623`)

| Stack | Fichiers |
|---|---|
| Kotlin `app/` | 57 `.kt` (main+test) |
| Dart | 11 `.dart` |

## Conclusion honnête

Flutter est un **socle de migration** (CRM minimal + client API + tests unitaires).  
**Aucune parité** n’est démontrée pour biens, visites, matching, documents, DVF, vendeur, multi-agence SaaS ou offline Room.  
Kotlin reste la référence de production mobile. La PR #4 doit rester **ouverte, brouillon, non fusionnée** jusqu’à preuve de parité.
