"use client";

import React from "react";
import Link from "next/link";
import { RefreshCw } from "lucide-react";
import { PublicWebFooter, PublicWebHeader } from "@/components/layout/PublicWebHeader";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="min-h-screen flex flex-col bg-ivoryWarm text-obsidianInk">
      <PublicWebHeader activePath="home" />
      <main className="flex-1 max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-20 w-full text-center space-y-5">
        <p className="text-xs font-bold uppercase tracking-widest text-goldAntique">Erreur inattendue</p>
        <h1 className="font-display text-3xl sm:text-4xl font-bold text-emeraldDeep">
          La page n&apos;a pas pu être chargée
        </h1>
        <p className="text-sm text-slateMuted">
          Réessayez dans un instant. Si le problème persiste, contactez notre support.
        </p>
        {error.digest && <p className="text-[11px] text-slateMuted">Référence : {error.digest}</p>}
        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
          <button
            type="button"
            onClick={reset}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-emeraldDeep text-ivoryWarm px-5 py-3 text-sm font-bold hover:bg-emeraldMid transition"
          >
            <RefreshCw className="w-4 h-4" />
            Réessayer
          </button>
          <Link
            href="/"
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-borderSubtle bg-ivoryCard px-5 py-3 text-sm font-bold text-emeraldDeep hover:border-emeraldMid transition"
          >
            Retour à l&apos;accueil
          </Link>
        </div>
      </main>
      <PublicWebFooter />
    </div>
  );
}
