import { test, expect, type Page, type Route } from "@playwright/test";

// A-18 : un jeton expiré en mémoire ne doit plus bloquer les endpoints publics
// (recherche RNIC). La reprise anonyme est limitée à ces endpoints ; les
// endpoints protégés gardent leur 401 sans retry.

const SESSION_KEY = "monty_saas_session_v2";

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "Authorization, Content-Type",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
};

const STALE_SESSION = JSON.stringify({
  access_token: "stale-expired-token",
  user_id: "usr-stale",
  agency_id: "agency-stale",
  role: "BUYER",
  permissions: [],
});

const ACCESS_STATUS_ANON = {
  role: "BUYER",
  free_tier_eligible: false,
  has_paid_pass: false,
  has_full_access: false,
  particulier_price_euro: 19,
  pricing_policy: "Gratuit pour les agences et vendeurs vérifiés ; payant pour les particuliers.",
};

const SEARCH_OK = {
  status: "live",
  source: "RNIC ANAH / data.gouv.fr",
  access_tier: "PAID_REQUIRED",
  unlock_price_euro: 19,
  count: 1,
  records: [
    {
      numero_immatriculation: "AA0-000-000",
      nom_usage: "Résidence Test Retry",
      adresse_reference: "1 rue de Test",
      code_postal: "69003",
      commune: "LYON",
      nombre_total_lots: 10,
      nombre_lots_habitation: 8,
      nombre_lots_stationnement: 2,
      periode_construction: "1970-1980",
      type_syndic: "Bénévole",
      syndic_en_exercice: "Oui",
      copro_en_difficulte: false,
      date_immatriculation: "2020-01-01",
      locked: false,
    },
  ],
};

function fulfillJson(route: Route, status: number, body: unknown): Promise<void> {
  return route.fulfill({
    status,
    headers: { ...CORS_HEADERS, "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

function preflight(route: Route): boolean {
  if (route.request().method() === "OPTIONS") {
    void route.fulfill({ status: 204, headers: CORS_HEADERS });
    return true;
  }
  return false;
}

async function seedStaleSession(page: Page): Promise<void> {
  await page.addInitScript(
    ([key, session]) => {
      window.sessionStorage.setItem(key, session);
    },
    [SESSION_KEY, STALE_SESSION]
  );
}

async function gotoCoproprietesWithInMemoryToken(page: Page): Promise<void> {
  // loadPersistedSession() sur / hydrate le jeton en mémoire ; getMe 200 le conserve.
  await page.goto("/");
  await page.locator('a[href="/site"]').first().click();
  await page.locator('a[href="/coproprietes"]').first().click();
  await expect(page).toHaveURL(/\/coproprietes$/);
}

async function searchRnic(page: Page): Promise<void> {
  await page.getByPlaceholder("Code postal (ex: 69003)").fill("69003");
  await page.getByRole("button", { name: "Rechercher RNIC" }).click();
}

test("jeton expiré + route publique RNIC : purge puis reprise anonyme unique", async ({ page }) => {
  const searchAuth: Array<string | null> = [];
  await seedStaleSession(page);

  await page.route("**/api/v1/auth/me", (route) => {
    if (preflight(route)) return;
    return fulfillJson(route, 200, {
      user_id: "usr-stale",
      agency_id: "agency-stale",
      role: "BUYER",
      permissions: [],
    });
  });
  await page.route("**/api/v1/rnic/access-status*", (route) => {
    if (preflight(route)) return;
    return fulfillJson(route, 200, ACCESS_STATUS_ANON);
  });
  await page.route("**/api/v1/rnic/search*", (route) => {
    if (preflight(route)) return;
    const auth = route.request().headers()["authorization"] ?? null;
    searchAuth.push(auth);
    if (auth) return fulfillJson(route, 401, { detail: "Invalid or expired token" });
    return fulfillJson(route, 200, SEARCH_OK);
  });

  await gotoCoproprietesWithInMemoryToken(page);
  await searchRnic(page);

  await expect(page.getByText("Résidence Test Retry")).toBeVisible();
  // Deux appels : avec le jeton (401) puis sans Authorization (200).
  expect(searchAuth).toHaveLength(2);
  expect(searchAuth[0]).not.toBeNull();
  expect(searchAuth[1]).toBeNull();
  // La session expirée a été purgée du stockage.
  const stored = await page.evaluate((key) => window.sessionStorage.getItem(key), SESSION_KEY);
  expect(stored).toBeNull();
});

test("route publique répondant 401 deux fois : une seule reprise, erreur visible", async ({ page }) => {
  const searchAuth: Array<string | null> = [];
  await seedStaleSession(page);

  await page.route("**/api/v1/auth/me", (route) => {
    if (preflight(route)) return;
    return fulfillJson(route, 200, {
      user_id: "usr-stale",
      agency_id: "agency-stale",
      role: "BUYER",
      permissions: [],
    });
  });
  await page.route("**/api/v1/rnic/access-status*", (route) => {
    if (preflight(route)) return;
    return fulfillJson(route, 200, ACCESS_STATUS_ANON);
  });
  await page.route("**/api/v1/rnic/search*", (route) => {
    if (preflight(route)) return;
    searchAuth.push(route.request().headers()["authorization"] ?? null);
    return fulfillJson(route, 401, { detail: "Invalid or expired token" });
  });

  await gotoCoproprietesWithInMemoryToken(page);
  await searchRnic(page);

  await expect(page.getByText(/API 401/)).toBeVisible();
  // Pas de boucle : exactement un appel authentifié puis un anonyme.
  expect(searchAuth).toHaveLength(2);
  expect(searchAuth[0]).not.toBeNull();
  expect(searchAuth[1]).toBeNull();
});

test("aucun jeton : un seul appel anonyme, aucune reprise", async ({ page }) => {
  const searchAuth: Array<string | null> = [];

  await page.route("**/api/v1/rnic/access-status*", (route) => {
    if (preflight(route)) return;
    return fulfillJson(route, 200, ACCESS_STATUS_ANON);
  });
  await page.route("**/api/v1/rnic/search*", (route) => {
    if (preflight(route)) return;
    searchAuth.push(route.request().headers()["authorization"] ?? null);
    return fulfillJson(route, 200, SEARCH_OK);
  });

  await page.goto("/coproprietes");
  await searchRnic(page);

  await expect(page.getByText("Résidence Test Retry")).toBeVisible();
  expect(searchAuth).toHaveLength(1);
  expect(searchAuth[0]).toBeNull();
});

test("endpoint protégé : un 401 n'est jamais rejoué en anonyme", async ({ page }) => {
  const meAuth: Array<string | null> = [];
  await seedStaleSession(page);

  await page.route("**/api/v1/auth/me", (route) => {
    if (preflight(route)) return;
    meAuth.push(route.request().headers()["authorization"] ?? null);
    return fulfillJson(route, 401, { detail: "Invalid or expired token" });
  });

  const meRequest = page.waitForRequest("**/api/v1/auth/me");
  await page.goto("/");
  await meRequest;
  // Laisse le temps à une éventuelle seconde requête de se produire.
  await page.waitForTimeout(750);

  expect(meAuth).toHaveLength(1);
  expect(meAuth[0]).not.toBeNull();
});

const FRESH_SESSION = {
  access_token: "fresh-valid-token",
  user_id: "usr-fresh",
  agency_id: "agency-fresh",
  role: "AGENT",
  permissions: ["crm.read"],
};

test("401 tardif d'un ancien jeton : la session plus récente n'est pas purgée", async ({ page }) => {
  const searchAuth: Array<string | null> = [];
  let releaseStale401: () => void = () => {};
  const stale401Held = new Promise<void>((resolve) => {
    releaseStale401 = resolve;
  });
  let staleRequestSent: () => void = () => {};
  const staleRequestSeen = new Promise<void>((resolve) => {
    staleRequestSent = resolve;
  });

  await seedStaleSession(page);

  await page.route("**/api/v1/auth/me", (route) => {
    if (preflight(route)) return;
    return fulfillJson(route, 200, {
      user_id: "usr-stale",
      agency_id: "agency-stale",
      role: "BUYER",
      permissions: [],
    });
  });
  await page.route("**/api/v1/auth/login", (route) => {
    if (preflight(route)) return;
    return fulfillJson(route, 200, FRESH_SESSION);
  });
  await page.route("**/api/v1/rnic/access-status*", (route) => {
    if (preflight(route)) return;
    return fulfillJson(route, 200, ACCESS_STATUS_ANON);
  });
  await page.route("**/api/v1/rnic/search*", async (route) => {
    if (preflight(route)) return;
    const auth = route.request().headers()["authorization"] ?? null;
    searchAuth.push(auth);
    if (auth) {
      // Retient le 401 du jeton périmé jusqu'à ce qu'une session plus récente existe.
      staleRequestSent();
      await stale401Held;
      return fulfillJson(route, 401, { detail: "Invalid or expired token" });
    }
    return fulfillJson(route, 200, SEARCH_OK);
  });

  await gotoCoproprietesWithInMemoryToken(page);
  await searchRnic(page);
  await staleRequestSeen;

  // Session plus récente établie pendant que le 401 du jeton périmé est en vol.
  await page.locator('a[href="/"]').first().click();
  await page.getByPlaceholder("E-mail professionnel").fill("agent@agence.fr");
  await page.getByPlaceholder("Mot de passe (≥ 8 caractères)").fill("motdepasse123");
  await page.getByRole("button", { name: "Se connecter" }).click();
  await expect
    .poll(() => page.evaluate((key) => window.sessionStorage.getItem(key), SESSION_KEY))
    .toContain("fresh-valid-token");

  releaseStale401();
  await page.waitForTimeout(750);

  // Le 401 tardif rejoue en anonyme mais ne détruit pas la session récente.
  expect(searchAuth).toHaveLength(2);
  expect(searchAuth[1]).toBeNull();
  const stored = await page.evaluate((key) => window.sessionStorage.getItem(key), SESSION_KEY);
  expect(stored).toContain("fresh-valid-token");
});
