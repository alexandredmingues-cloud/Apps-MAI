import React from "react";
import type { Metadata } from "next";
import { PublicWebFooter, PublicWebHeader } from "@/components/layout/PublicWebHeader";
import { UrbanismeView } from "@/components/urbanisme/UrbanismeView";

export const metadata: Metadata = {
  title: "Cadastre & urbanisme (PLU, servitudes) | MON-AGENT Immobilier",
  description:
    "Consultez la parcelle cadastrale IGN, le zonage du PLU, les prescriptions et les servitudes d'utilité publique d'une adresse, avec source, licence et date de consultation.",
};

export default function UrbanismePage() {
  return (
    <div className="min-h-screen flex flex-col bg-ivoryWarm text-obsidianInk">
      <PublicWebHeader activePath="urbanisme" />
      <main className="flex-1 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 w-full">
        <UrbanismeView />
      </main>
      <PublicWebFooter />
    </div>
  );
}
