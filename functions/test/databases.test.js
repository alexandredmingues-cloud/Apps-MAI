"use strict";

const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.join(__dirname, "..");
const REPO = path.join(ROOT, "..");

test("Android database id constant matches resource string", () => {
  const cfg = require(path.join(ROOT, "firestore_databases.js"));
  const xmlPath = path.join(
    REPO,
    "app/src/main/res/values/firebase_applet_config.xml"
  );
  const xml = fs.readFileSync(xmlPath, "utf8");
  assert.match(
    xml,
    new RegExp(
      `<string name="firestore_database_id"[^>]*>${cfg.ANDROID_DATABASE_ID.replace(
        /[.*+?^${}()|[\]\\]/g,
        "\\$&"
      )}</string>`
    )
  );
  assert.ok(cfg.TRIGGER_DATABASE_IDS.includes(cfg.DEFAULT_DATABASE_ID));
  assert.ok(cfg.TRIGGER_DATABASE_IDS.includes(cfg.ANDROID_DATABASE_ID));
});

test("triggers register for both database ids", () => {
  const source = fs.readFileSync(path.join(ROOT, "triggers_firestore.js"), "utf8");
  assert.match(source, /TRIGGER_DATABASE_IDS/);
  assert.match(source, /registerForAllDatabases/);
  assert.match(source, /database/);
});
