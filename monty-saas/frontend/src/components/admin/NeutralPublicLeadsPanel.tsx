"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Inbox, RefreshCw, ShieldAlert } from "lucide-react";
import { montyApi } from "@/lib/api-client";
import type { PublicInboundLead } from "@/lib/types";

interface EligibleAgency {
  id: string;
  name: string;
  city: string;
  country_code: string;
}

export function NeutralPublicLeadsPanel() {
  const [leads, setLeads] = useState<PublicInboundLead[]>([]);
  const [agencies, setAgencies] = useState<EligibleAgency[]>([]);
  const [selectedAgency, setSelectedAgency] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [assigningId, setAssigningId] = useState<string | null>(null);
  const [forbidden, setForbidden] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await montyApi.listNeutralPublicLeads();
      setLeads(res.leads);
      setAgencies(res.agencies);
      setForbidden(false);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Chargement impossible.";
      setForbidden(message.includes("403"));
      if (!message.includes("403")) setError(message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function handleAssign(lead: PublicInboundLead) {
    const agencyId = selectedAgency[lead.id];
    if (!agencyId) {
      setError("Sélectionnez une agence habilitée avant d'attribuer la demande.");
      return;
    }
    setAssigningId(lead.id);
    setError(null);
    setNotice(null);
    try {
      await montyApi.assignNeutralPublicLead(lead.id, agencyId);
      setLeads((prev) => prev.filter((item) => item.id !== lead.id));
      setNotice("Demande attribuée : le contact et la tâche de suivi ont été créés dans l'agence.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Attribution impossible.");
    } finally {
      setAssigningId(null);
    }
  }

  if (forbidden) {
    return (
      <section className="rounded-2xl bg-ivoryCard border border-borderSubtle p-5 text-xs text-slateMuted">
        <p className="font-bold text-emeraldDeep flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-goldAntique" />
          Demandes publiques neutres
        </p>
        <p className="mt-1">Vue et attribution réservées aux administrateurs plateforme.</p>
      </section>
    );
  }

  return (
    <section className="rounded-2xl bg-ivoryCard border border-borderSubtle p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="font-display font-bold text-base text-emeraldDeep flex items-center gap-2">
          <Inbox className="w-4 h-4 text-goldAntique" />
          Demandes publiques neutres ({leads.length})
        </h3>
        <button
          type="button"
          onClick={load}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-borderSubtle font-semibold text-emeraldDeep hover:border-emeraldDeep disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
          Actualiser
        </button>
      </div>

      <p className="text-slateMuted">
        Ces demandes n&apos;ont pas été routées automatiquement. Attribuez-les uniquement à une agence ayant activé
        l&apos;acceptation des prospects publics.
      </p>

      {error && <div className="rounded-xl bg-amber-50 border border-amber-300 px-3 py-2 text-amber-950">{error}</div>}
      {notice && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-300 px-3 py-2 text-emerald-950">{notice}</div>
      )}

      {leads.length === 0 && !loading ? (
        <p className="text-slateMuted">Aucune demande neutre en attente.</p>
      ) : (
        <div className="space-y-2">
          {leads.map((lead) => (
            <article key={lead.id} className="rounded-xl bg-ivoryWarm border border-borderSubtle p-3.5 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="font-bold text-emeraldDeep">
                    {lead.lead_kind} • {lead.full_name || lead.email}
                  </p>
                  <p className="text-slateMuted">
                    {lead.city || "Ville non renseignée"} • {lead.email} • {lead.created_at.slice(0, 10)}
                  </p>
                </div>
                <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 font-bold text-[10px]">
                  NON ATTRIBUÉE
                </span>
              </div>
              <p className="text-slateMuted">
                Budget {lead.budget_euro.toLocaleString("fr-FR")} € • {lead.min_rooms}+ pièces •{" "}
                {lead.max_travel_minutes} min {lead.search_transport_mode}
                {lead.property_title ? ` • ${lead.property_title}` : ""}
              </p>
              {lead.notes && <p className="text-obsidianInk/80">{lead.notes}</p>}
              <div className="flex flex-col sm:flex-row sm:items-center gap-2">
                <select
                  value={selectedAgency[lead.id] ?? ""}
                  onChange={(e) =>
                    setSelectedAgency((prev) => ({ ...prev, [lead.id]: e.target.value }))
                  }
                  className="flex-1 rounded-lg border border-borderSubtle bg-white px-3 py-2"
                >
                  <option value="">Sélectionner une agence habilitée…</option>
                  {agencies.map((agency) => (
                    <option key={agency.id} value={agency.id}>
                      {agency.name} — {agency.city} ({agency.country_code})
                    </option>
                  ))}
                </select>
                <button
                  type="button"
                  onClick={() => handleAssign(lead)}
                  disabled={assigningId === lead.id || !selectedAgency[lead.id]}
                  className="px-3 py-2 rounded-lg bg-emeraldDeep text-goldChampagne font-bold disabled:opacity-50"
                >
                  {assigningId === lead.id ? "Attribution…" : "Attribuer"}
                </button>
              </div>
            </article>
          ))}
        </div>
      )}

      {agencies.length === 0 && leads.length > 0 && (
        <p className="text-amber-900">
          Aucune agence n&apos;a encore activé l&apos;acceptation des prospects publics : aucune attribution n&apos;est
          possible pour l&apos;instant.
        </p>
      )}
    </section>
  );
}
