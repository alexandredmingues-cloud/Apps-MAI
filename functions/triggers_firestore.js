/**
 * Déclencheurs Firestore (Cloud Functions v2).
 * Observabilité uniquement : pas d'écriture métier, pas de secrets, pas de Stripe.
 */
"use strict";

const { onDocumentWritten, onDocumentCreated } = require("firebase-functions/v2/firestore");
const { logger } = require("firebase-functions");

const TRIGGER_OPTIONS = {
  region: "europe-west1",
  retry: false,
};

/**
 * @param {import("firebase-functions/v2/firestore").FirestoreEvent} event
 */
function changeMeta(event) {
  const before = event.data && event.data.before && event.data.before.exists
    ? event.data.before.data()
    : null;
  const after = event.data && event.data.after && event.data.after.exists
    ? event.data.after.data()
    : null;
  let action = "unknown";
  if (!before && after) action = "create";
  else if (before && after) action = "update";
  else if (before && !after) action = "delete";
  return { before, after, action };
}

/** clients — suivi dossier acquéreur */
exports.onClientWritten = onDocumentWritten(
  {
    ...TRIGGER_OPTIONS,
    document: "users/{userId}/clients/{clientId}",
  },
  async (event) => {
    const { action, after } = changeMeta(event);
    logger.info("firestore.client_written", {
      action,
      userId: event.params.userId,
      clientId: event.params.clientId,
      projectStage: after && after.projectStage,
      portalActive: after && after.portalActive,
    });
  }
);

/** properties — publication / mutations bien */
exports.onPropertyWritten = onDocumentWritten(
  {
    ...TRIGGER_OPTIONS,
    document: "users/{userId}/properties/{propertyId}",
  },
  async (event) => {
    const { action, before, after } = changeMeta(event);
    const pubBefore = before && before.publicationStatus;
    const pubAfter = after && after.publicationStatus;
    logger.info("firestore.property_written", {
      action,
      userId: event.params.userId,
      propertyId: event.params.propertyId,
      publicationStatus: pubAfter,
      publicationChanged: pubBefore !== pubAfter,
    });
  }
);

/** visits */
exports.onVisitWritten = onDocumentWritten(
  {
    ...TRIGGER_OPTIONS,
    document: "users/{userId}/visits/{visitId}",
  },
  async (event) => {
    const { action, after } = changeMeta(event);
    logger.info("firestore.visit_written", {
      action,
      userId: event.params.userId,
      visitId: event.params.visitId,
      status: after && after.status,
    });
  }
);

/** offers */
exports.onOfferWritten = onDocumentWritten(
  {
    ...TRIGGER_OPTIONS,
    document: "users/{userId}/offers/{offerId}",
  },
  async (event) => {
    const { action, after } = changeMeta(event);
    logger.info("firestore.offer_written", {
      action,
      userId: event.params.userId,
      offerId: event.params.offerId,
      status: after && after.status,
    });
  }
);

/** seller dossiers */
exports.onSellerDossierWritten = onDocumentWritten(
  {
    ...TRIGGER_OPTIONS,
    document: "users/{userId}/seller_dossiers/{dossierId}",
  },
  async (event) => {
    const { action, after } = changeMeta(event);
    logger.info("firestore.seller_dossier_written", {
      action,
      userId: event.params.userId,
      dossierId: event.params.dossierId,
      status: after && after.status,
    });
  }
);

/** CRM contacts (agence) */
exports.onAgencyContactWritten = onDocumentWritten(
  {
    ...TRIGGER_OPTIONS,
    document: "agencies/{agencyId}/contacts/{contactId}",
  },
  async (event) => {
    const { action } = changeMeta(event);
    logger.info("firestore.agency_contact_written", {
      action,
      agencyId: event.params.agencyId,
      contactId: event.params.contactId,
    });
  }
);

/** audit logs agence — création seule (évite rejeu sur updates) */
exports.onAgencyAuditLogCreated = onDocumentCreated(
  {
    ...TRIGGER_OPTIONS,
    document: "agencies/{agencyId}/audit_logs/{logId}",
  },
  async (event) => {
    const data = event.data && event.data.data ? event.data.data() : {};
    logger.info("firestore.agency_audit_log_created", {
      agencyId: event.params.agencyId,
      logId: event.params.logId,
      eventType: data.eventType || data.type || null,
      actorUserId: data.actorUserId || data.userId || null,
    });
  }
);
