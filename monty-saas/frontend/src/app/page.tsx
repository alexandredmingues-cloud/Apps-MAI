import type { Metadata } from "next";
import { PublicLandingPage } from "@/components/marketing/PublicLandingPage";
import { SITE_NAME, SITE_TAGLINE, SITE_URL } from "@/lib/site-config";

const title = "Monty Immobilier — Plateforme immobilière particuliers & professionnels";
const description =
  "Recherchez un bien par temps de trajet, estimez le prix et le délai de vente, publiez votre annonce, suivez l'actualité immobilière sourcée et utilisez nos 6 simulateurs gratuits.";

export const metadata: Metadata = {
  title,
  description,
  alternates: { canonical: "/" },
  openGraph: {
    type: "website",
    locale: "fr_FR",
    url: SITE_URL,
    siteName: SITE_NAME,
    title,
    description,
  },
  twitter: {
    card: "summary_large_image",
    title,
    description,
  },
};

export default function HomePage() {
  const organization = {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: SITE_NAME,
    url: SITE_URL,
    slogan: SITE_TAGLINE,
    areaServed: ["FR", "PT"],
    knowsAbout: [
      "immobilier",
      "estimation immobilière",
      "recherche par temps de trajet",
      "simulateurs de prêt immobilier",
      "CRM immobilier",
    ],
  };
  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(organization) }}
      />
      <PublicLandingPage />
    </>
  );
}
