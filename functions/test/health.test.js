"use strict";

const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

test("functions entrypoint exports health handler", () => {
  const indexPath = path.join(__dirname, "..", "index.js");
  const source = fs.readFileSync(indexPath, "utf8");
  assert.match(source, /exports\.health\s*=/);
  assert.match(source, /status:\s*"ok"/);
  assert.doesNotMatch(source, /STRIPE_SECRET|sk_live|webhook_secret\s*=\s*['\"]whsec_/);
});

test("package engines pin Node 20", () => {
  const pkg = JSON.parse(
    fs.readFileSync(path.join(__dirname, "..", "package.json"), "utf8")
  );
  assert.equal(pkg.engines.node, "20");
  assert.ok(pkg.dependencies["firebase-functions"]);
  assert.ok(pkg.dependencies["firebase-admin"]);
});
