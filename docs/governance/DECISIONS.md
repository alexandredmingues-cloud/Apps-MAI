# Journal des décisions techniques — MON-AGENT

| ID | Date | Décision | Contexte | Conséquences |
|---|---|---|---|---|
| ADR-001 | 2026-11-28 | Remplacer les GUC PostgreSQL d'autorisation par un jeton HMAC signé, court et à portée limitée. | Les GUC `app.current_*` étaient contrôlés par l'appelant, donc falsifiables. | Migration 0021, secret séparé du JWT, échec fermé si le secret manque. |
| ADR-002 | 2026-11-29 | Ne jamais restaurer les GUC d'autorisation lors d'un downgrade. | Un rollback ne doit pas rouvrir la faille P0. | `downgrade()` de 0021 volontairement vide ; rollback = restaurer le secret et le code applicatif compatible. |
| ADR-003 | 2026-11-29 | Toute identité injectée dans le contexte signé doit être un UUID. | Le vérificateur PostgreSQL rejette les `sub` non-UUID pour éviter les collisions et les valeurs sentinelles ambiguës. | Les flux système utilisent `00000000-0000-0000-0000-000000000000` ; les identités métier réelles sont conservées. |
| ADR-004 | 2026-11-29 | Aucun endpoint public ne choisit l'agence d'une session PostgreSQL à partir du corps de la requête. | Risque d'IDOR inter-agences sur les calculateurs et l'historique. | `/price-index/evaluate` n'accède à la base que pour un tenant authentifié et revalidé. |
| ADR-005 | 2026-11-29 | Une PR par correctif cohérent, empilée sur la PR de sécurité en cours. | La pile #1 → #2 → #5 → … → #11 n'est pas encore fusionnée ; mélanger les sujets rendrait la revue impossible. | PR #12 (correctifs) et #13 (gouvernance) restent en brouillon tant que la pile n'est pas validée. |
| ADR-006 | 2026-11-29 | L'automatisation d'audit est strictement en lecture seule. | Les audits ne doivent jamais modifier le dépôt, les secrets ou la production. | `permissions: contents: read`, aucun commentaire de PR, aucun auto-merge, artefacts conservés 30 jours. |
| ADR-007 | 2026-11-29 | La PR #4 Flutter reste ouverte, brouillon et non fusionnée. | Migration multiplateforme non validée fonctionnellement. | Aucune interaction de l'audit avec cette branche ; validation dédiée requise. |
| ADR-008 | 2026-11-29 | Ne pas déclarer une fonctionnalité « opérationnelle » sans parcours API, persistance et test. | Plusieurs modules n'ont qu'une interface ou des tests de domaine. | Registre des fonctionnalités au statut « partiel » tant que les parcours E2E manquent. |
