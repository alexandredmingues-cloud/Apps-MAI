import { expect, test } from "@playwright/test";
import { DEFAULT_PASSWORD, uniqueSuffix } from "./helpers";

test.describe("MON-AGENT bêta — véracité des confirmations", () => {
  test("un échec de transmission du concierge n'affiche jamais une fausse confirmation", async ({ page }) => {
    await page.route("**/api/v1/marketplace/public-leads", (route) =>
      route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Service indisponible" }),
      })
    );

    await page.goto("/annonces");
    const conciergeForm = page
      .locator("form")
      .filter({ has: page.getByRole("button", { name: /Lancer ma recherche guidée/ }) });

    await conciergeForm.getByLabel("Ville / Axe trajet cible").fill("Lyon");
    await conciergeForm.getByLabel("Budget maximal (€)").fill("350000");
    await conciergeForm.getByPlaceholder("nom@exemple.fr").fill(`concierge.${uniqueSuffix()}@monty-test.fr`);
    await conciergeForm.getByRole("checkbox").check();
    await conciergeForm.getByRole("button", { name: /Lancer ma recherche guidée/ }).click();

    await expect(page.getByText(/La demande n'a pas pu être enregistrée/)).toBeVisible();
    await expect(page.getByText(/Demande enregistrée dans la file de traitement MON-AGENT/)).toHaveCount(0);
  });

  test("une demande de visite sur une annonce non routée reste honnêtement dans la file MON-AGENT", async ({ page }) => {
    await page.route("**/api/v1/marketplace/public-leads", (route) =>
      route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          id: "lead-e2e-neutral",
          agency_id: null,
          crm_contact_id: null,
          lead_kind: "VISIT_REQUEST",
        }),
      })
    );

    await page.goto("/annonces");
    await page.getByRole("button", { name: "Visiter" }).first().click();

    const visitForm = page
      .locator("form")
      .filter({ has: page.getByRole("button", { name: "Confirmer la demande" }) });
    await visitForm.getByPlaceholder("Votre nom complet").fill("Particulier E2E");
    await visitForm.getByPlaceholder("Votre e-mail *").fill(`visite.${uniqueSuffix()}@monty-test.fr`);
    await visitForm.getByRole("checkbox").check();
    await visitForm.getByRole("button", { name: "Confirmer la demande" }).click();

    await expect(page.getByText(/file de traitement MON-AGENT/)).toBeVisible();
    await expect(page.getByText(/agence en charge de/)).toHaveCount(0);
  });

  test("un particulier peut créer son compte, se déconnecter et se reconnecter", async ({ page }) => {
    const email = `client.${uniqueSuffix()}@monty-test.fr`;

    await page.goto("/mon-compte");
    await page.getByRole("button", { name: "Créer un compte" }).click();
    await page.getByPlaceholder("Nom complet").fill("Particulier Bêta");
    await page.getByPlaceholder("Votre e-mail").fill(email);
    await page.getByPlaceholder("Mot de passe (≥ 8 caractères)").fill(DEFAULT_PASSWORD);
    await page.getByRole("button", { name: "Créer mon compte" }).click();

    await expect(page.getByText(/Connecté en tant que/)).toBeVisible();
    await expect(page.getByText(/Impossible de charger votre espace/)).toHaveCount(0);

    await page.getByRole("button", { name: "Déconnexion" }).click();
    await expect(page.getByText("Vous êtes déconnecté.")).toBeVisible();

    await page.getByRole("button", { name: "Connexion", exact: true }).click();
    await page.getByPlaceholder("Votre e-mail").fill(email);
    await page.getByPlaceholder("Mot de passe (≥ 8 caractères)").fill(DEFAULT_PASSWORD);
    await page.getByRole("button", { name: "Me connecter" }).click();
    await expect(page.getByText(/Connecté en tant que/)).toBeVisible();
  });
});
