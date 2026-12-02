import React from "react";
import { PublicWebFooter, PublicWebHeader } from "@/components/layout/PublicWebHeader";

export function LegalPageShell({
  title,
  updatedAt,
  children,
}: {
  title: string;
  updatedAt: string;
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen flex flex-col bg-ivoryWarm text-obsidianInk">
      <PublicWebHeader activePath="home" />
      <main className="flex-1 max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 w-full">
        <p className="text-xs font-bold uppercase tracking-widest text-goldAntique">Informations légales</p>
        <h1 className="mt-2 font-display text-3xl sm:text-4xl font-bold text-emeraldDeep">{title}</h1>
        <p className="mt-2 text-xs text-slateMuted">Dernière mise à jour : {updatedAt}</p>
        <div className="mt-8 space-y-6 text-sm leading-relaxed text-obsidianInk [&_h2]:font-display [&_h2]:text-xl [&_h2]:font-bold [&_h2]:text-emeraldDeep [&_h2]:mt-8 [&_p]:text-slateMuted [&_li]:text-slateMuted [&_ul]:list-disc [&_ul]:pl-5 [&_ul]:space-y-1.5 [&_a]:text-emeraldDeep [&_a]:underline [&_a]:underline-offset-2">
          {children}
        </div>
      </main>
      <PublicWebFooter />
    </div>
  );
}
