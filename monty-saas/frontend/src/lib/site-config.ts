export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL ?? "https://monty-immobilier.fr").replace(/\/+$/, "");

export const SITE_NAME = "Monty Immobilier";
export const SITE_TAGLINE = "L'humain avant tout. La technologie au service du conseiller immobilier.";

export const CONTACT_EMAIL =
  process.env.NEXT_PUBLIC_CONTACT_EMAIL ?? "contact@monty-immobilier.fr";
export const SUPPORT_EMAIL =
  process.env.NEXT_PUBLIC_SUPPORT_EMAIL ?? "support@monty-immobilier.fr";

export const LEGAL_ENTITY = {
  name: process.env.NEXT_PUBLIC_LEGAL_NAME ?? "Monty Immobilier",
  legalForm: process.env.NEXT_PUBLIC_LEGAL_FORM ?? "Société par actions simplifiée (SAS)",
  capital: process.env.NEXT_PUBLIC_LEGAL_CAPITAL ?? "non communiqué",
  address: process.env.NEXT_PUBLIC_LEGAL_ADDRESS ?? "France",
  siren: process.env.NEXT_PUBLIC_LEGAL_SIREN ?? "non communiqué",
  rcs: process.env.NEXT_PUBLIC_LEGAL_RCS ?? "non communiqué",
  vat: process.env.NEXT_PUBLIC_LEGAL_VAT ?? "non applicable",
  publisher: process.env.NEXT_PUBLIC_LEGAL_PUBLISHER ?? "Direction de la publication Monty Immobilier",
  hostName: process.env.NEXT_PUBLIC_HOST_NAME ?? "Render Services, Inc.",
  hostAddress: process.env.NEXT_PUBLIC_HOST_ADDRESS ?? "525 Brannan Street, San Francisco, CA 94107, États-Unis",
};
