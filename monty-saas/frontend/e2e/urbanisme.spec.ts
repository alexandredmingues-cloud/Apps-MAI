import { expect, test } from "@playwright/test";

const ADDRESS = {
  label: "12 Rue de la Loge 34000 Montpellier",
  housenumber: "12",
  street: "Rue de la Loge",
  postcode: "34000",
  city: "Montpellier",
  department_code: "34",
  region_name: "Occitanie",
  country_code: "FR",
  latitude: 43.606,
  longitude: 3.883,
  ban_id: "34172_1234_00012",
  ban_type: "housenumber",
};

function parcelContext(overrides: Record<string, unknown> = {}) {
  return {
    available: true,
    has_data: true,
    partial: false,
    cached: false,
    location: { lat: 43.606, lon: 3.883 },
    municipality: { code_insee: "34172", name: "MONTPELLIER", has_local_urban_plan: true },
    parcel: {
      id: "34172000HL0374",
      section: "HL",
      number: "0374",
      commune: "Montpellier",
      code_insee: "34172",
      area_m2: 226,
    },
    parcel_status: "FOUND",
    zoning: [
      {
        label: "UA 1-1-1",
        description: "Tissu urbain de centralité de ville",
        type: "U",
        document_id: "243400017_PLUi_20260602",
        valid_from: "2025-07-16",
        regulation_reference: "243400017_reglement_20260602.pdf#page=63",
      },
    ],
    urbanism_status: "ZONED",
    prescriptions: [
      {
        label: "SMS",
        type_code: "17",
        subtype_code: "00",
        nature: null,
        document: "243400017_reglement_20260602.pdf#page=41",
        valid_from: "2025-07-16",
      },
    ],
    servitudes: [
      {
        type: "ac1",
        category: "Périmètre des abords",
        name: "AC1_Fontaine-des-Trois-Graces",
        geometry_mode: "Zone tampon",
        document: "AC1_19631205_act.pdf",
      },
    ],
    sources: [
      {
        name: "Cadastre (IGN APICarto PCI)",
        url: "https://apicarto.ign.fr/api/cadastre/parcelle",
        licence: "Licence Ouverte 2.0 (Etalab)",
        retrieved_at: "2026-12-12T23:40:00+00:00",
        status: "OK",
      },
      {
        name: "Zonage d'urbanisme (IGN GPU)",
        url: "https://apicarto.ign.fr/api/gpu/zone-urba",
        licence: "Licence Ouverte 2.0 (Etalab)",
        retrieved_at: "2026-12-12T23:40:00+00:00",
        status: "OK",
      },
    ],
    limits: [
      "Le cadastre IGN (PCI) couvre le territoire français.",
      "L'absence de zone ne signifie jamais que le terrain est constructible.",
    ],
    reason: null,
    ...overrides,
  };
}

async function mockIgn(
  page: import("@playwright/test").Page,
  context: Record<string, unknown>
) {
  await page.route("**/api/v1/marketplace/geo/autocomplete*", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ query: "12 rue de la loge", country_code: "FR", count: 1, suggestions: [ADDRESS] }),
    })
  );
  await page.route("**/api/v1/geo/parcel-context*", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(context) })
  );
}

test.describe("Cadastre & urbanisme (IGN)", () => {
  test("une adresse affiche la parcelle, le zonage, les servitudes et leur provenance", async ({ page }) => {
    await mockIgn(page, parcelContext());
    await page.goto("/urbanisme");

    await expect(page.getByRole("heading", { level: 1 })).toContainText("Vérifier une parcelle");
    await page.getByLabel("Adresse du terrain").fill("12 rue de la loge montpellier");
    await page.getByRole("button", { name: "Rechercher" }).click();

    await page.getByRole("button", { name: /12 Rue de la Loge/ }).click();

    await expect(page.getByText("34172000HL0374")).toBeVisible();
    await expect(page.getByText("226 m²")).toBeVisible();
    await expect(page.getByText("Zone UA 1-1-1")).toBeVisible();
    await expect(page.getByText("Tissu urbain de centralité de ville")).toBeVisible();
    await expect(page.getByText("Périmètre des abords")).toBeVisible();
    await expect(page.getByRole("cell", { name: "Licence Ouverte 2.0 (Etalab)" }).first()).toBeVisible();
    await expect(page.getByText("L'absence de zone ne signifie jamais que le terrain est constructible.")).toBeVisible();
    await expect(page.getByText("Données publiées trouvées", { exact: true })).toBeVisible();
  });

  test("une indisponibilité IGN est affichée sans inventer de parcelle", async ({ page }) => {
    await mockIgn(
      page,
      parcelContext({
        available: false,
        has_data: false,
        partial: false,
        municipality: null,
        parcel: null,
        parcel_status: "UNAVAILABLE",
        zoning: [],
        urbanism_status: "UNAVAILABLE",
        prescriptions: [],
        servitudes: [],
        sources: [],
        reason: "Services IGN indisponibles (cadastre et urbanisme). Aucune donnée n'est affichée.",
      })
    );
    await page.goto("/urbanisme");

    await page.getByLabel("Adresse du terrain").fill("12 rue de la loge montpellier");
    await page.getByRole("button", { name: "Rechercher" }).click();
    await page.getByRole("button", { name: /12 Rue de la Loge/ }).click();

    await expect(page.getByText("Services IGN indisponibles", { exact: true })).toBeVisible();
    await expect(page.getByText(/Aucune donnée n'est affichée/)).toBeVisible();
    await expect(page.getByText("34172000HL0374")).toHaveCount(0);
  });

  test("une réponse IGN vide n'est pas présentée comme des données publiées", async ({ page }) => {
    await mockIgn(
      page,
      parcelContext({
        available: true,
        has_data: false,
        municipality: null,
        parcel: null,
        parcel_status: "NOT_FOUND",
        zoning: [],
        urbanism_status: "NOT_COVERED",
        prescriptions: [],
        servitudes: [],
        sources: [],
        reason: null,
      })
    );
    await page.goto("/urbanisme");

    await page.getByLabel("Adresse du terrain").fill("12 rue de la loge montpellier");
    await page.getByRole("button", { name: "Rechercher" }).click();
    await page.getByRole("button", { name: /12 Rue de la Loge/ }).click();

    await expect(page.getByText("Aucune donnée publiée trouvée", { exact: true })).toBeVisible();
    await expect(page.getByText(/Les services IGN ont répondu, mais aucune entité publiée/)).toBeVisible();
    await expect(page.getByText("Données publiées trouvées", { exact: true })).toHaveCount(0);
    await expect(page.getByText("34172000HL0374")).toHaveCount(0);
  });

  test("un point sans parcelle est expliqué sans valeur inventée", async ({ page }) => {
    await mockIgn(
      page,
      parcelContext({
        parcel: null,
        parcel_status: "NOT_FOUND",
        zoning: [],
        urbanism_status: "NOT_COVERED",
        prescriptions: [],
        servitudes: [],
      })
    );
    await page.goto("/urbanisme");

    await page.getByLabel("Adresse du terrain").fill("12 rue de la loge montpellier");
    await page.getByRole("button", { name: "Rechercher" }).click();
    await page.getByRole("button", { name: /12 Rue de la Loge/ }).click();

    await expect(page.getByText(/Aucune parcelle cadastrale à ce point/)).toBeVisible();
    await expect(page.getByText(/Aucune zone publiée au GPU pour ce point/)).toBeVisible();
  });

  test("la page est accessible depuis la navigation publique", async ({ page }) => {
    await page.goto("/site");
    await page.getByRole("navigation").getByRole("link", { name: "Urbanisme", exact: true }).click();
    await expect(page).toHaveURL(/\/urbanisme$/);
  });
});
