import { expect, test } from "@playwright/test";
import path from "node:path";
import { DEFAULT_PASSWORD, uniqueSuffix } from "./helpers";

async function captureEvidence(page: import("@playwright/test").Page, name: string) {
  if (process.env.CAPTURE_EVIDENCE !== "1") return;
  await page.screenshot({ path: path.resolve(process.cwd(), "../docs/evidence", name), fullPage: true });
}

test.describe("Site public", () => {
  test("les pages publiques principales sont accessibles et navigables", async ({ page }) => {
    await page.goto("/site");
    await expect(page.getByRole("heading", { level: 1 })).toContainText("L'immobilier clair");

    const nav = page.getByRole("navigation");
    await nav.getByRole("link", { name: "Annonces", exact: true }).click();
    await expect(page).toHaveURL(/\/annonces$/);
    await expect(page.getByRole("heading", { name: /Recherche par temps de trajet/ })).toBeVisible();

    await nav.getByRole("link", { name: "Simulateurs", exact: true }).click();
    await expect(page).toHaveURL(/\/simulateurs$/);
    await expect(page.getByText("Simulateur de mensualités, assurance & reste à vivre")).toBeVisible();

    await nav.getByRole("link", { name: "Actualités", exact: true }).click();
    await expect(page).toHaveURL(/\/actualites$/);
    await expect(page.getByRole("link", { name: /Source :/ }).first()).toBeVisible();

    await page.getByRole("link", { name: "Mon Espace", exact: true }).first().click();
    await expect(page).toHaveURL(/\/mon-compte$/);

    await page.goto("/pro");
    await expect(page).toHaveURL(/\/pro\/actualites$/);
  });

  test("la recherche d'annonces affiche le catalogue de démonstration signalé", async ({ page }) => {
    await page.goto("/annonces");
    await expect(page.getByText("Annonces de démonstration affichées")).toBeVisible();
    await expect(page.getByRole("button", { name: "Visiter" }).first()).toBeVisible();
    await expect(page.getByRole("button", { name: "Comparer" }).first()).toBeVisible();
  });

  test("un particulier transfère réellement une pièce dans son coffre documentaire", async ({ page }) => {
    const suffix = uniqueSuffix();
    await page.goto("/mon-compte");
    await page.getByRole("button", { name: "Créer un compte", exact: true }).click();
    await page.getByPlaceholder("Nom complet").fill(`Client Portail ${suffix}`);
    await page.getByPlaceholder("Votre e-mail").fill(`portail.${suffix}@monty-test.fr`);
    await page.getByPlaceholder("Mot de passe (≥ 8 caractères)").fill(DEFAULT_PASSWORD);
    await page.getByRole("button", { name: "Créer mon compte", exact: true }).click();
    await expect(page.getByText(/Connecté en tant que/)).toBeVisible();

    await page.getByRole("button", { name: /Coffre Documentaire/ }).click();
    await page.getByPlaceholder("Intitulé (ex: Accord de principe bancaire)").fill("Accord de principe");
    await page.locator('input[type="file"]').setInputFiles({
      name: "accord.pdf",
      mimeType: "application/pdf",
      buffer: Buffer.from("%PDF-1.4\n% test portail\n"),
    });
    await page.getByRole("button", { name: "Ajouter au coffre" }).click();

    await expect(page.getByText(/et fichier transférés dans votre coffre/)).toBeVisible();
    await expect(page.getByText("Accord de principe", { exact: true })).toBeVisible();
    await expect(page.getByText(/accord\.pdf/)).toBeVisible();
    await captureEvidence(page, "portal-document-vault.png");

    await page.reload();
    await page.getByRole("button", { name: /Coffre Documentaire/ }).click();
    await expect(page.getByText("Accord de principe", { exact: true })).toBeVisible();
    await expect(page.getByText(/accord\.pdf/)).toBeVisible();
  });
});
