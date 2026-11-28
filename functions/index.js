/**
 * MON-AGENT — Cloud Functions (Firebase)
 *
 * - health HTTP
 * - déclencheurs Firestore (observabilité)
 * - webhooks Stripe / métier multi-tenant : FastAPI uniquement
 */
"use strict";

const { onRequest } = require("firebase-functions/v2/https");
const { setGlobalOptions } = require("firebase-functions/v2");
const logger = require("firebase-functions/logger");

setGlobalOptions({
  region: "europe-west1",
  maxInstances: 10,
});

exports.health = onRequest(
  {
    cors: false,
    invoker: "public",
  },
  (request, response) => {
    if (request.method !== "GET") {
      response.status(405).json({ error: "method_not_allowed" });
      return;
    }
    logger.info("health_check", { path: request.path });
    response.status(200).json({
      status: "ok",
      service: "mon-agent-functions",
      region: "europe-west1",
      timestamp: new Date().toISOString(),
    });
  }
);

const firestoreTriggers = require("./triggers_firestore");
exports.onClientWritten = firestoreTriggers.onClientWritten;
exports.onPropertyWritten = firestoreTriggers.onPropertyWritten;
exports.onVisitWritten = firestoreTriggers.onVisitWritten;
exports.onOfferWritten = firestoreTriggers.onOfferWritten;
exports.onSellerDossierWritten = firestoreTriggers.onSellerDossierWritten;
exports.onAgencyContactWritten = firestoreTriggers.onAgencyContactWritten;
exports.onAgencyAuditLogCreated = firestoreTriggers.onAgencyAuditLogCreated;
