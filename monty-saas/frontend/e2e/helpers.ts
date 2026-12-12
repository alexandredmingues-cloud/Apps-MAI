export const API_BASE =
  process.env.E2E_API_BASE_URL ?? `http://127.0.0.1:${process.env.E2E_BACKEND_PORT ?? "8100"}`;

export const DEFAULT_PASSWORD = "MontySecurePassword2026!";

export function uniqueSuffix(): string {
  return `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 8)}`;
}

export interface AgencySession {
  email: string;
  password: string;
  agency_id: string;
  access_token: string;
}

export async function registerAgencyViaApi(
  request: import("@playwright/test").APIRequestContext,
  label: string,
): Promise<AgencySession> {
  const suffix = uniqueSuffix();
  const email = `e2e.${label.toLowerCase()}.${suffix}@monty-test.fr`;
  const response = await request.post(`${API_BASE}/api/v1/auth/register`, {
    data: {
      agency_name: `Agence E2E ${label} ${suffix}`,
      email,
      password: DEFAULT_PASSWORD,
      display_name: `Directeur ${label}`,
      city: "Lyon",
    },
  });
  if (!response.ok()) {
    throw new Error(`Inscription API échouée (${response.status()}): ${await response.text()}`);
  }
  const payload = (await response.json()) as AgencySession;
  return { ...payload, email, password: DEFAULT_PASSWORD };
}

export function authHeaders(token: string): Record<string, string> {
  return { Authorization: `Bearer ${token}` };
}
