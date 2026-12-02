import { expect, test } from "@playwright/test";
import { API_BASE, authHeaders, registerAgencyViaApi, uniqueSuffix } from "./helpers";

test.describe("Isolation inter-agences via l'API réelle", () => {
  test("une agence ne peut ni lire, ni modifier, ni annoter les contacts d'une autre", async ({ request }) => {
    const agencyA = await registerAgencyViaApi(request, "Alpha");
    const agencyB = await registerAgencyViaApi(request, "Beta");
    const suffix = uniqueSuffix();

    const created = await request.post(`${API_BASE}/api/v1/crm/contacts`, {
      headers: authHeaders(agencyA.access_token),
      data: {
        full_name: `Acquéreur Isolation ${suffix}`,
        email: `isolation.${suffix}@monty-test.fr`,
        role: "BUYER",
        city: "Lyon",
        budget_euro: 320000,
        search_criteria: {
          sectors: ["Lyon 3e"],
          property_types: ["APPARTEMENT"],
          min_budget_euro: 240000,
          max_budget_euro: 320000,
          min_bedrooms: 2,
          max_bedrooms: 4,
        },
      },
    });
    expect(created.status(), await created.text()).toBe(201);
    const contact = await created.json();
    expect(contact.budget_euro).toBe(320000);
    expect(contact.search_criteria.max_budget_euro).toBe(320000);

    const listB = await request.get(`${API_BASE}/api/v1/crm/contacts`, {
      headers: authHeaders(agencyB.access_token),
    });
    expect(listB.status()).toBe(200);
    expect((await listB.json()).count).toBe(0);

    const patchB = await request.patch(
      `${API_BASE}/api/v1/crm/contacts/${contact.id}/search-criteria`,
      {
        headers: authHeaders(agencyB.access_token),
        data: { search_criteria: { sectors: ["Paris"] } },
      },
    );
    expect(patchB.status()).toBe(403);

    const noteWriteB = await request.post(
      `${API_BASE}/api/v1/crm/contacts/${contact.id}/private-notes`,
      {
        headers: authHeaders(agencyB.access_token),
        data: { content: "Tentative inter-agences" },
      },
    );
    expect(noteWriteB.status()).toBe(403);

    const noteReadB = await request.get(
      `${API_BASE}/api/v1/crm/contacts/${contact.id}/private-notes`,
      { headers: authHeaders(agencyB.access_token) },
    );
    expect(noteReadB.status()).toBe(403);

    const exchangeB = await request.post(
      `${API_BASE}/api/v1/crm/contacts/${contact.id}/exchanges`,
      {
        headers: authHeaders(agencyB.access_token),
        data: { channel: "CALL", summary: "Tentative inter-agences" },
      },
    );
    expect(exchangeB.status()).toBe(403);

    const exportB = await request.get(
      `${API_BASE}/api/v1/crm/contacts/${contact.id}/rgpd-export`,
      { headers: authHeaders(agencyB.access_token) },
    );
    expect(exportB.status()).toBe(403);

    const anonymous = await request.get(`${API_BASE}/api/v1/crm/contacts`);
    expect(anonymous.status()).toBe(401);

    // L'agence A conserve bien son contact et ses critères.
    const listA = await request.get(`${API_BASE}/api/v1/crm/contacts`, {
      headers: authHeaders(agencyA.access_token),
    });
    expect(listA.status()).toBe(200);
    const persisted = await listA.json();
    expect(persisted.count).toBe(1);
    expect(persisted.contacts[0].search_criteria.max_budget_euro).toBe(320000);
  });

  test("le suivi d'une tâche inconnue renvoie 403 sans révéler son existence", async ({ request }) => {
    const agency = await registerAgencyViaApi(request, "Followup");
    const response = await request.post(
      `${API_BASE}/api/v1/crm/followups/00000000-0000-4000-8000-000000000000/complete`,
      { headers: authHeaders(agency.access_token) },
    );
    expect(response.status()).toBe(403);

    const anonymous = await request.post(
      `${API_BASE}/api/v1/crm/followups/00000000-0000-4000-8000-000000000000/complete`,
    );
    expect(anonymous.status()).toBe(401);
  });
});
