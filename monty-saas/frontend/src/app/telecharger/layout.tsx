import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Application mobile Android",
  description:
    "Téléchargez l'application Monty Immobilier pour Android et retrouvez vos recherches, simulateurs et actualités.",
  alternates: { canonical: "/telecharger" },
};

export default function TelechargerLayout({ children }: { children: React.ReactNode }) {
  return children;
}
