/**
 * Déclencheurs Firestore (Cloud Functions v2).
 * Enregistrés sur (default) ET la base Android nommée pour éviter les conflits de cible.
 * Observabilité uniquement : pas d'écriture métier, pas de secrets, pas de Stripe.
 */
"use strict";

const { onDocumentWritten, onDocumentCreated } = require("firebase-functions/v2/firestore");
const { logger } = require("firebase-functions");
const { TRIGGER_DATABASE_IDS } = require("./firestore_databases");

const TRIGGER_OPTIONS = {
  region: "europe-west1",
  retry: false,
};

function changeMeta(event) {
  const before =
    event.data && event.data.before && event.data.before.exists
      ? event.data.before.data()
      : null;
  const after =
    event.data && event.data.after && event.data.after.exists
      ? event.data.after.data()
      : null;
  let action = "unknown";
  if (!before && after) action = "create";
  else if (before && after) action = "update";
  else if (before && !after) action = "delete";
  return { before, after, action };
}

/**
 * Enregistre le même handler sur chaque databaseId (évite silent miss Android vs default).
 * @param {string} exportBase
 * @param {"written"|"created"} kind
 * @param {string} document
 * @param {(event: any) => Promise<void>} handler
 */
function registerForAllDatabases(exportBase, kind, document, handler) {
  const out = {};
  TRIGGER_DATABASE_IDS.forEach((database, index) => {
    const suffix =
      index === 0
        ? ""
        : `_${String(database).replace(/[^a-zA-Z0-9]/g, "_").slice(0, 24)}`;
    const name = `${exportBase}${suffix}`;
    const options = { ...TRIGGER_OPTIONS, document, database };
    out[name] =
      kind === "created"
        ? onDocumentCreated(options, handler)
        : onDocumentWritten(options, handler);
  });
  return out;
}

const clientTriggers = registerForAllDatabases(
  "onClientWritten",
  "written",
  "users/{userId}/clients/{clientId}",
  async (event) => {
    const { action, after } = changeMeta(event);
    logger.info("firestore.client_written", {
      action,
      database: event.database,
      userId: event.params.userId,
      clientId: event.params.clientId,
      projectStage: after && after.projectStage,
      portalActive: after && after.portalActive,
    });
  }
);

const propertyTriggers = registerForAllDatabases(
  "onPropertyWritten",
  "written",
  "users/{userId}/properties/{propertyId}",
  async (event) => {
    const { action, before, after } = changeMeta(event);
    const pubBefore = before && before.publicationStatus;
    const pubAfter = after && after.publicationStatus;
    logger.info("firestore.property_written", {
      action,
      database: event.database,
      userId: event.params.userId,
      propertyId: event.params.propertyId,
      publicationStatus: pubAfter,
      publicationChanged: pubBefore !== pubAfter,
    });
  }
);

const visitTriggers = registerForAllDatabases(
  "onVisitWritten",
  "written",
  "users/{userId}/visits/{visitId}",
  async (event) => {
    const { action, after } = changeMeta(event);
    logger.info("firestore.visit_written", {
      action,
      database: event.database,
      userId: event.params.userId,
      visitId: event.params.visitId,
      status: after && after.status,
    });
  }
);

const offerTriggers = registerForAllDatabases(
  "onOfferWritten",
  "written",
  "users/{userId}/offers/{offerId}",
  async (event) => {
    const { action, after } = changeMeta(event);
    logger.info("firestore.offer_written", {
      action,
      database: event.database,
      userId: event.params.userId,
      offerId: event.params.offerId,
      status: after && after.status,
    });
  }
);

const sellerTriggers = registerForAllDatabases(
  "onSellerDossierWritten",
  "written",
  "users/{userId}/seller_dossiers/{dossierId}",
  async (event) => {
    const { action, after } = changeMeta(event);
    logger.info("firestore.seller_dossier_written", {
      action,
      database: event.database,
      userId: event.params.userId,
      dossierId: event.params.dossierId,
      status: after && after.status,
    });
  }
);

const contactTriggers = registerForAllDatabases(
  "onAgencyContactWritten",
  "written",
  "agencies/{agencyId}/contacts/{contactId}",
  async (event) => {
    const { action } = changeMeta(event);
    logger.info("firestore.agency_contact_written", {
      action,
      database: event.database,
      agencyId: event.params.agencyId,
      contactId: event.params.contactId,
    });
  }
);

const auditTriggers = registerForAllDatabases(
  "onAgencyAuditLogCreated",
  "created",
  "agencies/{agencyId}/audit_logs/{logId}",
  async (event) => {
    const data = event.data && event.data.data ? event.data.data() : {};
    logger.info("firestore.agency_audit_log_created", {
      database: event.database,
      agencyId: event.params.agencyId,
      logId: event.params.logId,
      eventType: data.eventType || data.type || null,
      actorUserId: data.actorUserId || data.userId || null,
    });
  }
);

module.exports = {
  ...clientTriggers,
  ...propertyTriggers,
  ...visitTriggers,
  ...offerTriggers,
  ...sellerTriggers,
  ...contactTriggers,
  ...auditTriggers,
};
