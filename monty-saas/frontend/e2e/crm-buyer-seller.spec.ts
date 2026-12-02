import { expect, Page, test } from "@playwright/test";
import { DEFAULT_PASSWORD, uniqueSuffix } from "./helpers";

function contactForm(page: Page) {
  return page.locator("form").filter({ has: page.getByRole("button", { name: "Enregistrer le contact" }) });
}

async function registerAgency(page: Page, label: string) {
  const suffix = uniqueSuffix();
  const email = `ui.${label.toLowerCase()}.${suffix}@monty-test.fr`;
  await page.goto("/pro");
  await page.getByRole("button", { name: "Créer une agence" }).click();
  await page.getByPlaceholder("Nom de l'agence").fill(`Agence UI ${label} ${suffix}`);
  await page.getByPlaceholder("Votre nom complet").fill(`Directeur ${label}`);
  await page.getByPlaceholder("E-mail professionnel").fill(email);
  await page.getByPlaceholder("Mot de passe (≥ 8 caractères)").fill(DEFAULT_PASSWORD);
  await page.getByRole("button", { name: /Créer mon espace Agence/ }).click();
  await expect(page.getByText("Session JWT active")).toBeVisible();
  return email;
}

async function openCrm(page: Page) {
  await page.getByRole("button", { name: /^CRM/ }).click();
  await expect(page.getByRole("heading", { name: /Contacts, Notes Privées Isolées/ })).toBeVisible();
}

async function selectContact(page: Page, fullName: string) {
  await page.getByRole("button", { name: new RegExp(fullName) }).click();
}

test.describe("CRM acquéreur et vendeur", () => {
  test("persistance acquéreur après rechargement, déconnexion et modification", async ({ page }) => {
    const suffix = uniqueSuffix();
    const buyerName = `Acquéreur Navigateur ${suffix}`;
    const email = await registerAgency(page, "Buyer");

    await openCrm(page);
    await page.getByRole("button", { name: /Nouveau/ }).click();
    const form = contactForm(page);

    await form.getByPlaceholder("Nom complet").fill(buyerName);
    await form.getByPlaceholder("Email").fill(`buyer.${suffix}@monty-test.fr`);
    await form.getByPlaceholder("Ville").fill("Montpellier");
    await form.getByPlaceholder("Secteurs recherchés (séparés par des virgules)").fill("Montpellier, Croix d'Argent");
    await form.getByPlaceholder(/Types :/).fill("APPARTEMENT");
    await form.getByPlaceholder("Pièces min.").fill("3");
    await form.getByPlaceholder("Pièces max.").fill("5");
    await form.getByPlaceholder("Chambres min.").fill("2");
    await form.getByPlaceholder("Chambres max.").fill("4");
    await form.getByPlaceholder("Surface min. m²").fill("60");
    await form.getByPlaceholder("Surface max. m²").fill("90");
    await form.getByPlaceholder("Budget min. €").fill("250000");
    await form.getByPlaceholder("Budget max. €").fill("350000");
    await form.getByPlaceholder(/Critères indispensables/).fill("Terrasse, Parking");
    await form.getByPlaceholder(/Critères secondaires/).fill("Calme");

    // Un seul champ de budget maximum pour un acquéreur : le budget historique est dérivé.
    await expect(form.getByPlaceholder("Budget €")).toHaveCount(0);

    await form.getByRole("button", { name: "Enregistrer le contact" }).click();
    await expect(page.getByText(new RegExp(`Contact « ${buyerName} » enregistré`))).toBeVisible();
    await expect(page.getByText(/Budget : 250.*350.*€/)).toBeVisible();
    await expect(page.getByText(/Indispensables : Terrasse, Parking/)).toBeVisible();

    // Rechargement complet de la page : les critères doivent venir de PostgreSQL, pas de l'état React.
    await page.reload();
    await openCrm(page);
    await selectContact(page, buyerName);
    await expect(page.getByText(/Budget : 250.*350.*€/)).toBeVisible();
    await expect(page.getByText(/Chambres : 2 à 4/)).toBeVisible();

    // Modification persistée.
    await page.getByRole("button", { name: "Modifier les critères" }).click();
    await page.getByLabel("Budget minimum (€)").fill("260000");
    await page.getByLabel("Budget maximum (€)").fill("375000");
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await expect(page.getByText("Critères immobiliers mis à jour et enregistrés.")).toBeVisible();
    await expect(page.getByText(/Budget : 260.*375.*€/)).toBeVisible();

    // Déconnexion puis reconnexion réelle.
    await page.getByRole("button", { name: /^Dashboard/ }).click();
    await page.getByRole("button", { name: "Déconnexion" }).click();
    await expect(page.getByText("Déconnecté")).toBeVisible();
    await page.getByRole("button", { name: "Connexion", exact: true }).click();
    await page.getByPlaceholder("E-mail professionnel").fill(email);
    await page.getByPlaceholder("Mot de passe (≥ 8 caractères)").fill(DEFAULT_PASSWORD);
    await page.getByRole("button", { name: "Se connecter" }).click();
    await expect(page.getByText("Session JWT active")).toBeVisible();

    await openCrm(page);
    await selectContact(page, buyerName);
    await expect(page.getByText(/Budget : 260.*375.*€/)).toBeVisible();
    await expect(page.getByText(/Indispensables : Terrasse, Parking/)).toBeVisible();
  });

  test("création vendeur avec caractéristiques du bien persistées", async ({ page }) => {
    const suffix = uniqueSuffix();
    const sellerName = `Vendeur Navigateur ${suffix}`;
    await registerAgency(page, "Seller");

    await openCrm(page);
    await page.getByRole("button", { name: /Nouveau/ }).click();
    const form = contactForm(page);
    await form.getByPlaceholder("Nom complet").fill(sellerName);
    await form.getByPlaceholder("Email").fill(`seller.${suffix}@monty-test.fr`);
    await form.getByPlaceholder("Ville").fill("Lyon");
    await form.locator("select").first().selectOption("SELLER");

    await form.getByPlaceholder("Secteur / quartier").fill("Croix d'Argent");
    await form.locator("select").nth(2).selectOption("MAISON");
    await form.getByPlaceholder("Nombre de pièces").fill("5");
    await form.getByPlaceholder("Surface m²").fill("120");
    await form.getByPlaceholder("Prix souhaité €").fill("420000");
    await form.getByPlaceholder("Adresse du bien").fill("12 rue du Test");
    await form.locator("select").nth(3).selectOption("EXCLUSIF");
    await form.getByPlaceholder("État / particularités").fill("Rénové en 2024");

    await form.getByRole("button", { name: "Enregistrer le contact" }).click();
    await expect(page.getByText(new RegExp(`Contact « ${sellerName} » enregistré`))).toBeVisible();
    await expect(page.getByText(/Mandat : EXCLUSIF/)).toBeVisible();
    await expect(page.getByText(/État : Rénové en 2024/)).toBeVisible();

    await page.reload();
    await openCrm(page);
    await selectContact(page, sellerName);
    await expect(page.getByText(/Prix souhaité : 420.*€/)).toBeVisible();
    await expect(page.getByText(/Mandat : EXCLUSIF/)).toBeVisible();

    await page.getByRole("button", { name: "Modifier les critères" }).click();
    await page.getByLabel("Prix souhaité (€)").fill("395000");
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await expect(page.getByText(/Prix souhaité : 395.*€/)).toBeVisible();

    await page.reload();
    await openCrm(page);
    await selectContact(page, sellerName);
    await expect(page.getByText(/Prix souhaité : 395.*€/)).toBeVisible();
  });

  test("validation UI et contrôle d'accès du module CRM", async ({ page }) => {
    await page.goto("/pro");
    await page.getByRole("button", { name: /^CRM/ }).click();
    await expect(page.getByText(/Session Monty Pro requise/)).toBeVisible();

    await registerAgency(page, "Validation");
    await openCrm(page);
    await page.getByRole("button", { name: /Nouveau/ }).click();
    const form = contactForm(page);
    await form.getByPlaceholder("Nom complet").fill("Acquéreur Budget Incohérent");
    await form.getByPlaceholder("Budget min. €").fill("400000");
    await form.getByPlaceholder("Budget max. €").fill("300000");
    await form.getByRole("button", { name: "Enregistrer le contact" }).click();

    await expect(page.getByText("Le budget minimum ne peut pas dépasser le budget maximum.")).toBeVisible();
    await expect(page.getByText(/Contact « Acquéreur Budget Incohérent » enregistré/)).toHaveCount(0);
  });

  test("erreur API 503 et jeton invalide : pas de faux succès, session nettoyée", async ({ page }) => {
    const suffix = uniqueSuffix();
    const contactName = `Contact Erreur ${suffix}`;
    await registerAgency(page, "Errors");
    await openCrm(page);

    await page.getByRole("button", { name: /Nouveau/ }).click();
    const form = contactForm(page);
    await form.getByPlaceholder("Nom complet").fill(contactName);
    await form.getByPlaceholder("Email").fill(`erreur.${suffix}@monty-test.fr`);
    await form.getByPlaceholder("Ville").fill("Lyon");
    await form.getByRole("button", { name: "Enregistrer le contact" }).click();
    await expect(page.getByText(new RegExp(`Contact « ${contactName} » enregistré`))).toBeVisible();

    const contactsPattern = "**/api/v1/crm/contacts*";
    await page.route(contactsPattern, async (route) => {
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Maintenance CRM simulée" }),
      });
    });
    await page.reload();
    await openCrm(page);
    await expect(page.getByText(/Session JWT non connectée ou API indisponible/)).toBeVisible();
    await expect(page.getByText(contactName, { exact: true })).toHaveCount(0);
    await page.unroute(contactsPattern);

    await page.evaluate(() => {
      const key = "monty_saas_session_v2";
      const raw = window.sessionStorage.getItem(key);
      if (!raw) throw new Error("Session absente");
      const session = JSON.parse(raw) as { access_token?: string };
      session.access_token = "jeton-invalide-e2e";
      window.sessionStorage.setItem(key, JSON.stringify(session));
    });
    await page.reload();
    await expect(page.getByText("Déconnecté")).toBeVisible();
    await expect(page.getByText("Session JWT active")).toHaveCount(0);
  });
});
