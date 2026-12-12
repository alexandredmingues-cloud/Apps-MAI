import { expect, Page, test } from "@playwright/test";
import path from "node:path";
import { DEFAULT_PASSWORD, uniqueSuffix } from "./helpers";

async function captureEvidence(page: Page, name: string) {
  if (process.env.CAPTURE_EVIDENCE !== "1") return;
  await page.screenshot({ path: path.resolve(process.cwd(), "../docs/evidence", name), fullPage: true });
}

function contactForm(page: Page) {
  return page.locator("form").filter({ has: page.getByRole("button", { name: "Enregistrer le contact" }) });
}

async function registerAgency(page: Page, label: string) {
  const suffix = uniqueSuffix();
  const email = `ui.journey.${label.toLowerCase()}.${suffix}@monty-test.fr`;
  await page.goto("/");
  await page.getByRole("button", { name: "Créer une agence" }).click();
  await page.getByPlaceholder("Nom de l'agence").fill(`Agence Parcours ${label} ${suffix}`);
  await page.getByPlaceholder("Votre nom complet").fill(`Directeur ${label}`);
  await page.getByPlaceholder("E-mail professionnel").fill(email);
  await page.getByPlaceholder("Mot de passe (≥ 8 caractères)").fill(DEFAULT_PASSWORD);
  await page.getByRole("button", { name: /Créer mon espace Agence/ }).click();
  await expect(page.getByText("Session JWT active")).toBeVisible();
  return email;
}

async function openCrm(page: Page) {
  await page.getByRole("navigation").getByRole("button", { name: /^CRM/ }).click();
  await expect(page.getByRole("heading", { name: /Contacts, Notes Privées Isolées/ })).toBeVisible();
}

async function createBuyer(
  page: Page,
  name: string,
  email: string,
  sector: string,
  budgetMin: string,
  budgetMax: string,
) {
  await openCrm(page);
  await page.getByRole("button", { name: /Nouveau/ }).click();
  const form = contactForm(page);
  await form.getByPlaceholder("Nom complet").fill(name);
  await form.getByPlaceholder("Email").fill(email);
  await form.getByPlaceholder("Ville").fill(sector);
  await form.getByPlaceholder("Secteurs recherchés (séparés par des virgules)").fill(sector);
  await form.getByPlaceholder(/Types :/).fill("APPARTEMENT");
  await form.getByPlaceholder("Pièces min.").fill("3");
  await form.getByPlaceholder("Pièces max.").fill("5");
  await form.getByPlaceholder("Chambres min.").fill("2");
  await form.getByPlaceholder("Chambres max.").fill("4");
  await form.getByPlaceholder("Surface min. m²").fill("60");
  await form.getByPlaceholder("Surface max. m²").fill("90");
  await form.getByPlaceholder("Budget min. €").fill(budgetMin);
  await form.getByPlaceholder("Budget max. €").fill(budgetMax);
  await form.getByPlaceholder(/Critères indispensables/).fill("Terrasse, Parking");
  await form.getByRole("button", { name: "Enregistrer le contact" }).click();
  await expect(page.getByText(new RegExp(`Contact « ${name} » enregistré`))).toBeVisible();
}

async function createProperty(
  page: Page,
  title: string,
  sector: string,
  price: string,
  surface: string,
) {
  await page.getByRole("navigation").getByRole("button", { name: /^Biens/ }).click();
  await page.getByRole("button", { name: "Ajouter un bien / mandat" }).click();
  await page.getByPlaceholder("Titre (ex: T3 Terrasse Confluence)").fill(title);
  await page.getByPlaceholder("Secteur").fill(sector);
  await page.getByPlaceholder("Prix (€)").fill(price);
  await page.getByPlaceholder("Surface (m²)").fill(surface);
  await page.getByPlaceholder("Pièces totales").fill("4");
  await page.getByPlaceholder("Chambres").fill("3");
  await page.getByRole("button", { name: "Enregistrer ce bien" }).click();
  await expect(page.getByText(new RegExp(`Bien « ${title} » enregistré`))).toBeVisible();
}

test.describe("Parcours métier complets depuis l'interface", () => {
  test("bien, matching, visite, offre et notification persistés", async ({ page }) => {
    const suffix = uniqueSuffix();
    const buyerName = `Acquéreur Parcours ${suffix}`;
    const propertyTitle = `T3 Port Marianne ${suffix}`;
    await registerAgency(page, "Pipeline");

    await createProperty(page, propertyTitle, "Port Marianne", "320000", "72");

    await createBuyer(
      page,
      buyerName,
      `parcours.${suffix}@monty-test.fr`,
      "Port Marianne",
      "250000",
      "350000",
    );
    await expect(page.getByText(/Budget : 250.*350.*€/)).toBeVisible();
    await expect(page.getByText(/Chambres : 2 à 4/)).toBeVisible();

    await page.getByRole("navigation").getByRole("button", { name: /^Matching/ }).click();
    await expect(page.getByRole("heading", { name: /Moteur Matching Acquéreur/ })).toBeVisible();
    await page.getByLabel("Acquéreur CRM").selectOption({ index: 1 });
    await expect(page.getByText(new RegExp(`Secteurs : ${"Port Marianne"}`))).toBeVisible();
    await page.getByRole("button", { name: "Calculer compatibilité API" }).click();
    await expect(page.getByText(/Score de compatibilité : \d+ \/ 100/)).toBeVisible();
    await expect(page.getByText(/Critères validés/)).toBeVisible();
    await captureEvidence(page, "crm-matching.png");

    await page.getByRole("navigation").getByRole("button", { name: /^Visites/ }).click();
    await page.getByPlaceholder("Nom de l'acquéreur").fill(buyerName);
    await page.getByPlaceholder("Date / créneau (ex: Vendredi 14h)").fill("Vendredi 14h");
    await page.getByRole("button", { name: "Planifier visite sur ce bien" }).click();
    await expect(page.getByText(new RegExp(`Visite enregistrée pour ${buyerName}`))).toBeVisible();
    await page.reload();
    await page.getByRole("navigation").getByRole("button", { name: /^Visites/ }).click();
    await expect(page.getByText(`${propertyTitle} — ${buyerName}`)).toBeVisible();

    await page.getByRole("navigation").getByRole("button", { name: /^Transactions/ }).click();
    await page.getByRole("button", { name: /Nouvelle offre/ }).click();
    await page.getByPlaceholder("Acquéreur (ex: Claire Moreau)").fill(buyerName);
    await page.getByPlaceholder("Offre (€)").fill("330000");
    await page.getByRole("button", { name: "Enregistrer l'offre" }).click();
    await expect(page.getByText(/Transaction créée/)).toBeVisible();
    await expect(page.getByText(new RegExp(`Acquéreur : ${buyerName}`))).toBeVisible();
    await page.getByRole("button", { name: "COMPROMIS" }).click();
    await expect(page.getByRole("button", { name: "COMPROMIS" })).toHaveClass(/bg-emeraldDeep/);
    await page.reload();
    await page.getByRole("navigation").getByRole("button", { name: /^Transactions/ }).click();
    await expect(page.getByRole("button", { name: "COMPROMIS" })).toHaveClass(/bg-emeraldDeep/);
    await captureEvidence(page, "transactions-pipeline.png");

    await page.getByRole("navigation").getByRole("button", { name: /^Dashboard/ }).click();
    await page.reload();
    await expect(page.getByText(`Acquéreur compatible : ${buyerName}`)).toBeVisible();
    await captureEvidence(page, "dashboard-notifications.png");
  });

  test("recherche CRM : le contact est retrouvé et ses critères budget/secteur/pièces/chambres sont affichés", async ({ page }) => {
    const suffix = uniqueSuffix();
    const buyerName = `Acquéreur Critères ${suffix}`;
    await registerAgency(page, "Critères");
    await createBuyer(
      page,
      buyerName,
      `criteres.${suffix}@monty-test.fr`,
      "Croix d'Argent",
      "260000",
      "360000",
    );

    await page.getByPlaceholder("Rechercher nom, ville, e-mail...").fill(buyerName);
    await expect(page.getByRole("button", { name: new RegExp(buyerName) })).toBeVisible();
    await page.getByRole("button", { name: new RegExp(buyerName) }).click();
    await expect(page.getByText(/Budget : 260.*360.*€/)).toBeVisible();
    await expect(page.getByText(/Secteurs : Croix d'Argent/)).toBeVisible();
    await expect(page.getByText(/Pièces : 3 à 5/)).toBeVisible();
    await expect(page.getByText(/Chambres : 2 à 4/)).toBeVisible();
  });

  test("isolation inter-agences visible dans l'interface CRM", async ({ browser }) => {
    const suffix = uniqueSuffix();
    const contactName = `Contact Confidentiel ${suffix}`;
    const contextA = await browser.newContext();
    const contextB = await browser.newContext();
    try {
      const pageA = await contextA.newPage();
      await registerAgency(pageA, "IsoUI-A");
      await openCrm(pageA);
      await pageA.getByRole("button", { name: /Nouveau/ }).click();
      const formA = contactForm(pageA);
      await formA.getByPlaceholder("Nom complet").fill(contactName);
      await formA.getByPlaceholder("Email").fill(`confidentiel.${suffix}@monty-test.fr`);
      await formA.getByPlaceholder("Ville").fill("Lyon");
      await formA.getByRole("button", { name: "Enregistrer le contact" }).click();
      await expect(pageA.getByText(new RegExp(`Contact « ${contactName} » enregistré`))).toBeVisible();

      const pageB = await contextB.newPage();
      await registerAgency(pageB, "IsoUI-B");
      await openCrm(pageB);
      await expect(pageB.getByText(contactName, { exact: true })).toHaveCount(0);
      await expect(pageB.getByText(/Aucun contact enregistré pour cette agence/)).toBeVisible();
      await captureEvidence(pageB, "crm-isolation-agency-b.png");

      await pageA.reload();
      await openCrm(pageA);
      await expect(pageA.getByRole("button", { name: new RegExp(contactName) })).toBeVisible();
    } finally {
      await contextA.close();
      await contextB.close();
    }
  });
});
