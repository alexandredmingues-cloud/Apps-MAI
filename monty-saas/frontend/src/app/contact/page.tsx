"use client";

import React, { useState } from "react";
import Link from "next/link";
import { CheckCircle2, Mail, MessageSquare, Phone, Send, ShieldCheck } from "lucide-react";
import { PublicWebFooter, PublicWebHeader } from "@/components/layout/PublicWebHeader";
import { montyApi } from "@/lib/api-client";
import { CONTACT_EMAIL } from "@/lib/site-config";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function ContactPage() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [city, setCity] = useState("");
  const [profile, setProfile] = useState<"AGENCE" | "PARTICULIER">("AGENCE");
  const [message, setMessage] = useState("");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState(false);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    if (fullName.trim().length < 2) {
      setError("Indiquez votre nom complet.");
      return;
    }
    if (!EMAIL_RE.test(email.trim())) {
      setError("Indiquez une adresse e-mail valide.");
      return;
    }
    if (message.trim().length < 10) {
      setError("Décrivez votre besoin en quelques mots (10 caractères minimum).");
      return;
    }
    if (!consent) {
      setError("Acceptez le traitement de vos données pour être recontacté.");
      return;
    }

    setBusy(true);
    try {
      await montyApi.submitPublicLead({
        lead_kind: "BUYER_CONCIERGE",
        country_code: "FR",
        full_name: fullName.trim(),
        email: email.trim(),
        phone: phone.trim(),
        city: city.trim(),
        notes: `[${profile}] ${message.trim()}`,
        property_title: "Demande de contact commercial",
        rgpd_consent_granted: true,
      });
      setSent(true);
    } catch {
      setError(
        "L'envoi automatique est momentanément indisponible. Écrivez-nous directement à " +
          CONTACT_EMAIL +
          "."
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col bg-ivoryWarm text-obsidianInk">
      <PublicWebHeader activePath="contact" />

      <main className="flex-1 max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-12 w-full">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
          <div className="lg:col-span-5 space-y-5">
            <p className="text-xs font-bold uppercase tracking-widest text-goldAntique">Contact & démonstration</p>
            <h1 className="font-display text-3xl sm:text-4xl font-bold text-emeraldDeep">
              Parlons de votre agence et de vos priorités
            </h1>
            <p className="text-sm text-slateMuted leading-relaxed">
              Une question sur les tarifs, une démonstration du cockpit ou un projet multi-agences ?
              Notre équipe vous répond sous un jour ouvré.
            </p>
            <div className="space-y-3 text-sm">
              <a href={`mailto:${CONTACT_EMAIL}`} className="flex items-center gap-3 rounded-xl bg-ivoryCard border border-borderSubtle p-3.5 hover:border-emeraldMid">
                <Mail className="w-4 h-4 text-emeraldDeep" />
                <span>{CONTACT_EMAIL}</span>
              </a>
              <div className="flex items-center gap-3 rounded-xl bg-ivoryCard border border-borderSubtle p-3.5">
                <Phone className="w-4 h-4 text-emeraldDeep" />
                <span>Rappel téléphonique sur rendez-vous</span>
              </div>
              <div className="flex items-center gap-3 rounded-xl bg-ivoryCard border border-borderSubtle p-3.5">
                <ShieldCheck className="w-4 h-4 text-emeraldDeep" />
                <span>Données traitées uniquement pour répondre à votre demande</span>
              </div>
            </div>
            <div className="rounded-xl bg-emeraldDeep text-ivoryWarm p-4 text-xs leading-relaxed border border-goldAntique/40">
              Vous préférez tester seul ? Créez votre espace agence en quelques minutes et explorez le
              cockpit avec vos propres données.
              <Link href="/pro" className="mt-2 inline-flex items-center gap-1 font-bold text-goldChampagne hover:underline">
                Ouvrir l&apos;espace Pro
              </Link>
            </div>
          </div>

          <div className="lg:col-span-7 rounded-2xl bg-ivoryCard border border-borderSubtle p-6 sm:p-8">
            {sent ? (
              <div className="py-10 text-center space-y-3">
                <CheckCircle2 className="w-12 h-12 text-emeraldDeep mx-auto" />
                <h2 className="font-display text-2xl font-bold text-emeraldDeep">Message envoyé</h2>
                <p className="text-sm text-slateMuted">
                  Merci {fullName.trim()}. Nous revenons vers vous à l&apos;adresse {email.trim()}.
                </p>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-4">
                <div className="flex items-center gap-2">
                  <MessageSquare className="w-5 h-5 text-emeraldDeep" />
                  <h2 className="font-display text-xl font-bold text-emeraldDeep">Décrivez votre projet</h2>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <label className="text-xs font-semibold text-slateMuted space-y-1.5">
                    Nom complet *
                    <input
                      value={fullName}
                      onChange={(event) => setFullName(event.target.value)}
                      className="w-full rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2.5 text-sm text-obsidianInk"
                      placeholder="Prénom et nom"
                      autoComplete="name"
                    />
                  </label>
                  <label className="text-xs font-semibold text-slateMuted space-y-1.5">
                    E-mail *
                    <input
                      type="email"
                      value={email}
                      onChange={(event) => setEmail(event.target.value)}
                      className="w-full rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2.5 text-sm text-obsidianInk"
                      placeholder="vous@agence.fr"
                      autoComplete="email"
                    />
                  </label>
                  <label className="text-xs font-semibold text-slateMuted space-y-1.5">
                    Téléphone
                    <input
                      value={phone}
                      onChange={(event) => setPhone(event.target.value)}
                      className="w-full rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2.5 text-sm text-obsidianInk"
                      placeholder="06 00 00 00 00"
                      autoComplete="tel"
                    />
                  </label>
                  <label className="text-xs font-semibold text-slateMuted space-y-1.5">
                    Ville
                    <input
                      value={city}
                      onChange={(event) => setCity(event.target.value)}
                      className="w-full rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2.5 text-sm text-obsidianInk"
                      placeholder="Lyon"
                      autoComplete="address-level2"
                    />
                  </label>
                </div>
                <div className="space-y-1.5">
                  <p className="text-xs font-semibold text-slateMuted">Vous êtes</p>
                  <div className="flex flex-wrap gap-2">
                    {(["AGENCE", "PARTICULIER"] as const).map((option) => (
                      <button
                        key={option}
                        type="button"
                        onClick={() => setProfile(option)}
                        className={`px-3.5 py-2 rounded-xl text-xs font-bold border transition ${
                          profile === option
                            ? "bg-emeraldDeep text-ivoryWarm border-emeraldDeep"
                            : "bg-ivoryWarm text-slateMuted border-borderSubtle hover:border-emeraldMid"
                        }`}
                      >
                        {option === "AGENCE" ? "Agence / réseau" : "Particulier"}
                      </button>
                    ))}
                  </div>
                </div>
                <label className="text-xs font-semibold text-slateMuted space-y-1.5 block">
                  Votre besoin *
                  <textarea
                    value={message}
                    onChange={(event) => setMessage(event.target.value)}
                    rows={5}
                    className="w-full rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2.5 text-sm text-obsidianInk"
                    placeholder="Taille de l'équipe, modules recherchés, échéance..."
                  />
                </label>
                <label className="flex items-start gap-2 text-xs text-slateMuted">
                  <input
                    type="checkbox"
                    checked={consent}
                    onChange={(event) => setConsent(event.target.checked)}
                    className="mt-0.5"
                  />
                  <span>
                    J&apos;accepte que mes données soient utilisées pour répondre à ma demande, conformément à la{" "}
                    <Link href="/confidentialite" className="font-semibold text-emeraldDeep underline underline-offset-2">
                      politique de confidentialité
                    </Link>
                    .
                  </span>
                </label>
                {error && (
                  <p role="alert" className="rounded-xl bg-amber-50 border border-amber-200 px-3 py-2 text-xs text-amber-900">
                    {error}
                  </p>
                )}
                <button
                  type="submit"
                  disabled={busy}
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-emeraldDeep text-ivoryWarm px-5 py-3 text-sm font-bold hover:bg-emeraldMid transition disabled:opacity-60"
                >
                  <Send className="w-4 h-4" />
                  {busy ? "Envoi en cours..." : "Envoyer ma demande"}
                </button>
              </form>
            )}
          </div>
        </div>
      </main>

      <PublicWebFooter />
    </div>
  );
}
