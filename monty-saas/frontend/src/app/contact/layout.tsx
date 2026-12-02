import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Contact & démonstration",
  description:
    "Contactez Monty Immobilier pour une démonstration du cockpit, une question sur les tarifs ou un projet multi-agences.",
  alternates: { canonical: "/contact" },
};

export default function ContactLayout({ children }: { children: React.ReactNode }) {
  return children;
}
