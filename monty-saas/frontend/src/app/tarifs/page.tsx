import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  CreditCard,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { PublicWebFooter, PublicWebHeader } from "@/components/layout/PublicWebHeader";

export const metadata: Metadata = {
  title: "Tarifs & abonnements — Monty Pro",
  description:
    "Comparez les offres Monty Pro : conseiller indépendant, agence jusqu'à 10 collaborateurs et réseau multi-agences. CRM, RLS, estimations DVF et conformité RGPD inclus.",
  alternates: { canonical: "/tarifs" },
};

const PLANS = [
  {
    code: "INDIVIDUAL",
    name: "Monty Indépendant",
    price: 49,
    seats: "1 utilisateur",
    audience: "Conseiller indépendant, mandataire ou vendeur vérifié",
    Icon: Sparkles,
    featured: false,
    features: [
      "CRM multi-pays FR/PT + RGPD automatisé",
      "Estimation DVF & délai de vente probable",
      "6 simulateurs HCSF / notaire / IMT",
      "Assistant de rédaction d'annonces sans PII",
    ],
  },
  {
    code: "AGENCY",
    name: "Monty Agence Pro",
    price: 149,
    seats: "Jusqu'à 10 collaborateurs",
    audience: "Agence immobilière et équipe commerciale",
    Icon: Building2,
    featured: true,
    features: [
      "Isolation PostgreSQL RLS + notes privées cloisonnées",
      "Modération d'annonces & portails acquéreur / vendeur",
      "Matching acquéreurs ↔ biens + relances automatiques",
      "Import/Export CSV sécurisé & journal d'audit",
    ],
  },
  {
    code: "NETWORK",
    name: "Monty Réseau",
    price: 390,
    seats: "Jusqu'à 50 collaborateurs",
    audience: "Groupes multi-agences France & Portugal",
    Icon: Users,
    featured: false,
    features: [
      "Multi-agences consolidé + gouvernance directeur",
      "Modules juridictionnels FR + PT isolés",
      "Files Redis RGPD & imports XLSX massifs",
      "SLA prioritaire & onboarding dédié",
    ],
  },
] as const;

const INCLUDED = [
  "Hébergement sécurisé et sauvegardes",
  "Isolation stricte des données par agence",
  "Mises à jour réglementaires FR / PT",
  "Support par e-mail",
  "Accès au site public et aux simulateurs",
];

export default function PricingPage() {
  return (
    <div className="min-h-screen flex flex-col bg-ivoryWarm text-obsidianInk">
      <PublicWebHeader activePath="tarifs" />

      <main className="flex-1">
        <section className="bg-gradient-to-br from-emeraldDeep via-emeraldMid to-emeraldDeep text-ivoryWarm border-b border-goldAntique/40">
          <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-14 lg:py-20 text-center space-y-5">
            <span className="inline-flex items-center gap-2 rounded-full bg-emeraldSurface border border-goldAntique/40 px-3.5 py-1.5 text-xs font-semibold text-goldChampagne">
              <CreditCard className="w-3.5 h-3.5" />
              Tarifs clairs, sans commission sur vos mandats
            </span>
            <h1 className="font-display text-3xl sm:text-5xl font-bold">
              Un abonnement adapté à votre pratique
            </h1>
            <p className="text-base sm:text-lg text-ivoryWarm/85 max-w-3xl mx-auto leading-relaxed">
              Monty Pro regroupe votre CRM, vos annonces, vos estimations et votre conformité dans un
              cockpit unique. Les prix sont mensuels, hors taxes, et incluent l&apos;accès au site public.
            </p>
          </div>
        </section>

        <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 -mt-8 pb-14">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-stretch">
            {PLANS.map(({ code, name, price, seats, audience, Icon, featured, features }) => (
              <article
                key={code}
                className={`rounded-2xl border bg-ivoryCard p-6 flex flex-col gap-5 shadow-sm ${
                  featured ? "border-goldAntique ring-2 ring-goldAntique/30" : "border-borderSubtle"
                }`}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="h-11 w-11 rounded-xl bg-emeraldDeep text-goldChampagne flex items-center justify-center">
                    <Icon className="w-5 h-5" />
                  </div>
                  {featured && (
                    <span className="text-[11px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full bg-goldAntique text-emeraldDeep">
                      Le plus choisi
                    </span>
                  )}
                </div>
                <div className="space-y-1">
                  <h2 className="font-display text-xl font-bold text-emeraldDeep">{name}</h2>
                  <p className="text-xs text-slateMuted min-h-8">{audience}</p>
                </div>
                <div>
                  <p className="font-display text-4xl font-bold text-emeraldDeep">
                    {price} €<span className="text-sm font-sans font-medium text-slateMuted"> / mois HT</span>
                  </p>
                  <p className="text-xs text-slateMuted mt-1">{seats}</p>
                </div>
                <ul className="space-y-2 text-sm flex-1">
                  {features.map((feature) => (
                    <li key={feature} className="flex items-start gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emeraldDeep shrink-0 mt-0.5" />
                      <span>{feature}</span>
                    </li>
                  ))}
                </ul>
                <Link
                  href={`/pro?plan=${code}`}
                  className={`inline-flex items-center justify-center gap-2 rounded-xl px-4 py-3 text-sm font-bold transition ${
                    featured
                      ? "bg-goldAntique text-emeraldDeep hover:bg-goldChampagne"
                      : "bg-emeraldDeep text-ivoryWarm hover:bg-emeraldMid"
                  }`}
                >
                  Créer mon espace
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </article>
            ))}
          </div>

          <div className="mt-8 grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 rounded-2xl bg-ivoryCard border border-borderSubtle p-6">
              <h2 className="font-display text-xl font-bold text-emeraldDeep">Inclus dans tous les abonnements</h2>
              <ul className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-sm">
                {INCLUDED.map((item) => (
                  <li key={item} className="flex items-start gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emeraldDeep shrink-0 mt-0.5" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-2xl bg-emeraldDeep text-ivoryWarm p-6 space-y-3 border border-goldAntique/40">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-goldChampagne" />
                <h2 className="font-display text-lg font-bold">Paiement sécurisé</h2>
              </div>
              <p className="text-xs text-ivoryWarm/80 leading-relaxed">
                Les abonnements sont gérés par Stripe. Monty ne stocke aucune donnée bancaire.
                Facturation mensuelle et résiliation selon les CGV.
              </p>
              <Link href="/contact" className="inline-flex items-center gap-1.5 text-xs font-bold text-goldChampagne hover:underline">
                Une question avant de choisir ? Parlons-en
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          </div>

          <div className="mt-8 rounded-2xl bg-ivoryCard border border-borderSubtle p-6 space-y-4">
            <h2 className="font-display text-xl font-bold text-emeraldDeep">Questions fréquentes</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5 text-sm">
              <div>
                <p className="font-bold text-obsidianInk">Puis-je changer d&apos;offre ?</p>
                <p className="text-slateMuted mt-1">
                  Oui. Le changement d&apos;offre est effectué depuis l&apos;espace Administration de votre agence.
                </p>
              </div>
              <div>
                <p className="font-bold text-obsidianInk">Les données sont-elles isolées ?</p>
                <p className="text-slateMuted mt-1">
                  Oui. PostgreSQL RLS et les contrôles applicatifs empêchent tout accès entre agences.
                </p>
              </div>
              <div>
                <p className="font-bold text-obsidianInk">Y a-t-il une commission sur les ventes ?</p>
                <p className="text-slateMuted mt-1">
                  Non. Monty facture l&apos;abonnement, pas une commission sur vos honoraires ou mandats.
                </p>
              </div>
              <div>
                <p className="font-bold text-obsidianInk">Le site public est-il inclus ?</p>
                <p className="text-slateMuted mt-1">
                  Oui. Vos annonces et votre vitrine bénéficient du site public, des simulateurs et du centre d&apos;actualités.
                </p>
              </div>
            </div>
          </div>
        </section>
      </main>

      <PublicWebFooter />
    </div>
  );
}
