# Audit Chatbot / MON-AGENT AI Core

- **Dépôt** : `alexandredmingues-cloud/Apps-MAI`
- **Branche d'audit** : `audit/chatbot-mon-agent-2026-11`
- **Base** : `main` = `341a481` (`feat: secure payment flow and authorize advisors`)
- **Date** : 2026-11-29
- **Périmètre** : Web Next.js (`monty-saas/frontend`), backend FastAPI (`monty-saas/backend`), mobile Android Kotlin (`app/`), docs/ADR, `.env.example`, CI.
- **Note importante sur le format mobile** : le cahier des charges mentionne un client **Flutter** (`monty-saas/mobile`). **Ce dossier n'existe pas** : il n'y a **aucun `pubspec.yaml` ni fichier `.dart`** dans le dépôt. Le client mobile réel est **Android natif Kotlin/Jetpack Compose** (`app/`). Toutes les conclusions « mobile » portent donc sur ce client Kotlin.

---

## 0. Résumé exécutif

**Statut global : `Partiel`.**

Le chatbot / assistant **n'est pas absent** : il existe un orchestrateur backend complet et réel (« **Monty AI Core** »), une interface conversationnelle **Web Pro** opérationnelle, et un assistant mobile Android fonctionnel. En revanche :

1. Le **cœur backend** est **réel et testé** (multi-moteurs, RBAC, anti-injection, RLS PostgreSQL, audit, quotas, cache sémantique, validation humaine) — il n'est **ni un stub ni une simulation**.
2. L'interface **Web** n'expose le chatbot **qu'aux rôles Pro** (section « Intelligence artificielle » pro-only). **Aucun chatbot n'est disponible pour les particuliers (BUYER/SELLER) sur le Web** alors que le backend autorise `ai:client`.
3. Le **mobile Android** possède un copilote conseiller et un assistant acquéreur, mais ceux-ci appellent **directement Gemini via Firebase AI Logic depuis le device**, en **contournant** Monty AI Core (pas de RBAC serveur, pas d'audit central, pas de quotas serveur, pas de garde anti-injection backend sur ce flux).
4. Plusieurs **incohérences / orphelins** : méthode `askOrchestratorWithFallback` **jamais appelée**, constante `AI_FALLBACK_MODEL_NAME` **jamais utilisée**, nom de modèle mobile codé en dur `gemini-3.8-flash` (différent du défaut backend `gemini-2.5-flash`), `app/google-services.json` **absent** (Firebase AI Logic inopérant en l'état), **aucun test unitaire IA côté Android**.
5. Le rôle **`ASSISTANT` n'a aucune permission IA** (`ai:pro` / `ai:client`) : les assistants d'agence ne peuvent pas utiliser Monty AI.

Le sous-système est donc **fonctionnel côté cœur + Web Pro**, mais **partiel** au sens produit (B2C Web absent, mobile hors gouvernance, incohérences de configuration).

| Plateforme | Statut chatbot | Commentaire |
|---|---|---|
| Backend FastAPI (Monty AI Core) | **Fonctionnel** | Orchestrateur réel, 11 endpoints, RLS, tests verts |
| Web Next.js — espace Pro | **Fonctionnel** | `MontyAIChatWorkspace` monté via `AgentsAndScoutPanel` (section `ai`) |
| Web Next.js — particuliers | **Absent** | Section `ai` pro-only ; portail `/mon-compte` sans onglet assistant |
| Android Kotlin — conseiller | **Fonctionnel (hors gouvernance)** | Gemini via Firebase AI Logic, streaming, rate-limit local |
| Android Kotlin — acquéreur | **Fonctionnel (hors gouvernance)** | Gemini via Firebase AI Logic, historique Firestore `buyer_chats` |
| 11 agents / Monty Scout | **Fonctionnel** | Anthropic (rotation) → OpenAI → repli déterministe |

---

## 1. Méthodologie & commandes de recherche

Recherche plein-texte des mots-clés demandés sur tout le dépôt (hors `node_modules` / `.next`) :

```bash
grep -rniE "chatbot|\bchat\b|assistant|monty.?ai|openai|anthropic|gemini|mistral|llm|\
RAG|embedding|vector|conversation|message|intent|prompt|agent|ADEME|DVF|estimation" \
  --include="*.py" --include="*.ts" --include="*.tsx" --include="*.dart" --include="*.kt" \
  --include="*.md" --include="*.json" --include="*.yaml" --include="*.yml" --include="*.env*" -l . \
  | grep -v node_modules | grep -v '\.next' | sort
```

Résultat (fichiers pivots) : `monty_ai_core.py`, `monty_ai_router.py`, `ai_agents_service.py`,
`openai_news_adapter.py`, `ademe_dpe_service.py`, `MontyAIChatWorkspace.tsx`,
`AgentsAndScoutPanel.tsx`, `MontyAiService.kt`, `MontySaasApiClient.kt`, `MontyViewModel.kt`,
`BuyerDossierAndAiTab.kt`, `AdvisorAnalyticsAndAiTabs.kt`, docs `AI_ORCHESTRATOR.md` /
`ARCHITECTURE.md` / `SECURITY.md` / `MONTY_V2_EVOLUTION_REPORT.md`.

Recherche des marqueurs d'inachevé (`TODO`, `FIXME`, `mock`, `stub`, `NotImplemented`, valeurs en dur) :

```bash
grep -rniE "TODO|FIXME|HACK|XXX|mock|stub|placeholder|coming soon|not implemented|à implémenter" \
  monty-saas/backend/app monty-saas/frontend/src app/src/main/java \
  --include="*.py" --include="*.ts" --include="*.tsx" --include="*.kt"
```

→ **Aucun `TODO`/`FIXME`/`mock`/`stub`** dans le chemin IA. Les seuls `placeholder` sont des attributs HTML/Kotlin d'UI. Le chatbot **n'est pas simulé par des réponses mock** côté backend.

---

## 2. Inventaire des composants (composant → fichier → état → preuve)

### 2.1 Backend FastAPI

| Composant | Fichier | État réel | Preuve |
|---|---|---|---|
| Orchestrateur Monty AI Core | `monty-saas/backend/app/domain/monty_ai_core.py` (1207 l.) | **Utilisé / réel** | `class MontyAICore` (l.829), `def chat(` (l.859) ; appels HTTP réels `_http_post_json` (l.578) |
| Registre multi-moteurs (local + cloud) | idem `AIModelRegistry` (l.206) | **Utilisé** | 9 moteurs : `local-qwen-2.5`, `local-mistral-nemo`, `local-llama-3.3`, `local-deepseek-r1`, `ext-anthropic-sonnet`, `ext-openai-gpt`, `ext-gemini-flash`, `ext-mistral-cloud`, `ext-deepseek-cloud` |
| Routage par tâche / mode confidentiel | `AITaskRouter` (l.354) | **Utilisé** | `select_candidates` filtre `confidential_safe`, `enabled`, clé présente |
| Gestion fournisseurs / clés | `AIProviderManager` (l.383) | **Utilisé** | `resolve_key`, `set_provider_key`, `_mask_secret` (l.130) |
| Sécurité prompt / PII | `AISecurityManager` (l.182) | **Utilisé** | anti-injection regex + `redact_direct_pii_for_ai` |
| Anti-SSRF URL LLM local | `validate_local_llm_url` (l.139) | **Utilisé** | blocage métadonnées cloud / loopback |
| Mémoire RGPD USER/AGENCY | `AIMemoryManager` (l.593) | **Utilisé** | `list_memories`, `upsert_memory`, `delete_memory` + isolation |
| Outils déterministes (HCSF, secteurs, Price Index) | `AIToolManager` (l.661) | **Utilisé** | `compute_hcsf_borrowing_capacity`, `MONTPELLIER_SECTORS` |
| Repli hors-ligne | `AIFallbackManager` (l.752) | **Utilisé** | réponse `TOOL_ASSISTED_OFFLINE` sans donnée inventée |
| Validation humaine actions sensibles | `_detect_sensitive_action` (l.845) + `AIPendingAction` | **Utilisé** | file `A_VALIDER` / `VALIDEE` / `REJETEE` |
| Cache sémantique TTL 900 s | `MontyAICore.CACHE_TTL_SECONDS` | **Utilisé** | `_semantic_cache`, clé `agency:task:confidential:sha256` |
| Quotas coût journalier | `AICostManager` (l.737) | **Utilisé** | `can_spend_external` vs `AI_DAILY_BUDGET_EURO` |
| Métriques / audit | `AIEvaluationManager` (l.780) | **Utilisé** | `metrics_summary`, `provider_comparison` |
| Routes HTTP | `monty-saas/backend/app/api/v1/monty_ai_router.py` (345 l.) | **Utilisé** | 11 endpoints (voir §3) |
| Enregistrement du routeur | `app/api/v1/router.py` | **Câblé** | `from app.api.v1.monty_ai_router import monty_ai_router` (l.28) ; `router.include_router(monty_ai_router)` (l.64) |
| Persistance PostgreSQL | `app/db/postgres_v3_orchestrator_repository.py` | **Utilisé / réel** | `record_chat_turn` (l.321), `list_conversations` (l.423), etc. SQL paramétré + session tenant |
| Schéma / RLS | `alembic/versions/0010_monty_ai_and_mobile_releases.sql` | **Réel** | `monty_ai_engine_configs`, `monty_ai_memories`, `monty_ai_conversations`, `monty_ai_pending_actions`, `monty_ai_audit_events` + `ENABLE ROW LEVEL SECURITY` |
| RBAC | `app/core/rbac.py` | **Utilisé** | `AI_ASSISTANT_PRO` (l.34), `AI_ASSISTANT_CLIENT` (l.35) |
| Config / clés | `app/core/config.py` | **Utilisé** | `openai_api_key`, `anthropic_api_keys`, `gemini_api_key`, `mistral_api_key`, `deepseek_api_key`, `local_llm_base_url`, `ai_daily_budget_euro` |
| 11 agents + Scout + WhatsApp | `app/domain/ai_agents_service.py` (603 l.) | **Utilisé / réel** | `run_agent` (l.280) → `_call_anthropic_with_rotation` (l.146) → `_call_openai` (l.215) → repli déterministe |
| Routes agents | `app/api/v1/legal_agents_router.py` | **Utilisé** | `/agents/catalog`, `/agents/run`, `/agents/logs`, `/agents/kill-switch`, `/agents/scout/*` |
| Rédaction annonce « IA » | `app/domain/marketplace_service.py:98` `generate_listing_copy` | **Simulé (template déterministe)** | Aucun appel LLM : génération par gabarit FR/PT |
| Briefing news « IA » | `app/services/openai_news_adapter.py` | **Réel + repli** | appel OpenAI + `deterministic_fallback` |
| ADEME DPE | `app/domain/ademe_dpe_service.py` | **Réel** | API `data.ademe.fr`, cache, repli |
| DVF / Price Index | `app/domain/monty_price_index_service.py` | **Réel** | 6 paliers, source DVF |

### 2.2 Web Next.js

| Composant | Fichier | État réel | Preuve |
|---|---|---|---|
| Espace conversationnel Monty AI | `monty-saas/frontend/src/components/ai/MontyAIChatWorkspace.tsx` (426 l.) | **Utilisé** | dialogue, mode confidentiel, import texte, mémoire RGPD, actions à valider |
| Panneau IA + 11 agents | `.../components/ai/AgentsAndScoutPanel.tsx` (429 l.) | **Utilisé** | 2 onglets « Assistant unifié » / « 11 Agents & Monty Scout » ; `<MontyAIChatWorkspace />` (l.162) |
| Montage dans l'app | `.../app/page.tsx` | **Câblé** | `import { AgentsAndScoutPanel }` (l.8) ; `activeSection === "ai"` → `<AgentsAndScoutPanel role={role} />` (l.333-334) |
| Entrée de navigation | `.../components/layout/MontyShell.tsx` | **Câblé** | `{ key: "ai", label: "Intelligence artificielle", ... }` (l.48) |
| Gating Pro | `.../app/page.tsx` | **Pro-only** | `proRestrictedSections = [..., "ai", ...]` (l.243-255) ; `requiresProAuth` (l.256) |
| Client API | `.../lib/api-client.ts` | **Complet** | `montyAiChat` (l.1074), `listMontyAiConversations` (l.1085), `listMontyAiMemories` (l.1090), `upsertMontyAiMemory` (l.1093), `deleteMontyAiMemory` (l.1105), `listMontyAiActions` (l.1111), `decideMontyAiAction` (l.1114), `admin*` (l.1120-1144) |
| Types | `.../lib/types.ts` | **Complet** | `MontyAIChatResponse` (l.986), `MontyAIConversationTurn` (l.1005), `MontyAIMemoryEntry` (l.1017), `MontyAIPendingAction` (l.1030), `MontyAIEngineConfig` (l.1043), `MontyAIMetricsSummary` (l.1063) |
| Console admin clés IA | `.../components/admin/AdminV2GovernancePanels.tsx` | **Câblé** | monté dans `AdminSaasConsole.tsx` (l.382) ; `handleSaveProviderKey` → `adminConfigureAiProviderKey` (l.126-134) ; affichage `masked_api_key` (l.350) |
| Portail particulier `/mon-compte` | `.../components/portal/ClientPortalView.tsx` | **Sans chatbot** | onglets `favorites/alerts/documents/seller/rnic` uniquement (l.53) |
| Génération annonce « IA » | `.../components/marketplace/MarketplacePublishForm.tsx` | **Template** | libellé « Générer titre & texte » (l.384) → `generate_listing_copy` (déterministe) |

### 2.3 Mobile Android Kotlin

| Composant | Fichier | État réel | Preuve |
|---|---|---|---|
| Service IA central | `app/src/main/java/com/example/data/MontyAiService.kt` (608 l.) | **Utilisé** | `Firebase.ai.generativeModel` (l.55, 71, 271, 303, 325) |
| Modèle config | idem `MontyAiModelConfig` | **En dur / incohérent** | `AI_MODEL_NAME = "gemini-3.8-flash"` (l.32) ; `AI_FALLBACK_MODEL_NAME = "gemini-2.5-flash"` (l.33) **jamais utilisé** |
| Copilote conseiller (streaming) | `streamAdvisorAnalysis` (l.93) | **Utilisé** | `advisorModel.generateContentStream` (l.149) |
| Assistant acquéreur (streaming) | `streamBuyerAssistantReply` (l.162) | **Utilisé** | `buyerAssistantModel.startChat(...)` (l.191) → Gemini direct |
| Passerelle backend + repli | `askOrchestratorWithFallback` (l.589) | **Orphelin / mort** | **Aucun appelant** dans `app/src` (voir preuve §4) |
| Client API SaaS | `app/src/main/java/com/example/data/remote/MontySaasApiClient.kt` | **Utilisé** | `chatWithMontyAi` (l.121) → `POST /api/v1/monty-ai/chat` (l.136) ; base URL par défaut `https://monty-saas-api.onrender.com` (l.235) |
| ViewModel IA | `app/src/main/java/com/example/ui/MontyViewModel.kt` | **Utilisé** | `generateAdvisorAi` (l.907), `askBuyerAssistant` (l.946) → `streamBuyerAssistantReply` (l.982) |
| UI acquéreur IA | `app/src/main/java/com/example/ui/buyer/BuyerDossierAndAiTab.kt` (1075 l.) | **Utilisé** | chat, questions rapides, historique `BuyerChatMessage` |
| UI conseiller IA | `app/src/main/java/com/example/ui/advisor/AdvisorAnalyticsAndAiTabs.kt` | **Utilisé** | actions `AdvisorAiAction` |
| Rate-limit local | `app/src/main/java/com/example/security/AppSecurityManager.kt` | **Utilisé** | `AI_ADVISOR` 10/min, `AI_BUYER_CHAT` 12/min (l.19-20) |
| Redaction PII locale | `app/src/main/java/com/example/security/RgpdComplianceManager.kt` | **Utilisé** | regex téléphone/e-mail/IBAN, `redactDirectPiiForAi` (l.75) |
| Persistance chat | `firestore.rules` `users/{uid}/buyer_chats` | **Sécurisé** | `isOwner(userId)`, `isValidBuyerChatMessage`, `update: if false` (l.553-563) |
| Configuration Firebase | `app/google-services.json` | **Absent (gitignoré)** | `.gitignore` l.20 ; `googleServices { missingGoogleServicesStrategy = WARN }` (`app/build.gradle.kts:82`) |

### 2.4 Docs / CI / env

| Élément | Fichier | Constat |
|---|---|---|
| Doc orchestrateur | `monty-saas/docs/AI_ORCHESTRATOR.md` | Décrit le routage multi-modèles + `gemini-3.8-flash` mobile |
| Architecture | `monty-saas/docs/ARCHITECTURE.md` | `POST /api/v1/monty-ai/*` documenté |
| Sécurité | `monty-saas/docs/SECURITY.md` | RBAC fail-closed, anti-SSRF, rate-limit Redis, clé Firebase publique |
| Rapport évolution | `monty-saas/docs/MONTY_V2_EVOLUTION_REPORT.md` | Phase 27 Monty AI Core (backend + frontend) |
| Audit initial | `monty-saas/docs/PHASE_0_AUDIT.md` | Inventaire `MontyAiService.kt` (Firebase AI Logic) |
| `.env.example` racine | `.env.example` | « Aucune clé API cliente… appels Gemini via Firebase AI Logic + App Check » |
| `.env.example` backend | `monty-saas/backend/.env.example` | `OPENAI_API_KEY`, `ANTHROPIC_API_KEY(S)`, `GEMINI_API_KEY`, `MISTRAL_API_KEY`, `DEEPSEEK_API_KEY`, `LOCAL_LLM_BASE_URL`, `AI_DAILY_BUDGET_EURO`, `PLATFORM_ADMIN_USER_IDS`, `LOCAL_LLM_ALLOW_PRIVATE_HOSTS` |
| CI | `.github/workflows/monty-ci.yml` | 3 jobs : backend `unittest discover`, frontend `typecheck`+`build`, Android `gradle :app:testDebugUnitTest` |

---

## 3. API / backend / auth

### 3.1 Endpoints Monty AI (préfixe `/api/v1/monty-ai`)

| Méthode | Route | RBAC | Persistance |
|---|---|---|---|
| POST | `/chat` | `ai:pro` **ou** `ai:client` (dans `core.chat`) | `monty_ai_conversations` + `monty_ai_audit_events` (+ action) |
| GET | `/conversations` | utilisateur (self) / `agency:manage` (agence) | PG ou mémoire |
| GET | `/memories` | self + scope AGENCY si `property:read` | PG ou mémoire |
| POST | `/memories` | idem | PG ou mémoire |
| DELETE | `/memories/{id}` | propriétaire / `agency:manage` | PG ou mémoire |
| GET | `/actions` | agence | PG ou mémoire |
| POST | `/actions/{id}/decide` | `property:write` | PG ou mémoire |
| GET | `/admin/engines` | `agency:manage` | registre + surcharge PG |
| PUT | `/admin/engines/{id}` | `agency:manage` + **plateforme** | PG |
| POST | `/admin/providers/key` | `agency:manage` + **plateforme** | runtime |
| GET | `/admin/metrics` | `agency:manage` | PG / mémoire |

- **Tenant scoping** : `get_current_tenant` (`deps.py`) décode le JWT (`sub`, `aid`, `role`) et construit `TenantContext` ; toutes les requêtes PG passent par `_open_tenant_session(ctx)` qui injecte `app.current_agency_id/user_id/role` (RLS PostgreSQL). Preuve : `postgres_v3_orchestrator_repository.py` + `alembic/versions/0010_*.sql` (`ENABLE ROW LEVEL SECURITY`).
- **Rate limiting** : `SlidingWindowRateLimiter` (Redis si `REDIS_URL`, sinon mémoire). Dans `MontyAICore.chat` : `max_requests=30 / 60 s` par `agency:user` (l.873-876). Limiteur global API `120/min` (`deps.py:45`). Helper `check_ai_rate_limit` `20/min` (`deps.py:54-56`) utilisé par agents/marketplace, **non branché sur `/monty-ai/chat`** (le cœur a son propre limiteur — non bloquant).
- **Validation** : Pydantic `MontyAIChatRequest` (`prompt` 2..4000, `task_type` enum, `context_payload` dict) ; sanitisation `InputSanitizer.sanitize_text(...,4000)` + anti-injection.
- **Streaming** : **non fourni côté backend** (`/chat` renvoie une réponse complète). Le streaming n'existe **que** côté Android (Gemini `generateContentStream` / `sendMessageStream`).
- **Historique / persistance** : PostgreSQL (conversations, audit, actions, mémoires, config moteurs) ou fallback mémoire (listes bornées 200/300).
- **Quotas** : plafond requêtes/minute + budget journalier `AI_DAILY_BUDGET_EURO` (défaut 15 €) ; les moteurs externes sont sautés si budget dépassé.

### 3.2 Rôles & permissions

```
MontyRole : SUPER_ADMIN, DIRECTOR, ADMIN, AGENT, ASSISTANT, BUYER, SELLER
AI_ASSISTANT_PRO    -> DIRECTOR, ADMIN, AGENT      (l.60/78/92)
AI_ASSISTANT_CLIENT -> BUYER, SELLER               (l.105/109)
ASSISTANT           -> AUCUNE permission IA         <-- écart
```

- **Écart RBAC notable** : le rôle `ASSISTANT` (assistant d'agence) n'a **ni `ai:pro` ni `ai:client`** → exclu de Monty AI côté backend, alors qu'il est considéré « Pro » dans le gating Web (`isProSession` inclut `ASSISTANT`). Un assistant voit donc la section IA mais reçoit **403** au premier appel.

---

## 4. Sécurité des clés

- **Clés strictement côté serveur** : lues depuis l'environnement (`config.py`) ou injectées à chaud via `/admin/providers/key` (réservé **plateforme** `PLATFORM_ADMIN_USER_IDS`, fail-closed : `is_platform_admin` l.173).
- **Aucune clé dans le client Web** : `grep` ne trouve aucune clé (`sk-`, `AIza`, `NEXT_PUBLIC`) dans `monty-saas/frontend/src`. Les seules occurrences `api_key` sont le formulaire admin (transmis au serveur) et `masked_api_key` (retour masqué).
- **Masquage** : `_mask_secret` (l.130) → `abcd••••wxyz` ; testé (`test_admin_provider_keys_are_strictly_masked_and_rbac_protected`).
- **Rotation Anthropic** : `_call_anthropic_with_rotation` itère sur `ANTHROPIC_API_KEYS` (multi-clés).
- **Anti-SSRF** : `validate_local_llm_url` bloque métadonnées cloud, link-local, loopback/privé sauf `LOCAL_LLM_ALLOW_PRIVATE_HOSTS=true`.
- **Logs / erreurs** : `AIEvaluationManager` journalise engine/statut/latence/coût — **pas** de clé. Les erreurs providers sont remontées via `failure_reasons` internes (non exposés : le routeur retire `_engine_used`, `_estimated_cost_euro`, `_sanitized_prompt` avant réponse).
- **Point d'attention mobile** : le mobile appelle Gemini **directement** via Firebase AI Logic. Ce n'est **pas** une clé brute dans l'APK (Firebase App Check + config projet), mais cela **sort du périmètre serveur** : RBAC, audit, quotas et garde anti-injection backend **ne s'appliquent pas** à ces flux. La clé Firebase publique doit être restreinte côté Google Cloud (documenté `SECURITY.md` §4).

---

## 5. Particuliers vs professionnels

- **Backend** : `ai:pro` (DIRECTOR/ADMIN/AGENT) et `ai:client` (BUYER/SELLER) — les deux ouvrent `/chat`.
- **Web** : la section « Intelligence artificielle » est **pro-only** (`proRestrictedSections` inclut `"ai"`). Le portail particulier `/mon-compte` (`ClientPortalView`) n'a **aucun onglet assistant**. → **Aucun chatbot B2C sur le Web.**
- **Mobile** : assistant acquéreur disponible (rôle acheteur) mais **via Gemini direct**, historique Firestore par utilisateur.
- **Feature flags** : module `agents` = « Monty AI & 11 Agents » statut `DISPONIBLE`, visible (`interconnections_service.py:85`). Les modules `dashboard`/`admin` sont verrouillés.
- **Quotas** : identiques par utilisateur (30/min cœur ; budget agence).

---

## 6. Fonctionnalités simulées ou inachevées (précis)

| # | Constat | Fichier : ligne | Impact |
|---|---|---|---|
| 1 | `askOrchestratorWithFallback` **défini mais jamais appelé** (code mort) | `app/src/main/java/com/example/data/MontyAiService.kt:589` | La passerelle « backend d'abord, Gemini en repli » **n'est pas utilisée** ; aucun flux mobile ne passe par Monty AI Core |
| 2 | `AI_FALLBACK_MODEL_NAME` **jamais utilisé** | `MontyAiService.kt:33` | Pas de repli de modèle effectif |
| 3 | Modèle mobile codé en dur `gemini-3.8-flash` ≠ défaut backend `gemini-2.5-flash` | `MontyAiService.kt:32` ; `config.py` (`GEMINI_MODEL`) | Incohérence ; si l'identifiant n'est pas valide pour Firebase AI Logic, **l'IA mobile échoue** sans repli |
| 4 | `app/google-services.json` **absent** (gitignoré) | `.gitignore:20` ; `app/build.gradle.kts:82` (`WARN`) | Firebase AI Logic **non initialisable** en l'état → IA mobile inopérante sur un checkout neuf |
| 5 | Assistant acquéreur/conseiller mobile **hors gouvernance backend** | `MontyAiService.kt:93,162` | Pas de RBAC/audit/quota serveur sur ces flux |
| 6 | **Aucun chatbot B2C sur le Web** | `ClientPortalView.tsx:53` (onglets) ; `page.tsx:243-256` | Particuliers sans assistant Web |
| 7 | Rôle `ASSISTANT` sans permission IA | `rbac.py:95-101` | 403 pour les assistants |
| 8 | « Générer titre & texte » = **template déterministe**, pas un LLM | `marketplace_service.py:98` ; `MarketplacePublishForm.tsx:384` | Attente produit « IA » non tenue (mais honnête, sans invention) |
| 9 | **Aucun test unitaire IA Android** | `app/src/test` (3 fichiers d'exemple) | Régression mobile non couverte |
| 10 | Pas de streaming côté backend | `monty_ai_router.py:29` | Latence perçue sur Web (réponse en un bloc) |

---

## 7. Preuves d'exécution (commandes + sorties)

### 7.1 Tests backend Monty AI (domaine)

```bash
cd monty-saas/backend && python -m pytest tests/test_monty_ai_core.py -q
# .......  [100%]   7 passed in 0.08s
```

### 7.2 Nouveaux tests d'intégration HTTP (ajoutés par cet audit)

```bash
cd monty-saas/backend && ENVIRONMENT=development python -m pytest tests/test_monty_ai_router_integration.py -q
# ......   [100%]   6 passed, 1 warning in 1.14s
```

Couverture : 401 sans Bearer ; chat BUYER `200` + `execution_mode=TOOL_ASSISTED_OFFLINE` + outil HCSF ;
anti-injection `400` ; BUYER `/admin/engines` `403` ; DIRECTOR voit les moteurs mais clé plateforme `403` ;
historique cloisonné par tenant (`count=0` pour une autre agence).

### 7.3 Suite backend complète (mode CI)

```bash
cd monty-saas/backend && ENVIRONMENT=development ENABLE_DEV_AUTH=true python -m unittest discover -s tests
# Ran 100 tests in 4.834s
# FAILED (failures=2, skipped=1)
```

Les **2 échecs sont préexistants et sans rapport avec le chatbot** :
`test_mobile_releases_and_apk.py` (`test_staged_production_apk_is_present_signed_and_verifiable`,
`test_admin_upload_publish_recommend_and_download_counter`) → artefact APK stagé **absent** du checkout
(`AssertionError: unexpectedly None`). Les 13 tests IA (7 domaine + 6 intégration) **passent**.

### 7.4 Frontend (typecheck + build)

```bash
cd monty-saas/frontend && npm ci && npm run typecheck   # exit 0 (aucune erreur TS)
cd monty-saas/frontend && NODE_ENV=production npm run build   # EXIT=0 (compilation Next OK)
```

### 7.5 Preuve « orphelin » mobile

```bash
grep -rn "askOrchestratorWithFallback" app/src
# app/src/main/java/com/example/data/MontyAiService.kt:589: suspend fun askOrchestratorWithFallback(
# (aucune autre occurrence => aucun appelant)
```

### 7.6 Environnement Android

```bash
which gradle ; java -version ; echo $ANDROID_HOME
# gradle: introuvable ; java: introuvable ; ANDROID_HOME vide
```

→ Les tests Android (`gradle :app:testDebugUnitTest`) **ne sont pas exécutables dans cet environnement**
(pas de JDK ni SDK Android). Ils le sont en CI (`.github/workflows/monty-ci.yml`, job `android-kotlin`).

---

## 8. Causes précises de la partialité

1. **Produit, pas technique** : le cœur est livré et testé. La « sensation d'absence » vient de l'**absence d'interface B2C Web** et du **gating Pro** de la section IA — un particulier ne voit jamais le chatbot sur le Web.
2. **Double implémentation mobile** : le mobile a été construit sur **Firebase AI Logic** (Gemini direct) avant/à côté de Monty AI Core ; la passerelle `askOrchestratorWithFallback` a été écrite mais **jamais branchée**. Résultat : deux chemins IA, dont un hors gouvernance.
3. **Configuration Firebase manquante** : `google-services.json` gitignoré + stratégie `WARN` → l'IA mobile ne démarre pas sur un checkout propre, ce qui donne l'impression d'un chatbot « absent » sur mobile.
4. **Incohérence de modèle** `gemini-3.8-flash` vs `gemini-2.5-flash` + fallback inutilisé → risque d'échec silencieux.
5. **Écart RBAC** sur `ASSISTANT` → 403 inattendu pour un rôle « Pro ».
6. **Aucune couverture de test Android** → les régressions mobile ne sont pas détectées.

---

## 9. Plan de réparation priorisé (réutilise l'existant, sans nouveau système)

### P0 — Bloquant production / sécurité

1. **Aligner la configuration du modèle mobile** : utiliser `AI_FALLBACK_MODEL_NAME` en repli réel et fixer un identifiant Gemini valide pour Firebase AI Logic (vérifier `gemini-3.8-flash` ; sinon `gemini-2.5-flash`). Fichier : `MontyAiService.kt:32-33`.
2. **Documenter/outiller `google-services.json`** : soit fournir un mécanisme de provisioning (secret CI / doc d'onboarding), soit dégrader proprement l'IA mobile si absent (message explicite, pas de crash). Fichier : `app/build.gradle.kts:82`, `README`.
3. **Brancher les flux mobiles sur Monty AI Core** (réutiliser `chatWithMontyAi` + `askOrchestratorWithFallback`) pour l'assistant acquéreur et le copilote conseiller, avec repli Gemini **uniquement** si le backend est indisponible — ainsi RBAC/audit/quota/anti-injection serveur s'appliquent. Fichiers : `MontyViewModel.kt` (`askBuyerAssistant`, `generateAdvisorAi`), `MontyAiService.kt`.
4. **Corriger le rôle `ASSISTANT`** : ajouter `AI_ASSISTANT_PRO` (ou documenter l'exclusion). Fichier : `rbac.py`.

### P1 — Complétude produit

5. **Exposer Monty AI aux particuliers sur le Web** en réutilisant `MontyAIChatWorkspace` dans un onglet « Assistant » du portail `/mon-compte`, en masquant les sous-fonctions Pro (mémoire `AGENCY`, validation d'actions) pour les rôles `BUYER/SELLER` (le backend autorise déjà `ai:client`). Fichiers : `ClientPortalView.tsx`, éventuellement `MontyAIChatWorkspace.tsx` (prop `audience`).
6. **Ajouter le streaming backend** (SSE) sur `/monty-ai/chat` pour l'UX Web, en conservant le fallback bloc.
7. **Rendre explicite** que « Générer titre & texte » est déterministe (libellé) ou le brancher sur le LLM via Monty AI Core.

### P2 — Qualité / observabilité

8. **Tests Android IA** (JVM + Robolectric) : `MontyAiModelConfig`, redaction PII, rate-limit, parsing réponses `chatWithMontyAi`.
9. **Mutualiser le limiteur** : brancher `check_ai_rate_limit` sur `/monty-ai/chat` (ou documenter le choix du limiteur interne).
10. **Métriques** : exposer `fallback_rate`/`cache_hit` dans un dashboard (déjà renvoyés par `/admin/metrics`).

---

## 10. Tests à ajouter (avec commandes exactes)

### 10.1 Déjà ajoutés par cet audit
- `monty-saas/backend/tests/test_monty_ai_router_integration.py` — 6 tests HTTP (RBAC, tenant, injection, non-fuite d'internes).
  ```bash
  cd monty-saas/backend && ENVIRONMENT=development python -m pytest tests/test_monty_ai_router_integration.py -q
  ```

### 10.2 Unitaires (backend)
- `test_monty_ai_core.py` (existant) : routage local, failover, mode confidentiel, injection, validation humaine, mémoire RGPD, masquage clés.
  ```bash
  cd monty-saas/backend && python -m pytest tests/test_monty_ai_core.py -q
  ```
- **À ajouter** : budget journalier dépassé → aucun appel externe ; `_detect_sensitive_action` par type ; cache sémantique TTL.

### 10.3 Intégration (backend, PostgreSQL)
- **À ajouter** : `record_chat_turn` + RLS (agence A ne lit pas agence B) avec base de test ; `decide_pending_action` idempotent.
  ```bash
  cd monty-saas/backend && DATABASE_URL=postgresql+asyncpg://... python -m pytest tests/ -q
  ```

### 10.4 Sécurité
- **À ajouter** : `/admin/providers/key` avec `PLATFORM_ADMIN_USER_IDS` défini (succès + clé masquée) ; SSRF (`169.254.169.254`, `127.0.0.1`) ; injection multilingue.
  ```bash
  cd monty-saas/backend && python -m pytest tests/test_monty_ai_router_integration.py tests/test_v3_orchestrator_ademe_storage_redis.py -q
  ```

### 10.5 Mobile Android (JVM)
- **À ajouter** : `MontyAiModelConfigTest` (modèle non vide, fallback distinct), `RgpdRedactionTest`, `RateLimiterTest`, `MontySaasApiClientChatParsingTest` (mock HTTP).
  ```bash
  gradle :app:testDebugUnitTest --tests "com.example.*Ai*"
  ```

### 10.6 E2E Web
- **À ajouter** (Playwright) : connexion DIRECTOR → section « Intelligence artificielle » → envoi prompt → réponse + historique ; connexion BUYER → accès refusé (pro-only) ; admin → saisie clé masquée.
  ```bash
  cd monty-saas/frontend && npx playwright test
  ```

### 10.7 Non-régression / CI
- Ajouter un step CI pour `pytest tests/test_monty_ai_router_integration.py` (le job actuel lance `unittest discover`, qui l'inclut déjà).
  ```bash
  cd monty-saas/backend && python -m unittest discover -s tests -v
  ```

---

## 11. Estimation d'effort & risques

| Lot | Effort | Risque | Notes |
|---|---|---|---|
| P0-1 alignement modèle + fallback | 0,5 j | Faible | Vérifier identifiant Gemini valide |
| P0-2 provisioning `google-services.json` | 0,5 j | Faible/Moyen | Secret CI + doc |
| P0-3 mobile → Monty AI Core | 3–4 j | **Moyen/Élevé** | Streaming vs non-streaming, gestion offline, tests device |
| P0-4 rôle ASSISTANT | 0,25 j | Faible | Décision produit |
| P1-5 assistant B2C Web | 2–3 j | Moyen | Réutiliser workspace + gating `ai:client` |
| P1-6 streaming backend SSE | 2 j | Moyen | Compat clients |
| P1-7 libellé génération annonce | 0,25 j | Faible | — |
| P2 tests Android + E2E | 2–3 j | Faible/Moyen | Nécessite SDK/CI |

**Risques principaux** :
- **Régression UX mobile** si l'on force le backend (latence, offline). → conserver le repli Gemini.
- **Fuite de données** si le mobile continue en direct sans garde : la redaction PII est **locale** (client), donc contournable. → privilégier le backend.
- **Coût** : basculer sur le cloud externe sans budget → surveiller `AI_DAILY_BUDGET_EURO`.
- **Identifiant modèle** : si `gemini-3.8-flash` est invalide, l'IA mobile échoue silencieusement (pas de fallback branché).

---

## 12. Décision Phase 2 (raccordement minimal)

**Aucun raccordement n'a été nécessaire côté Web Pro ni côté backend** : le composant existe **et est déjà câblé** (`page.tsx` → `AgentsAndScoutPanel` → `MontyAIChatWorkspace` ; routeur enregistré ; 11 endpoints opérationnels). Conformément à la consigne « ne crée pas un deuxième système », **aucun nouveau chatbot n'a été créé**.

Le seul élément réellement « non raccordé » est **`askOrchestratorWithFallback` (mobile)**, mais son branchement :
- modifie le flux de streaming (Gemini streaming → backend non-streaming) ;
- nécessite un device / Firebase et un SDK Android **indisponibles ici** (pas de JDK/SDK) ;
- n'est donc **ni faible risque ni testable** dans cet environnement.

→ Il est **documenté dans le plan (P0-3)** plutôt qu'implémenté à l'aveugle.

**Contribution de code retenue (faible risque, testable, améliore l'existant sans nouveau système)** :
ajout de **6 tests d'intégration HTTP** (`tests/test_monty_ai_router_integration.py`) couvrant le contrat
public réel des routes `/monty-ai/*` (RBAC, isolation tenant, anti-injection, non-fuite d'internes).
Aucune modification de code de production.

---

## 13. Conclusion

- **Le chatbot MON-AGENT AI Core n'est pas absent** : le backend est un **orchestrateur multi-moteurs réel, sécurisé et testé**, et l'interface **Web Pro** est opérationnelle.
- **La partialité** provient (a) de l'**absence d'interface B2C sur le Web**, (b) du **mobile qui contourne le backend** via Firebase AI Logic, (c) d'**incohérences de configuration** (modèle, `google-services.json`, rôle `ASSISTANT`) et (d) d'un **déficit de tests Android**.
- Le plan ci-dessus **réutilise l'existant** et priorise d'abord la **sécurité/configuration (P0)**, puis la **complétude produit (P1)**, puis la **qualité (P2)**.
