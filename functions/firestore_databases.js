/**
 * Identifiants des bases Firestore utilisées par MON-AGENT.
 * Android (AI Studio) écrit sur la base nommée, pas sur (default).
 */
"use strict";

/** Base par défaut Firebase (tests génériques / outils). */
const DEFAULT_DATABASE_ID = "(default)";

/**
 * Base utilisée par l'app Android (R.string.firestore_database_id).
 * Doit rester alignée avec app/src/main/res/values/firebase_applet_config.xml
 */
const ANDROID_DATABASE_ID =
  "ai-studio-android-montyimm-cd75241a-b5fc-44ff-a2a6-4ccc33fec8d3";

/** Bases sur lesquelles enregistrer les déclencheurs Cloud Functions. */
const TRIGGER_DATABASE_IDS = [DEFAULT_DATABASE_ID, ANDROID_DATABASE_ID];

module.exports = {
  DEFAULT_DATABASE_ID,
  ANDROID_DATABASE_ID,
  TRIGGER_DATABASE_IDS,
};
