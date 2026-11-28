"use strict";

const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.join(__dirname, "..");

test("firestore triggers module declares expected document paths", () => {
  const source = fs.readFileSync(path.join(ROOT, "triggers_firestore.js"), "utf8");
  const paths = [
    "users/{userId}/clients/{clientId}",
    "users/{userId}/properties/{propertyId}",
    "users/{userId}/visits/{visitId}",
    "users/{userId}/offers/{offerId}",
    "users/{userId}/seller_dossiers/{dossierId}",
    "agencies/{agencyId}/contacts/{contactId}",
    "agencies/{agencyId}/audit_logs/{logId}",
  ];
  for (const docPath of paths) {
    assert.match(source, new RegExp(docPath.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
  }
  assert.match(source, /onDocumentWritten/);
  assert.match(source, /onDocumentCreated/);
  assert.doesNotMatch(source, /STRIPE_SECRET|sk_live/);
});

test("index re-exports firestore triggers", () => {
  const source = fs.readFileSync(path.join(ROOT, "index.js"), "utf8");
  for (const name of [
    "onClientWritten",
    "onPropertyWritten",
    "onVisitWritten",
    "onOfferWritten",
    "onSellerDossierWritten",
    "onAgencyContactWritten",
    "onAgencyAuditLogCreated",
  ]) {
    assert.match(source, new RegExp(`exports\\.${name}\\s*=`));
  }
});
