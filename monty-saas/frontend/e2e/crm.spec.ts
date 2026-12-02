import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

const API_BASE = (process.env.PLAYWRIGHT_API_BASE_URL ?? "http://127.0.0.1:18000").replace(/\/+$/, "");
const PASSWORD = "MontySecurePassword2026!";
const SESSION_KEY = "monty_saas_session_v2";

function uniqueSuffix(): string {
  return `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
}

async function registerAgencyViaUi(page: Page, suffix: string): Promise<string> {
  const email = `e2e.director.${suffix}@example.test`;
  await page.goto("/");
  await page.getByRole("button", { name: "Créer une agence" }).click();
  await page.getByPlaceholder("Nom de l'agence").fill(`Agence E2E ${suffix}`);
  await page.getByPlaceholder("Votre nom complet").fill("Directeur E2E");
  await page.getByPlaceholder("E-mail professionnel").fill(email);
  await page.getByPlaceholder("Mot de passe (≥ 8 caractères)").fill(PASSWORD);
  await page.getByRole("button", { name: "Créer mon espace Agence (Directeur)" }).click();
  await expect(page.getByText("Session JWT active")).toBeVisible();
  return email;
}

async function loginViaUi(page: Page, email: string): Promise<void> {
  await page.getByRole("button", { name: "Connexion", exact: true }).click();
  await page.getByPlaceholder("E-mail professionnel").fill(email);
  await page.getByPlaceholder("Mot de passe (≥ 8 caractères)").fill(PASSWORD);
  await page.getByRole("button", { name: "Se connecter" }).click();
  await expect(page.getByText("Session JWT active")).toBeVisible();
}

async function logoutViaUi(page: Page): Promise<void> {
  await page.locator("aside").getByRole("button", { name: /^Dashboard/ }).click();
  await page.getByRole("button", { name: "Déconnexion" }).click();
  await expect(page.getByText("Déconnecté")).toBeVisible();
}

async function goToCrm(page: Page): Promise<void> {
  await page.locator("aside").getByRole("button", { name: /^CRM/ }).click();
  await expect(page.getByText("Contacts & Notes Privées")).toBeVisible();
}

async function createBuyerViaUi(page: Page, suffix: string): Promise<string> {
  const name = `Acheteur E2E ${suffix}`;
  await page.getByRole("button", { name: "Nouveau" }).click();
  const form = page.locator("form").filter({ hasText: "Nouveau contact multi-pays" });
  await form.getByPlaceholder("Nom complet").fill(name);
  await form.getByPlaceholder("Email").fill(`acheteur.${suffix}@example.test`);
  await form.getByPlaceholder("Ville", { exact: true }).fill("Lyon");
  await form.getByPlaceholder("Budget €").fill("450000");
  await form.getByPlaceholder("Secteurs recherchés (séparés par des virgules)").fill("Lyon 6e, Villeurbanne");
  await form.getByPlaceholder("Critères indispensables (terrasse, parking, tram...)").fill("parking, terrasse");
  await form.getByRole("button", { name: "Enregistrer le contact" }).click();
  await expect(page.getByText(`Contact « ${name} » enregistré en base via API FastAPI.`)).toBeVisible();
  return name;
}

async function createSellerViaUi(page: Page, suffix: string): Promise<string> {
  const name = `Vendeur E2E ${suffix}`;
  await page.getByRole("button", { name: "Nouveau" }).click();
  const form = page.locator("form").filter({ hasText: "Nouveau contact multi-pays" });
  await form.getByPlaceholder("Nom complet").fill(name);
  await form.getByPlaceholder("Email").fill(`vendeur.${suffix}@example.test`);
  await form.getByPlaceholder("Ville", { exact: true }).fill("Villeurbanne");
  await form.getByPlaceholder("Budget €").fill("620000");
  await form.locator("select").first().selectOption("SELLER");
  await form.getByPlaceholder("Secteur / quartier").fill("Gratte-Ciel");
  await form.getByPlaceholder("Nombre de pièces").fill("4");
  await form.getByPlaceholder("Surface m²").fill("92");
  await form.getByPlaceholder("Prix souhaité €").fill("620000");
  await form.getByPlaceholder("Adresse du bien").fill("12 rue de la République");
  await form.getByPlaceholder("État / particularités").fill("Rénové 2024");
  await form.getByRole("button", { name: "Enregistrer le contact" }).click();
  await expect(page.getByText(`Contact « ${name} » enregistré en base via API FastAPI.`)).toBeVisible();
  return name;
}

async function registerAgencyViaApi(request: APIRequestContext, suffix: string): Promise<string> {
  const response = await request.post(`${API_BASE}/api/v1/auth/register`, {
    data: {
      agency_name: `Agence API ${suffix}`,
      email: `e2e.api.${suffix}@example.test`,
      password: PASSWORD,
      display_name: "Directeur API E2E",
      city: "Lyon",
    },
  });
  expect(response.ok()).toBeTruthy();
  const session = (await response.json()) as { access_token: string };
  return session.access_token;
}

async function createContactViaApi(
  request: APIRequestContext,
  token: string,
  payload: Record<string, unknown>,
): Promise<void> {
  const response = await request.post(`${API_BASE}/api/v1/crm/contacts`, {
    headers: { Authorization: `Bearer ${token}` },
    data: payload,
  });
  expect(response.ok()).toBeTruthy();
}

test("acquéreur et vendeur : création, critères, session, rechargement et erreurs API", async ({
  page,
}, testInfo) => {
  const suffix = uniqueSuffix();
  await registerAgencyViaUi(page, suffix);
  await goToCrm(page);

  const buyerName = await createBuyerViaUi(page, suffix);
  await page.getByRole("button", { name: "Modifier les critères" }).click();
  await page.getByLabel("Critères indispensables").fill("parking, terrasse, ascenseur");
  await page.getByLabel("Budget maximum (€)").fill("520000");
  await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
  await expect(page.getByText("Critères immobiliers mis à jour et enregistrés.")).toBeVisible();
  await expect(page.getByText(/Indispensables : parking, terrasse, ascenseur/)).toBeVisible();

  await page.reload();
  await page.waitForLoadState("networkidle");
  await goToCrm(page);
  await expect(page.getByText(buyerName, { exact: true }).first()).toBeVisible();

  await logoutViaUi(page);
  await loginViaUi(page, `e2e.director.${suffix}@example.test`);
  await goToCrm(page);
  await expect(page.getByText(buyerName, { exact: true }).first()).toBeVisible();

  const sellerName = await createSellerViaUi(page, suffix);
  await page.getByRole("button", { name: "Modifier les critères" }).click();
  await page.getByLabel("Prix souhaité (€)").fill("595000");
  await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
  await expect(page.getByText(/Prix souhaité : 595.000 €/)).toBeVisible();
  await expect(page.getByText(sellerName, { exact: true }).first()).toBeVisible();
  await page.screenshot({ path: testInfo.outputPath("crm-buyer-seller.png"), fullPage: true });

  const contactsPattern = "**/api/v1/crm/contacts*";
  await page.route(contactsPattern, async (route) => {
    await route.fulfill({
      status: 503,
      contentType: "application/json",
      body: JSON.stringify({ detail: "Maintenance CRM simulée" }),
    });
  });
  await page.reload();
  await page.waitForLoadState("networkidle");
  await goToCrm(page);
  await expect(page.getByText(/Session JWT non connectée ou API indisponible/)).toBeVisible();
  await page.unroute(contactsPattern);

  await page.evaluate((key) => {
    const raw = window.sessionStorage.getItem(key);
    if (!raw) throw new Error("Session absente");
    const session = JSON.parse(raw) as { access_token?: string };
    session.access_token = "jeton-invalide-e2e";
    window.sessionStorage.setItem(key, JSON.stringify(session));
  }, SESSION_KEY);
  await page.reload();
  await page.waitForLoadState("networkidle");
  await expect(page.getByText("Déconnecté")).toBeVisible();
});

test("isolation multi-agence : les contacts d'une agence ne sont pas visibles dans une autre", async ({
  page,
  request,
}, testInfo) => {
  const suffix = uniqueSuffix();
  const agencyAToken = await registerAgencyViaApi(request, `a-${suffix}`);
  const agencyBToken = await registerAgencyViaApi(request, `b-${suffix}`);
  const contactA = `Contact A ${suffix}`;
  const contactB = `Contact B ${suffix}`;
  await createContactViaApi(request, agencyAToken, {
    full_name: contactA,
    email: `contact.a.${suffix}@example.test`,
    role: "BUYER",
    city: "Lyon",
    budget_euro: 300000,
  });
  await createContactViaApi(request, agencyBToken, {
    full_name: contactB,
    email: `contact.b.${suffix}@example.test`,
    role: "SELLER",
    city: "Paris",
    budget_euro: 800000,
  });

  await page.goto("/");
  await loginViaUi(page, `e2e.api.a-${suffix}@example.test`);
  await goToCrm(page);
  await expect(page.getByText(contactA, { exact: true }).first()).toBeVisible();
  await expect(page.getByText(contactB, { exact: true })).toHaveCount(0);

  await logoutViaUi(page);
  await loginViaUi(page, `e2e.api.b-${suffix}@example.test`);
  await goToCrm(page);
  await expect(page.getByText(contactB, { exact: true }).first()).toBeVisible();
  await expect(page.getByText(contactA, { exact: true })).toHaveCount(0);
  await page.screenshot({ path: testInfo.outputPath("crm-cross-agency.png"), fullPage: true });
});
