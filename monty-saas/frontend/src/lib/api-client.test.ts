import { beforeEach, describe, expect, it, vi } from "vitest";

import {
  hasInMemoryAccessToken,
  loadPersistedSession,
  montyApi,
  persistSession,
  setInMemoryAccessToken,
} from "./api-client";

const API_BASE = "http://localhost:8000";

type FetchCall = { url: string; init: RequestInit };

function mockFetch(payload: unknown, init: { ok?: boolean; status?: number; text?: string } = {}) {
  const calls: FetchCall[] = [];
  const impl = vi.fn(async (url: string, options: RequestInit = {}) => {
    calls.push({ url, init: options });
    const ok = init.ok ?? true;
    return {
      ok,
      status: init.status ?? (ok ? 200 : 500),
      statusText: ok ? "OK" : "Internal Server Error",
      json: async () => payload,
      text: async () => init.text ?? JSON.stringify(payload),
    } as unknown as Response;
  });
  vi.stubGlobal("fetch", impl);
  return calls;
}

describe("api-client — requêtes HTTP", () => {
  beforeEach(() => {
    setInMemoryAccessToken(null);
    window.sessionStorage.clear();
  });

  it("appelle /health sans jeton et avec le préfixe d'API configuré", async () => {
    setInMemoryAccessToken("secret-token");
    const calls = mockFetch({ status: "ok" });

    await expect(montyApi.health()).resolves.toEqual({ status: "ok" });

    expect(calls).toHaveLength(1);
    expect(calls[0].url).toBe(`${API_BASE}/api/v1/health`);
    const headers = new Headers(calls[0].init.headers);
    expect(headers.get("Content-Type")).toBe("application/json");
    expect(headers.get("Authorization")).toBeNull();
  });

  it("ajoute le Bearer sur les routes authentifiées", async () => {
    setInMemoryAccessToken("jwt-abc");
    const calls = mockFetch({ user_id: "u1", agency_id: "a1", role: "DIRECTOR", permissions: [] });

    await montyApi.getMe();

    const headers = new Headers(calls[0].init.headers);
    expect(headers.get("Authorization")).toBe("Bearer jwt-abc");
  });

  it("lève une erreur explicite contenant le statut et le corps de la réponse", async () => {
    mockFetch({ detail: "boom" }, { ok: false, status: 503, text: '{"detail":"boom"}' });

    await expect(montyApi.health()).rejects.toThrow('API 503: {"detail":"boom"}');
  });

  it("poste du JSON sur les routes de session", async () => {
    const calls = mockFetch({ access_token: "t", user_id: "u", agency_id: "a", role: "AGENT", permissions: [] });

    await montyApi.issueDevSession({ user_id: "u", agency_id: "a", role: "AGENT" });

    expect(calls[0].url).toBe(`${API_BASE}/api/v1/auth/dev-session`);
    expect(calls[0].init.method).toBe("POST");
    expect(JSON.parse(String(calls[0].init.body))).toEqual({ user_id: "u", agency_id: "a", role: "AGENT" });
  });

  it("construit les paramètres de requête publics", async () => {
    const calls = mockFetch({ sources: [] });

    await montyApi.listPublicSources("PT");

    expect(calls[0].url).toBe(`${API_BASE}/api/v1/public/sources?country_code=PT`);
  });
});

describe("api-client — persistance de session", () => {
  const session = {
    access_token: "jwt-persisted",
    user_id: "u-1",
    agency_id: "ag-1",
    role: "DIRECTOR" as const,
    permissions: ["crm:read"],
  };

  beforeEach(() => {
    setInMemoryAccessToken(null);
    window.sessionStorage.clear();
  });

  it("persiste puis recharge la session depuis sessionStorage", () => {
    persistSession(session);
    expect(hasInMemoryAccessToken()).toBe(true);

    setInMemoryAccessToken(null);
    expect(hasInMemoryAccessToken()).toBe(false);

    expect(loadPersistedSession()).toEqual(session);
    expect(hasInMemoryAccessToken()).toBe(true);
  });

  it("efface la session quand on passe null", () => {
    persistSession(session);
    persistSession(null);

    expect(window.sessionStorage.getItem("monty_saas_session_v2")).toBeNull();
    expect(hasInMemoryAccessToken()).toBe(false);
    expect(loadPersistedSession()).toBeNull();
  });

  it("ignore une entrée corrompue ou sans access_token", () => {
    window.sessionStorage.setItem("monty_saas_session_v2", "{not-json");
    expect(loadPersistedSession()).toBeNull();

    window.sessionStorage.setItem("monty_saas_session_v2", JSON.stringify({ user_id: "u" }));
    expect(loadPersistedSession()).toBeNull();
  });
});
