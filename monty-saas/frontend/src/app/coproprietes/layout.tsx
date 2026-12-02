import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Copropriétés & notaires",
  description:
    "Vérifiez une copropriété au registre national RNIC et trouvez un notaire en France avec Monty Immobilier.",
  alternates: { canonical: "/coproprietes" },
};

export default function CoproprietesLayout({ children }: { children: React.ReactNode }) {
  return children;
}
