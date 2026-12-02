import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Mon espace particulier",
  description:
    "Accédez à votre espace Monty : favoris, alertes, visites et coffre documentaire sécurisé.",
  alternates: { canonical: "/mon-compte" },
};

export default function MonCompteLayout({ children }: { children: React.ReactNode }) {
  return children;
}
