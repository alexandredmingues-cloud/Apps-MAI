import { expect, test } from "@playwright/test";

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
  });

  test("la recherche d'annonces affiche le catalogue de démonstration signalé", async ({ page }) => {
    await page.goto("/annonces");
    await expect(page.getByText("Annonces de démonstration affichées")).toBeVisible();
    await expect(page.getByRole("button", { name: "Visiter" }).first()).toBeVisible();
    await expect(page.getByRole("button", { name: "Comparer" }).first()).toBeVisible();
  });
});
