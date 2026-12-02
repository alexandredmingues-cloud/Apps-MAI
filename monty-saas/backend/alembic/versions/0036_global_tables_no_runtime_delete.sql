-- 0036 — retire DELETE au rôle runtime sur les tables globales sans RLS.
--
-- Ces tables n'ont pas de dimension agence (kill-switch global, catalogue APK,
-- configuration moteurs IA, consentements WhatsApp, cache DVF public, packs pays).
-- Elles restent globales, mais le runtime n'a aucune raison de supprimer leur
-- historique. Les suppressions restent réservées au pool `monty_service`.

REVOKE DELETE ON TABLE public.agent_governance_state FROM monty_app;
REVOKE DELETE ON TABLE public.country_jurisdiction_packs FROM monty_app;
REVOKE DELETE ON TABLE public.dvf_mutations_cache FROM monty_app;
REVOKE DELETE ON TABLE public.mobile_app_releases FROM monty_app;
REVOKE DELETE ON TABLE public.monty_ai_engine_configs FROM monty_app;
REVOKE DELETE ON TABLE public.whatsapp_consent_events FROM monty_app;
