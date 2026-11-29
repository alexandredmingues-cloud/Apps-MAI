import React, { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import {
  getMontyMessages,
  SUPPORTED_LOCALES,
  useMontyLocale,
  type MontyUiMessages,
  type UiLocaleCode,
} from "./i18n";

const STORAGE_KEY = "monty_ui_locale_v1";
const KEY_GROUPS: (keyof MontyUiMessages)[] = [
  "tagline",
  "navHome",
  "navListings",
  "navPublish",
  "navCopro",
  "navNews",
  "navSimulators",
  "navDownloadApp",
  "navMySpace",
  "navProSaas",
  "footerSummary",
  "footerPrivacyTitle",
  "footerPrivacyBody",
  "priceIndexCalculatedAt",
  "priceIndexDisclaimerFallback",
];

describe("getMontyMessages", () => {
  it("expose les trois locales supportées", () => {
    expect(SUPPORTED_LOCALES.map((l) => l.code)).toEqual(["fr-FR", "pt-PT", "en-GB"]);
  });

  it("fournit toutes les clés, non vides, dans chaque langue", () => {
    for (const { code } of SUPPORTED_LOCALES) {
      const messages = getMontyMessages(code);
      for (const key of KEY_GROUPS) {
        expect(messages[key], `${code}.${key}`).toBeTruthy();
        expect(typeof messages[key]).toBe("string");
      }
    }
  });

  it("ne duplique pas les traductions entre langues", () => {
    const fr = getMontyMessages("fr-FR");
    const pt = getMontyMessages("pt-PT");
    const en = getMontyMessages("en-GB");
    expect(fr.navHome).toBe("Accueil");
    expect(pt.navHome).toBe("Início");
    expect(en.navHome).toBe("Home");
  });

  it("retombe sur le français pour une locale inconnue", () => {
    expect(getMontyMessages("de-DE" as UiLocaleCode)).toEqual(getMontyMessages("fr-FR"));
  });
});

describe("useMontyLocale", () => {
  let container: HTMLDivElement;
  let root: Root;
  let latest: ReturnType<typeof useMontyLocale>;

  function Harness() {
    latest = useMontyLocale();
    return null;
  }

  beforeEach(() => {
    (globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
    window.localStorage.clear();
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
  });

  it("démarre en français et bascule la langue en la persistant", () => {
    act(() => root.render(<Harness />));
    expect(latest.locale).toBe("fr-FR");
    expect(latest.t.navHome).toBe("Accueil");

    act(() => latest.setLocale("pt-PT"));
    expect(latest.locale).toBe("pt-PT");
    expect(latest.t.navHome).toBe("Início");
    expect(window.localStorage.getItem(STORAGE_KEY)).toBe("pt-PT");
  });

  it("recharge la langue persistée au montage", () => {
    window.localStorage.setItem(STORAGE_KEY, "en-GB");
    act(() => root.render(<Harness />));
    expect(latest.locale).toBe("en-GB");
    expect(latest.t.navSimulators).toBe("Calculators");
  });

  it("synchronise deux instances via l'événement monty-locale-change", () => {
    act(() => root.render(<Harness />));
    const first = latest;

    const secondContainer = document.createElement("div");
    document.body.appendChild(secondContainer);
    const secondRoot = createRoot(secondContainer);
    let second: ReturnType<typeof useMontyLocale> | undefined;
    function SecondHarness() {
      second = useMontyLocale();
      return null;
    }
    act(() => secondRoot.render(<SecondHarness />));

    act(() => first.setLocale("en-GB"));

    expect(second?.locale).toBe("en-GB");
    expect(second?.t.navHome).toBe("Home");

    act(() => secondRoot.unmount());
    secondContainer.remove();
  });

  it("ignore une valeur de stockage non supportée", () => {
    window.localStorage.setItem(STORAGE_KEY, "de-DE");
    act(() => root.render(<Harness />));
    expect(latest.locale).toBe("fr-FR");
  });
});
