import Link from "next/link";
import { ArrowRight, Home, Search } from "lucide-react";
import { PublicWebFooter, PublicWebHeader } from "@/components/layout/PublicWebHeader";

export default function NotFound() {
  return (
    <div className="min-h-screen flex flex-col bg-ivoryWarm text-obsidianInk">
      <PublicWebHeader activePath="home" />
      <main className="flex-1 max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-20 w-full text-center space-y-5">
        <p className="text-xs font-bold uppercase tracking-widest text-goldAntique">Erreur 404</p>
        <h1 className="font-display text-3xl sm:text-4xl font-bold text-emeraldDeep">
          Cette page n&apos;existe pas ou a été déplacée
        </h1>
        <p className="text-sm text-slateMuted">
          Vérifiez l&apos;adresse ou reprenez la navigation depuis l&apos;accueil. Les annonces et les
          simulateurs restent accessibles.
        </p>
        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
          <Link
            href="/"
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-emeraldDeep text-ivoryWarm px-5 py-3 text-sm font-bold hover:bg-emeraldMid transition"
          >
            <Home className="w-4 h-4" />
            Retour à l&apos;accueil
          </Link>
          <Link
            href="/annonces"
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-borderSubtle bg-ivoryCard px-5 py-3 text-sm font-bold text-emeraldDeep hover:border-emeraldMid transition"
          >
            <Search className="w-4 h-4" />
            Voir les annonces
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </main>
      <PublicWebFooter />
    </div>
  );
}
