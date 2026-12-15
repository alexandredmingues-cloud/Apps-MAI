"use client";

import React, { useState } from "react";
import {
  AlertTriangle,
  Building2,
  FileText,
  LandPlot,
  Loader2,
  MapPin,
  Search,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { montyApi } from "@/lib/api-client";
import type { AddressSuggestion, ParcelContextResult } from "@/lib/types";

const URBANISM_LABELS: Record<string, string> = {
  ZONED: "Zone d'urbanisme publiée au Géoportail de l'urbanisme",
  RNU: "Commune au Règlement National d'Urbanisme (aucun PLU dématérialisé publié)",
  NOT_COVERED: "Aucune zone publiée au GPU pour ce point",
  UNAVAILABLE: "Service d'urbanisme indisponible",
};

const PARCEL_LABELS: Record<string, string> = {
  FOUND: "Parcelle cadastrale identifiée",
  NOT_FOUND: "Aucune parcelle cadastrale à ce point (voie publique, emprise non cadastrée ou hors couverture)",
  UNAVAILABLE: "Service cadastral indisponible",
};

function formatDate(value: string | null): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("fr-FR", { dateStyle: "medium", timeStyle: "short" }).format(date);
}

function StatusBadge({ ok, label }: { ok: boolean; label: string }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
        ok ? "bg-emeraldMid/15 text-emeraldDeep" : "bg-amber-100 text-amber-800"
      }`}
    >
      {ok ? <ShieldCheck className="w-3 h-3" /> : <ShieldAlert className="w-3 h-3" />}
      {label}
    </span>
  );
}

export function UrbanismeView() {
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<AddressSuggestion[]>([]);
  const [selected, setSelected] = useState<AddressSuggestion | null>(null);
  const [result, setResult] = useState<ParcelContextResult | null>(null);
  const [searching, setSearching] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSearch(event: React.FormEvent) {
    event.preventDefault();
    const clean = query.trim();
    if (clean.length < 3) {
      setError("Saisissez au moins 3 caractères d'une adresse française.");
      return;
    }
    setSearching(true);
    setError(null);
    setSuggestions([]);
    try {
      const response = await montyApi.geoAutocomplete(clean, "FR", 6);
      setSuggestions(response.suggestions);
      if (response.suggestions.length === 0) {
        setError("Aucune adresse trouvée. Précisez le numéro, la voie et la commune.");
      }
    } catch {
      setError("La recherche d'adresse (Base Adresse Nationale) est momentanément indisponible.");
    } finally {
      setSearching(false);
    }
  }

  async function handleSelect(suggestion: AddressSuggestion) {
    setSelected(suggestion);
    setSuggestions([]);
    setResult(null);
    setLoading(true);
    setError(null);
    try {
      setResult(await montyApi.parcelContext(suggestion.latitude, suggestion.longitude));
    } catch {
      setError("Le service cadastral et d'urbanisme (IGN) est momentanément indisponible.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-2xl bg-gradient-to-r from-emeraldDeep to-emeraldMid text-ivoryWarm p-6 border border-goldAntique/40 space-y-2">
        <p className="text-xs font-bold uppercase tracking-widest text-goldChampagne flex items-center gap-1.5">
          <LandPlot className="w-4 h-4" />
          Cadastre IGN &amp; Géoportail de l&apos;urbanisme
        </p>
        <h1 className="font-display text-2xl sm:text-3xl font-bold">
          Vérifier une parcelle, une zone PLU et les servitudes d&apos;un terrain
        </h1>
        <p className="text-xs sm:text-sm text-ivoryWarm/85 max-w-3xl">
          Les informations affichées sont publiées en direct par l&apos;IGN : parcelle cadastrale (PCI), zonage
          d&apos;urbanisme, prescriptions et servitudes d&apos;utilité publique. Chaque bloc indique sa source, sa licence et
          sa date de consultation. MON-AGENT ne complète ni n&apos;estime aucune donnée.
        </p>
      </section>

      <section className="rounded-2xl border border-emeraldDeep/15 bg-white p-5 space-y-4">
        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-2">
          <label htmlFor="urbanisme-address" className="sr-only">
            Adresse du terrain
          </label>
          <div className="relative flex-1">
            <MapPin className="w-4 h-4 text-emeraldDeep/60 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              id="urbanisme-address"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Ex. 12 rue de la Loge, Montpellier"
              className="w-full rounded-xl border border-emeraldDeep/20 pl-9 pr-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-emeraldMid/40"
            />
          </div>
          <button
            type="submit"
            disabled={searching}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-emeraldDeep px-4 py-2.5 text-sm font-semibold text-ivoryWarm hover:bg-emeraldMid disabled:opacity-60"
          >
            {searching ? <Loader2 className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}
            Rechercher
          </button>
        </form>

        {suggestions.length > 0 && (
          <ul className="divide-y divide-emeraldDeep/10 rounded-xl border border-emeraldDeep/15 overflow-hidden">
            {suggestions.map((suggestion) => (
              <li key={`${suggestion.ban_id}-${suggestion.label}`}>
                <button
                  type="button"
                  onClick={() => handleSelect(suggestion)}
                  className="w-full text-left px-3 py-2.5 text-sm hover:bg-emeraldSurface/40"
                >
                  <span className="font-semibold text-obsidianInk">{suggestion.label}</span>
                  <span className="block text-[11px] text-obsidianInk/60">
                    {suggestion.city} · {suggestion.postcode} · {suggestion.latitude.toFixed(5)},{" "}
                    {suggestion.longitude.toFixed(5)}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        )}

        {loading && (
          <p className="flex items-center gap-2 text-sm text-emeraldDeep">
            <Loader2 className="w-4 h-4 animate-spin" />
            Consultation du cadastre et du Géoportail de l&apos;urbanisme…
          </p>
        )}
        {error && (
          <p role="alert" className="flex items-start gap-2 rounded-xl bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            {error}
          </p>
        )}
      </section>

      {result && (
        <div className="space-y-4">
          <section className="rounded-2xl border border-emeraldDeep/15 bg-white p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-display text-lg font-bold text-obsidianInk">
                {selected?.label ?? "Point consulté"}
              </h2>
              <StatusBadge
                ok={result.available && result.has_data}
                label={
                  !result.available
                    ? "Services IGN indisponibles"
                    : !result.has_data
                      ? "Aucune donnée publiée trouvée"
                      : result.partial
                        ? "Données partielles"
                        : "Données publiées trouvées"
                }
              />
            </div>
            <p className="text-xs text-obsidianInk/60">
              Commune : <strong>{result.municipality?.name ?? "non renseignée"}</strong>
              {result.municipality?.code_insee ? ` (INSEE ${result.municipality.code_insee})` : ""} · Point :{" "}
              {result.location.lat.toFixed(5)}, {result.location.lon.toFixed(5)}
              {result.cached ? " · réponse en cache (24 h)" : ""}
            </p>

            {!result.available && (
              <p role="alert" className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900">
                {result.reason ?? "Services IGN indisponibles."} Aucune valeur n&apos;est affichée à la place.
              </p>
            )}

            {result.available && !result.has_data && (
              <p role="status" className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900">
                Les services IGN ont répondu, mais aucune entité publiée n&apos;a été trouvée pour ce point.
                Cela ne permet aucune conclusion sur la constructibilité ou les droits à bâtir.
              </p>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="rounded-xl bg-emeraldSurface/30 border border-emeraldDeep/10 p-3 space-y-1">
                <p className="text-[11px] font-bold uppercase tracking-wider text-emeraldDeep/70">Parcelle cadastrale</p>
                <StatusBadge ok={result.parcel_status === "FOUND"} label={PARCEL_LABELS[result.parcel_status] ?? result.parcel_status} />
                {result.parcel ? (
                  <ul className="text-sm text-obsidianInk space-y-0.5 pt-1">
                    <li>
                      Identifiant : <strong>{result.parcel.id ?? "—"}</strong>
                    </li>
                    <li>
                      Section {result.parcel.section ?? "—"} · n° {result.parcel.number ?? "—"}
                    </li>
                    <li>
                      Contenance :{" "}
                      <strong>{result.parcel.area_m2 !== null ? `${result.parcel.area_m2.toLocaleString("fr-FR")} m²` : "—"}</strong>
                    </li>
                  </ul>
                ) : (
                  <p className="text-xs text-obsidianInk/60 pt-1">Aucune parcelle n&apos;est publiée à ce point.</p>
                )}
              </div>

              <div className="rounded-xl bg-emeraldSurface/30 border border-emeraldDeep/10 p-3 space-y-1">
                <p className="text-[11px] font-bold uppercase tracking-wider text-emeraldDeep/70">Zonage d&apos;urbanisme</p>
                <StatusBadge ok={result.urbanism_status === "ZONED"} label={URBANISM_LABELS[result.urbanism_status] ?? result.urbanism_status} />
                {result.zoning.length > 0 ? (
                  <ul className="text-sm text-obsidianInk space-y-2 pt-1">
                    {result.zoning.map((zone) => (
                      <li key={`${zone.label}-${zone.document_id}`} className="space-y-0.5">
                        <p className="font-semibold">
                          Zone {zone.label} {zone.type ? `(${zone.type})` : ""}
                        </p>
                        {zone.description && <p className="text-xs text-obsidianInk/70">{zone.description}</p>}
                        <p className="text-[11px] text-obsidianInk/50">
                          Document {zone.document_id ?? "—"} · valide depuis {zone.valid_from ?? "—"}
                          {zone.regulation_reference ? ` · ${zone.regulation_reference}` : ""}
                        </p>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-obsidianInk/60 pt-1">Aucune zone n&apos;est publiée pour ce point.</p>
                )}
              </div>
            </div>
          </section>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <section className="rounded-2xl border border-emeraldDeep/15 bg-white p-5 space-y-2">
              <h3 className="font-display text-base font-bold text-obsidianInk flex items-center gap-2">
                <FileText className="w-4 h-4 text-emeraldDeep" />
                Prescriptions d&apos;urbanisme ({result.prescriptions.length})
              </h3>
              {result.prescriptions.length === 0 ? (
                <p className="text-xs text-obsidianInk/60">Aucune prescription surfacique publiée à ce point.</p>
              ) : (
                <ul className="space-y-2 text-sm text-obsidianInk">
                  {result.prescriptions.map((item) => (
                    <li key={`${item.label}-${item.type_code}-${item.subtype_code}`} className="rounded-lg bg-emeraldSurface/20 p-2">
                      <p className="font-semibold">{item.label}</p>
                      <p className="text-[11px] text-obsidianInk/55">
                        Type {item.type_code ?? "—"}/{item.subtype_code ?? "—"}
                        {item.nature ? ` · ${item.nature}` : ""} · {item.document ?? "document non référencé"}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="rounded-2xl border border-emeraldDeep/15 bg-white p-5 space-y-2">
              <h3 className="font-display text-base font-bold text-obsidianInk flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 text-emeraldDeep" />
                Servitudes d&apos;utilité publique ({result.servitudes.length})
              </h3>
              {result.servitudes.length === 0 ? (
                <p className="text-xs text-obsidianInk/60">Aucune servitude surfacique publiée à ce point.</p>
              ) : (
                <ul className="space-y-2 text-sm text-obsidianInk">
                  {result.servitudes.map((item) => (
                    <li key={`${item.type}-${item.name ?? item.category}`} className="rounded-lg bg-emeraldSurface/20 p-2">
                      <p className="font-semibold">
                        {item.type?.toUpperCase() ?? "—"} · {item.category ?? item.name ?? "Servitude"}
                      </p>
                      <p className="text-[11px] text-obsidianInk/55">
                        {item.name ?? ""} {item.geometry_mode ? `· ${item.geometry_mode}` : ""}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          <section className="rounded-2xl border border-emeraldDeep/15 bg-white p-5 space-y-3">
            <h3 className="font-display text-base font-bold text-obsidianInk flex items-center gap-2">
              <Building2 className="w-4 h-4 text-emeraldDeep" />
              Provenance des données
            </h3>
            <div className="overflow-x-auto">
              <table className="min-w-full text-xs">
                <thead>
                  <tr className="text-left text-obsidianInk/60 border-b border-emeraldDeep/10">
                    <th className="py-1.5 pr-3 font-semibold">Source</th>
                    <th className="py-1.5 pr-3 font-semibold">Licence</th>
                    <th className="py-1.5 pr-3 font-semibold">Consultée le</th>
                    <th className="py-1.5 font-semibold">État</th>
                  </tr>
                </thead>
                <tbody>
                  {result.sources.map((source) => (
                    <tr key={source.name} className="border-b border-emeraldDeep/5 last:border-0">
                      <td className="py-1.5 pr-3">
                        <a href={source.url} target="_blank" rel="noreferrer" className="text-emeraldDeep underline underline-offset-2">
                          {source.name}
                        </a>
                      </td>
                      <td className="py-1.5 pr-3">{source.licence}</td>
                      <td className="py-1.5 pr-3">{formatDate(source.retrieved_at)}</td>
                      <td className="py-1.5">
                        <StatusBadge ok={source.status === "OK"} label={source.status === "OK" ? "Reçue" : "Indisponible"} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <ul className="space-y-1 text-[11px] text-obsidianInk/60 list-disc pl-4">
              {result.limits.map((limit) => (
                <li key={limit}>{limit}</li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
}
