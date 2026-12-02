import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Espace Pro — Cockpit SaaS multi-agences",
  description:
    "Cockpit professionnel Monty : CRM, matching acquéreurs, estimations DVF, conformité RGPD et administration multi-agences.",
  robots: { index: false, follow: false },
};

export default function ProLayout({ children }: { children: React.ReactNode }) {
  return children;
}
