"use client";

import React, { useEffect, useState } from "react";
import {
  Building2,
  CalendarCheck,
  CheckCircle2,
  GitCompareArrows,
  Handshake,
  Plus,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import { NotariesAndRnicPanel } from "@/components/legal/NotariesAndRnicPanel";
import { MontyPriceGauge } from "@/components/price-index/MontyPriceGauge";
import { hasInMemoryAccessToken, montyApi } from "@/lib/api-client";
import type {
  CrmContact,
  DealScoreResult,
  DvfComparableInput,
  DvfValuationResult,
  MatchingCalculationResult,
  MontyPriceIndexResult,
  PortfolioProperty,
  PortfolioTransaction,
  PortfolioVisit,
  SaleTimelineEstimate,
  TransactionStage,
  UnifiedAgendaItem,
  VisitStatus,
} from "@/lib/types";

type PipelineTab = "properties" | "matching" | "visits" | "transactions";

// Jeu de comparables de DÉMONSTRATION (valeurs synthétiques). Utilisé uniquement lorsque
// l'utilisateur active explicitement le mode démonstration ; jamais présenté comme un DVF réel.
const DEMO_DVF_COMPARABLES: DvfComparableInput[] = Array.from({ length: 16 }, (_, idx) => ({
  mutation_id: `dvf-2025-${idx + 1}`,
  date_mutation: `2025-0${(idx % 9) + 1}-14`,
  year: 2025,
  price_euro: (5150 + (idx % 4) * 140) * (72 + (idx % 3) * 6),
  surface_m2: 72 + (idx % 3) * 6,
  property_type: "Appartement",
  distance_meters: 45 + idx * 18,
}));

export function PortfolioMatchingPipelinePanel({
  initialTab = "properties",
}: {
  initialTab?: PipelineTab;
}) {
  const [tab, setTab] = useState<PipelineTab>(initialTab);
  const [storageMode, setStorageMode] = useState<"api" | "local">("local");
  const [persistence, setPersistence] = useState<"postgresql" | "memory" | "unknown">("unknown");
  const [properties, setProperties] = useState<PortfolioProperty[]>([]);
  const [selectedPropId, setSelectedPropId] = useState<string>("");

  // Création nouveau bien
  const [showAddProperty, setShowAddProperty] = useState(false);
  const [newPropTitle, setNewPropTitle] = useState("");
  const [newPropSector, setNewPropSector] = useState("");
  const [newPropKind, setNewPropKind] = useState("Appartement");
  const [newPropPrice, setNewPropPrice] = useState(0);
  const [newPropSurface, setNewPropSurface] = useState(0);
  const [newPropBedrooms, setNewPropBedrooms] = useState(0);
  const [newPropRooms, setNewPropRooms] = useState(3);
  const [newPropDpe, setNewPropDpe] = useState("NC");
  const [newPropMandate, setNewPropMandate] = useState<"EXCLUSIF" | "SIMPLE">("EXCLUSIF");

  // DVF V2, MON-AGENT Price Index & Délai de vente
  const [dvfResult, setDvfResult] = useState<DvfValuationResult | null>(null);
  const [priceIndexResult, setPriceIndexResult] = useState<MontyPriceIndexResult | null>(null);
  const [timelineResult, setTimelineResult] = useState<(SaleTimelineEstimate & { warnings?: string[] }) | null>(null);

  // Matching Acquéreur ↔ Bien
  const [buyerContacts, setBuyerContacts] = useState<CrmContact[]>([]);
  const [selectedBuyerId, setSelectedBuyerId] = useState("");
  const [matchResult, setMatchResult] = useState<MatchingCalculationResult | null>(null);
  const [dealScore, setDealScore] = useState<DealScoreResult | null>(null);

  // Visites & Transactions
  const [visits, setVisits] = useState<PortfolioVisit[]>([]);
  const [newVisitBuyer, setNewVisitBuyer] = useState("");
  const [newVisitDate, setNewVisitDate] = useState("");

  const [transactions, setTransactions] = useState<PortfolioTransaction[]>([]);
  const [showAddTx, setShowAddTx] = useState(false);
  const [newTxBuyer, setNewTxBuyer] = useState("");
  const [newTxOffer, setNewTxOffer] = useState(390000);
  const [newTxDate, setNewTxDate] = useState("2026-12-28");
  const [agendaItems, setAgendaItems] = useState<UnifiedAgendaItem[]>([]);
  const [notaryTxTarget, setNotaryTxTarget] = useState<PortfolioTransaction | null>(null);

  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);
  // Les comparables de démonstration ne sont jamais utilisés implicitement : l'utilisateur
  // doit activer explicitement ce mode, sinon le calcul est refusé faute de données DVF réelles.
  const [useDemoComparables, setUseDemoComparables] = useState(false);

  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);

  async function refreshPortfolio() {
    if (!hasInMemoryAccessToken()) {
      setStorageMode("local");
      return;
    }
    try {
      const [pRes, vRes, tRes, agRes, buyerRes] = await Promise.all([
        montyApi.listPortfolioProperties(),
        montyApi.listPortfolioVisits(),
        montyApi.listPortfolioTransactions(),
        montyApi.getUnifiedAgenda().catch(() => ({ count: 0, items: [] as UnifiedAgendaItem[] })),
        montyApi.listCrmContacts({ role: "BUYER" }).catch(() => ({ count: 0, contacts: [] as CrmContact[] })),
      ]);
      setProperties(pRes.properties);
      setBuyerContacts(buyerRes.contacts);
      if (buyerRes.contacts.length > 0 && !buyerRes.contacts.some((buyer) => buyer.id === selectedBuyerId)) setSelectedBuyerId(buyerRes.contacts[0].id);
      if (pRes.properties.length > 0 && !pRes.properties.some((p) => p.id === selectedPropId)) {
        setSelectedPropId(pRes.properties[0].id);
      }
      setVisits(vRes.visits);
      setTransactions(tRes.transactions);
      setAgendaItems(agRes.items);
      setStorageMode("api");
      const health = await montyApi.health().catch(() => null);
      setPersistence(
        health?.storage_mode === "postgresql_rls"
          ? "postgresql"
          : health?.storage_mode === "in_memory_fallback"
            ? "memory"
            : "unknown",
      );
    } catch {
      setStorageMode("local");
    }
  }

  useEffect(() => {
    refreshPortfolio();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const selectedProp = properties.find((p) => p.id === selectedPropId) ?? properties[0] ?? null;
  const selectedBuyer = buyerContacts.find((buyer) => buyer.id === selectedBuyerId) ?? null;

  async function handleCreateProperty(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    setInfoMsg(null);
    if (newPropTitle.trim().length < 3 || !newPropSector.trim() || newPropPrice < 10_000 || newPropSurface < 5) {
      setErrorMsg("Renseignez un titre (≥ 3 car.), un secteur, un prix (≥ 10 000 €) et une surface (≥ 5 m²).");
      return;
    }
    setLoading(true);
    try {
      if (!hasInMemoryAccessToken()) {
        setErrorMsg("Session Pro requise : connectez-vous depuis le Dashboard pour enregistrer ce mandat via l'API.");
        return;
      }
      const created = await montyApi.createPortfolioProperty({
        title: newPropTitle.trim(),
        sector: newPropSector.trim(),
        property_type: newPropKind,
        price: newPropPrice,
        surface: newPropSurface,
        bedrooms: newPropBedrooms,
        rooms: newPropRooms,
        dpe: newPropDpe,
        mandate: newPropMandate,
        docs_ratio: 0.75,
      });
      setProperties((prev) => [created, ...prev]);
      setSelectedPropId(created.id);
      setStorageMode("api");
      setInfoMsg(`Bien « ${created.title} » enregistré en base PostgreSQL RLS.`);
      setNewPropTitle("");
      setShowAddProperty(false);
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Impossible d'enregistrer le bien sur l'API backend."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleRunScoreMonty() {
    if (!selectedProp) return;
    if (!useDemoComparables) {
      setErrorMsg(
        "Données DVF réelles indisponibles pour ce bien : aucun jeu de comparables vérifié n'est " +
          "synchronisé. Synchronisez le cache DVF (code postal) ou activez explicitement le mode " +
          "démonstration — aucune estimation n'est produite à partir de données fictives par défaut."
      );
      return;
    }
    setErrorMsg(null);
    setLoading(true);
    try {
      const dvf = await montyApi.calculateDvf({
        comparables: DEMO_DVF_COMPARABLES,
        property_kind: selectedProp.property_type,
        surface_m2: selectedProp.surface,
        dpe: selectedProp.dpe,
        condition_label: "Bon état",
        provided_docs_ratio: selectedProp.docs_ratio,
      });
      setDvfResult(dvf);
      const tl = await montyApi.calculateSaleTimeline({
        sector_name: selectedProp.sector,
        property_kind: selectedProp.property_type,
        asking_price_euro: selectedProp.price,
        surface_m2: selectedProp.surface,
        dpe: selectedProp.dpe,
        condition_label: "Bon état",
        dvf_price_m2: dvf.adjusted_price_m2,
        dvf_count: dvf.comparables_used_count,
        photo_count: 10,
        provided_docs_ratio: selectedProp.docs_ratio,
        mandate_type: selectedProp.mandate,
      });
      setTimelineResult(tl);
      const pi = await montyApi.evaluatePriceIndex({
        target_ref: selectedProp.id,
        title: selectedProp.title,
        city: selectedProp.sector.split(" ")[0] || "Lyon",
        sector_label: selectedProp.sector,
        property_kind: selectedProp.property_type,
        asking_price_euro: selectedProp.price,
        surface_m2: selectedProp.surface,
        dpe: selectedProp.dpe,
        condition_label: "Bon état",
        comparables: DEMO_DVF_COMPARABLES,
      });
      setPriceIndexResult(pi);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Connectez une session Pro pour calculer le Score MON-AGENT DVF.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRunMatching() {
    if (!selectedProp) return;
    setErrorMsg(null);
    setDealScore(null);
    setLoading(true);
    try {
      if (!selectedBuyer) {
        setErrorMsg("Sélectionnez un acquéreur enregistré dans le CRM pour lancer le matching.");
        return;
      }
      const criteria = selectedBuyer.search_criteria ?? {};
      const budgetMax = criteria.max_budget_euro ?? selectedBuyer.budget_euro;
      if (budgetMax < 10_000) {
        setErrorMsg("Renseignez un budget maximum dans la fiche CRM de cet acquéreur avant le matching.");
        return;
      }
      const res = await montyApi.calculateMatching({
        price: selectedProp.price,
        sector: selectedProp.sector,
        property_type: selectedProp.property_type,
        surface: selectedProp.surface,
        bedrooms: selectedProp.bedrooms,
        rooms: selectedProp.rooms,
        dpe: selectedProp.dpe,
        buyer_budget_min: criteria.min_budget_euro ?? 0,
        buyer_budget_max: budgetMax,
        buyer_sectors: criteria.sectors?.length ? criteria.sectors : [],
        buyer_property_type: criteria.property_types?.[0] ?? "",
        buyer_property_types: criteria.property_types ?? [],
        buyer_min_surface: criteria.min_surface_m2 ?? 0,
        buyer_max_surface: criteria.max_surface_m2,
        buyer_min_rooms: criteria.min_rooms ?? 0,
        buyer_max_rooms: criteria.max_rooms,
        buyer_min_bedrooms: criteria.min_bedrooms ?? 0,
        buyer_max_bedrooms: criteria.max_bedrooms,
        buyer_essential_criteria: criteria.essential_criteria ?? [],
      });
      setMatchResult(res);

      const market = priceIndexResult?.comparables;
      const marketIsSynthetic = Boolean(priceIndexResult?.is_synthetic ?? market?.is_synthetic);
      const hasMarket = Boolean(market && market.median_price_m2 > 0 && !marketIsSynthetic);
      const deal = await montyApi.computeDealScore({
        budget_max: budgetMax,
        budget_min: criteria.min_budget_euro ?? 0,
        sectors: criteria.sectors?.length ? criteria.sectors : [],
        property_types: criteria.property_types ?? [],
        min_surface: criteria.min_surface_m2 ?? 0,
        max_surface: criteria.max_surface_m2,
        min_rooms: criteria.min_rooms ?? 0,
        max_rooms: criteria.max_rooms,
        min_bedrooms: criteria.min_bedrooms ?? 0,
        max_bedrooms: criteria.max_bedrooms,
        essential_criteria: criteria.essential_criteria ?? [],
        price: selectedProp.price,
        surface: selectedProp.surface,
        rooms: selectedProp.rooms,
        bedrooms: selectedProp.bedrooms,
        property_type: selectedProp.property_type,
        sector: selectedProp.sector,
        city: selectedProp.sector.split(" ")[0] ?? "",
        dpe: selectedProp.dpe,
        ...(hasMarket
          ? {
              market_median_price_m2: market!.median_price_m2,
              market_comparables: market!.comparables_retained_count,
              market_data_is_live: Boolean(priceIndexResult?.data_is_live ?? market!.data_is_live),
              market_freshness_days: priceIndexResult?.data_freshness_days ?? undefined,
              market_source: market!.source_label,
            }
          : { market_is_synthetic: marketIsSynthetic }),
      });
      setDealScore(deal);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Connectez une session Pro pour exécuter le Matching.");
    } finally {
      setLoading(false);
    }
  }

  async function handleAddVisit(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedProp || !newVisitBuyer.trim() || !newVisitDate.trim()) return;
    setErrorMsg(null);
    setInfoMsg(null);
    if (!hasInMemoryAccessToken()) {
      setErrorMsg("Session Pro requise pour planifier et persister une visite dans le pipeline agence.");
      return;
    }
    try {
      const created = await montyApi.createPortfolioVisit({
        property_id: selectedProp.id,
        buyer_name: newVisitBuyer.trim(),
        date_label: newVisitDate.trim(),
        feedback: "Créneau confirmé depuis le cockpit.",
      });
      setVisits((prev) => [created, ...prev]);
      setStorageMode("api");
      setInfoMsg(`Visite enregistrée pour ${created.buyer_name}.`);
      setNewVisitBuyer("");
      setNewVisitDate("");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Erreur lors de l'enregistrement de la visite.");
    }
  }

  async function handleToggleVisitStatus(visit: PortfolioVisit) {
    if (!hasInMemoryAccessToken()) {
      setErrorMsg("Session Pro requise pour modifier le statut d'une visite.");
      return;
    }
    const previousStatus = visit.status;
    const nextStatus: VisitStatus = visit.status === "PLANIFIEE" ? "REALISEE" : "PLANIFIEE";
    setErrorMsg(null);
    setVisits((prev) => prev.map((v) => (v.id === visit.id ? { ...v, status: nextStatus } : v)));
    try {
      const updated = await montyApi.updatePortfolioVisitStatus(visit.id, { status: nextStatus });
      setVisits((prev) => prev.map((v) => (v.id === visit.id ? updated : v)));
    } catch (err) {
      setVisits((prev) => prev.map((v) => (v.id === visit.id ? { ...v, status: previousStatus } : v)));
      setErrorMsg(err instanceof Error ? err.message : "Impossible de mettre à jour le statut de la visite.");
    }
  }

  async function handleCreateTransaction(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedProp || !newTxBuyer.trim() || newTxOffer < 10_000) return;
    setErrorMsg(null);
    setInfoMsg(null);
    if (!hasInMemoryAccessToken()) {
      setErrorMsg("Session Pro requise pour ouvrir une offre / transaction en base.");
      return;
    }
    try {
      const created = await montyApi.createPortfolioTransaction({
        property_id: selectedProp.id,
        buyer_name: newTxBuyer.trim(),
        offer_euro: newTxOffer,
        stage: "OFFRE",
        notary_target_date: newTxDate,
      });
      setTransactions((prev) => [created, ...prev]);
      setStorageMode("api");
      setInfoMsg(`Transaction créée sur « ${created.property_title} ».`);
      setNewTxBuyer("");
      setShowAddTx(false);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Impossible de créer la transaction.");
    }
  }

  async function handleUpdateStage(tx: PortfolioTransaction, stage: TransactionStage) {
    if (!hasInMemoryAccessToken()) {
      setErrorMsg("Session Pro requise pour faire évoluer l'étape d'une transaction.");
      return;
    }
    const previousStage = tx.stage;
    setErrorMsg(null);
    setTransactions((prev) => prev.map((item) => (item.id === tx.id ? { ...item, stage } : item)));
    try {
      const updated = await montyApi.updatePortfolioTransactionStage(tx.id, stage);
      setTransactions((prev) => prev.map((item) => (item.id === tx.id ? updated : item)));
    } catch (err) {
      setTransactions((prev) => prev.map((item) => (item.id === tx.id ? { ...item, stage: previousStage } : item)));
      setErrorMsg(err instanceof Error ? err.message : "Impossible de mettre à jour l'étape de transaction.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="rounded-2xl bg-emeraldDeep text-ivoryWarm p-5 border border-goldAntique/40 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <p className="text-xs uppercase tracking-widest text-goldChampagne font-semibold">
            Portefeuille Biens • Score MON-AGENT DVF V2 • Matching • Visites • Transactions (
            {storageMode !== "api"
              ? "Non connecté — aucune donnée affichée"
              : persistence === "postgresql"
                ? "Persistance PostgreSQL RLS"
                : persistence === "memory"
                  ? "API connectée — stockage mémoire non persistant"
                  : "API connectée — persistance non vérifiée"})
          </p>
          <h2 className="font-display text-2xl font-bold mt-1">
            Pilotage Commercial &amp; Pipeline Mandats
          </h2>
        </div>
        <div className="flex flex-wrap gap-2 text-xs">
          {(
            [
              ["properties", "Biens & Score MON-AGENT", Building2],
              ["matching", "Matching", GitCompareArrows],
              ["visits", "Visites", CalendarCheck],
              ["transactions", "Transactions", Handshake],
            ] as const
          ).map(([key, label, Icon]) => (
            <button
              key={key}
              type="button"
              onClick={() => setTab(key)}
              className={`inline-flex items-center gap-1.5 px-3 py-2 min-h-[40px] rounded-xl font-semibold ${
                tab === key ? "bg-goldChampagne text-emeraldDeep" : "bg-emeraldSurface text-ivoryWarm"
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              {label}
            </button>
          ))}
        </div>
      </div>

      {errorMsg && (
        <div className="rounded-xl bg-amber-50 border border-amber-300 px-4 py-3 text-xs text-amber-900">
          {errorMsg}
        </div>
      )}

      {infoMsg && (
        <div className="rounded-xl bg-emerald-50 border border-emerald-300 px-4 py-3 text-xs text-emerald-950 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-700 shrink-0" />
          <span>{infoMsg}</span>
        </div>
      )}

      {/* Sélecteur de bien actif + bouton ajout mandat */}
      <div className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs font-bold uppercase tracking-wider text-slateMuted">
            Portefeuille actif ({properties.length} bien{properties.length > 1 ? "s" : ""})
          </p>
          <button
            type="button"
            onClick={() => setShowAddProperty((v) => !v)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-emeraldDeep text-goldChampagne text-xs font-bold hover:bg-emeraldMid"
          >
            <Plus className="w-3.5 h-3.5" />
            Ajouter un bien / mandat
          </button>
        </div>

        {showAddProperty && (
          <form
            onSubmit={handleCreateProperty}
            className="rounded-2xl bg-ivoryCard border border-goldAntique/40 p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs"
          >
            <input
              type="text"
              value={newPropTitle}
              onChange={(e) => setNewPropTitle(e.target.value)}
              placeholder="Titre (ex: T3 Terrasse Confluence)"
              className="rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2 sm:col-span-2"
            />
            <input
              type="text"
              value={newPropSector}
              onChange={(e) => setNewPropSector(e.target.value)}
              placeholder="Secteur"
              className="rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2"
            />
            <select
              value={newPropKind}
              onChange={(e) => setNewPropKind(e.target.value)}
              className="rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2"
            >
              <option value="Appartement">Appartement</option>
              <option value="Maison">Maison</option>
            </select>
            <input
              type="number"
              value={newPropPrice || ""}
              onChange={(e) => setNewPropPrice(Number(e.target.value) || 0)}
              placeholder="Prix (€)"
              className="rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2"
            />
            <input
              type="number"
              value={newPropSurface || ""}
              onChange={(e) => setNewPropSurface(Number(e.target.value) || 0)}
              placeholder="Surface (m²)"
              className="rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2"
            />
            <input
              type="number"
              min={1}
              max={30}
              value={newPropRooms}
              onChange={(e) => setNewPropRooms(Number(e.target.value) || 1)}
              placeholder="Pièces totales"
              className="rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2"
            />
            <input
              type="number"
              min={0}
              max={20}
              value={newPropBedrooms || ""}
              onChange={(e) => setNewPropBedrooms(Number(e.target.value) || 0)}
              placeholder="Chambres"
              className="rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2"
            />
            <div className="flex gap-2">
              <select
                value={newPropDpe}
                onChange={(e) => setNewPropDpe(e.target.value)}
                className="w-20 rounded-xl border border-borderSubtle bg-ivoryWarm px-2 py-2"
              >
                <option value="NC">DPE non communiqué</option>
                {["A", "B", "C", "D", "E", "F", "G"].map((d) => (
                  <option key={d} value={d}>
                    DPE {d}
                  </option>
                ))}
              </select>
              <select
                value={newPropMandate}
                onChange={(e) => setNewPropMandate(e.target.value as "EXCLUSIF" | "SIMPLE")}
                className="flex-1 rounded-xl border border-borderSubtle bg-ivoryWarm px-2 py-2"
              >
                <option value="EXCLUSIF">Mandat Exclusif</option>
                <option value="SIMPLE">Mandat Simple</option>
              </select>
            </div>
            <div className="sm:col-span-2 lg:col-span-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowAddProperty(false)}
                className="px-3 py-2 rounded-xl border border-borderSubtle font-semibold"
              >
                Annuler
              </button>
              <button
                type="submit"
                disabled={loading}
                className="px-4 py-2 rounded-xl bg-emeraldDeep text-goldChampagne font-bold disabled:opacity-50"
              >
                Enregistrer ce bien
              </button>
            </div>
          </form>
        )}

        {properties.length === 0 ? (
          <div className="rounded-2xl bg-ivoryCard border border-borderSubtle p-5 text-xs text-slateMuted">
            Aucun bien enregistré dans ce portefeuille d&apos;agence. Ajoutez votre premier mandat ci-dessus.
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {properties.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => setSelectedPropId(p.id)}
                className={`text-left p-4 rounded-2xl border transition ${
                  selectedProp?.id === p.id
                    ? "bg-ivoryCard border-emeraldDeep ring-2 ring-emeraldDeep/20"
                    : "bg-ivoryCard border-borderSubtle hover:border-emeraldMid"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-display font-bold text-sm text-emeraldDeep">{p.title}</span>
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-emeraldDeep/10 text-emeraldDeep">
                    Mandat {p.mandate}
                  </span>
                </div>
                <p className="text-xs text-slateMuted mt-1">
                  {p.sector} • {p.surface} m² • {p.bedrooms} ch. • DPE {p.dpe} •{" "}
                  <strong className="text-obsidianInk">{p.price.toLocaleString("fr-FR")} €</strong>
                </p>
              </button>
            ))}
          </div>
        )}
      </div>

      {tab === "properties" && selectedProp && (
        <div className="rounded-2xl bg-ivoryCard border border-borderSubtle p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h3 className="font-display font-bold text-base text-emeraldDeep flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-goldAntique" />
              Score MON-AGENT DVF V2 — {selectedProp.title}
            </h3>
            <button
              type="button"
              disabled={loading}
              onClick={handleRunScoreMonty}
              className="px-4 py-2.5 min-h-[44px] rounded-xl bg-emeraldDeep text-goldChampagne text-xs font-bold hover:bg-emeraldMid disabled:opacity-50"
            >
              {loading ? "Analyse DVF..." : "Calculer Score MON-AGENT DVF V2"}
            </button>
          </div>

          <div className="rounded-lg border border-borderSubtle bg-ivoryWarm px-3 py-2 space-y-2">
            <label className="flex items-start gap-2 text-[11px] text-slateMuted">
              <input
                type="checkbox"
                checked={useDemoComparables}
                onChange={(e) => setUseDemoComparables(e.target.checked)}
                className="mt-0.5"
              />
              <span>
                Activer le mode démonstration (16 comparables DVF synthétiques) — aucune donnée DVF réelle n&apos;est utilisée.
              </span>
            </label>
            {useDemoComparables ? (
              <p className="text-[11px] rounded-lg bg-amber-50 border border-amber-300 text-amber-900 px-3 py-2">
                Données simulées : ce calcul utilise 16 comparables DVF de démonstration (valeurs synthétiques) et non le
                flux DVF réel. Résultat non contractuel.
              </p>
            ) : (
              <p className="text-[11px] rounded-lg bg-rose-50 border border-rose-300 text-rose-900 px-3 py-2">
                Aucune donnée DVF réelle n&apos;est disponible pour ce bien. Le calcul est refusé par défaut afin de ne
                jamais présenter une donnée fictive comme réelle.
              </p>
            )}
          </div>

          {dvfResult && (
            <div className="space-y-4">
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
                <div className="rounded-xl bg-emeraldDeep text-ivoryWarm p-3.5">
                  <p className="text-ivoryWarm/70">Estimation médiane</p>
                  <p className="text-lg font-bold text-goldChampagne">
                    {dvfResult.estimated_mid_euro.toLocaleString("fr-FR")} €
                  </p>
                  <p className="text-[11px] text-ivoryWarm/70">
                    {dvfResult.estimated_low_euro.toLocaleString("fr-FR")} – {dvfResult.estimated_high_euro.toLocaleString("fr-FR")} €
                  </p>
                </div>
                <div className="rounded-xl bg-ivoryWarm border border-borderSubtle p-3.5">
                  <p className="text-slateMuted">Indice de confiance</p>
                  <p className="text-lg font-bold text-emeraldDeep">{dvfResult.confidence_index} / 100</p>
                  <p className="text-[11px] text-slateMuted">{dvfResult.confidence_label}</p>
                </div>
                <div className="rounded-xl bg-ivoryWarm border border-borderSubtle p-3.5">
                  <p className="text-slateMuted">Échantillon DVF retenu</p>
                  <p className="text-lg font-bold text-emeraldDeep">{dvfResult.comparables_used_count} ventes</p>
                  <p className="text-[11px] text-slateMuted">
                    {dvfResult.outliers_removed_count} aberrantes exclues (IQR)
                  </p>
                </div>
                <div className="rounded-xl bg-ivoryWarm border border-borderSubtle p-3.5">
                  <p className="text-slateMuted">Fraîcheur DVF</p>
                  <p className="text-sm font-bold text-emeraldDeep">{dvfResult.data_date}</p>
                  <p className="text-[11px] text-slateMuted">
                    {dvfResult.expanded_to_neighbor_sector ? "Secteur élargi (< 15)" : "Secteur direct (≥ 15)"}
                  </p>
                </div>
              </div>
              {timelineResult && (
                <p className="text-xs rounded-xl bg-ivoryWarm border border-borderSubtle p-3">
                  <strong>Délai de vente estimé :</strong> {timelineResult.low_days} à {timelineResult.high_days} jours (probable {timelineResult.likely_days} j — {timelineResult.confidence_label}).
                </p>
              )}
              {priceIndexResult && <MontyPriceGauge result={priceIndexResult} />}
            </div>
          )}
        </div>
      )}

      {tab === "matching" && selectedProp && (
        <div className="rounded-2xl bg-ivoryCard border border-borderSubtle p-5 space-y-4">
          <h3 className="font-display font-bold text-base text-emeraldDeep flex items-center gap-2">
            <GitCompareArrows className="w-4 h-4 text-goldAntique" />
            Moteur Matching Acquéreur ↔ {selectedProp.title}
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <label className="block">
              <span className="font-semibold text-slateMuted">Acquéreur CRM</span>
              <select value={selectedBuyerId} onChange={(e) => setSelectedBuyerId(e.target.value)} className="mt-1 w-full rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2">
                <option value="">Sélectionner un acquéreur</option>
                {buyerContacts.map((buyer) => <option key={buyer.id} value={buyer.id}>{buyer.full_name} — {(buyer.search_criteria?.max_budget_euro ?? buyer.budget_euro).toLocaleString("fr-FR")} €</option>)}
              </select>
            </label>
            <div className="rounded-xl border border-borderSubtle bg-ivoryWarm p-3">
              {selectedBuyer ? (
                <>
                  <p className="font-bold text-emeraldDeep">{selectedBuyer.full_name}</p>
                  <p>Secteurs : {selectedBuyer.search_criteria?.sectors?.join(", ") || "Non précisés"}</p>
                  <p>Types : {selectedBuyer.search_criteria?.property_types?.join(", ") || "Non précisés"}</p>
                  <p>Surface min. : {selectedBuyer.search_criteria?.min_surface_m2 ?? "—"} m²</p>
                  <p>Pièces : {selectedBuyer.search_criteria?.min_rooms ?? "—"} à {selectedBuyer.search_criteria?.max_rooms ?? "—"} · Chambres : {selectedBuyer.search_criteria?.min_bedrooms ?? "—"} à {selectedBuyer.search_criteria?.max_bedrooms ?? "—"}</p>
                  <p>Budget max. : {(selectedBuyer.search_criteria?.max_budget_euro ?? selectedBuyer.budget_euro).toLocaleString("fr-FR")} €</p>
                </>
              ) : (
                <p className="text-slateMuted">Aucun acquéreur sélectionné. Créez ou sélectionnez un acquéreur dans le CRM.</p>
              )}
            </div>
          </div>
          <button
            type="button"
            disabled={loading}
            onClick={handleRunMatching}
            className="px-4 py-2.5 min-h-[44px] rounded-xl bg-emeraldDeep text-goldChampagne text-xs font-bold hover:bg-emeraldMid disabled:opacity-50"
          >
            {loading ? "Scoring..." : "Calculer compatibilité API"}
          </button>

          {matchResult && (
            <div className="rounded-xl bg-ivoryWarm border border-borderSubtle p-4 space-y-2 text-xs">
              <p className="text-lg font-bold text-emeraldDeep">Score de compatibilité : {matchResult.score} / 100</p>
              <p className="text-emerald-800">
                <strong>Critères validés :</strong> {matchResult.matched_criteria.join(" • ") || "Aucun"}
              </p>
              {matchResult.incompatible_criteria.length > 0 && (
                <p className="text-red-800">
                  <strong>Points de vigilance :</strong> {matchResult.incompatible_criteria.join(" • ")}
                </p>
              )}
            </div>
          )}

          {dealScore && (
            <div className="rounded-xl bg-ivoryWarm border border-borderSubtle p-4 space-y-3 text-xs">
              <div className="flex flex-wrap items-baseline gap-2">
                <p className="text-lg font-bold text-emeraldDeep">
                  Deal Score : {dealScore.score} / 100 — {dealScore.grade}
                </p>
                <span className="rounded-full border border-borderSubtle px-2 py-0.5 text-[11px] font-semibold text-slateMuted">
                  Confiance {dealScore.confidence_label} ({Math.round(dealScore.confidence * 100)} %)
                </span>
                {!dealScore.is_reliable && (
                  <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
                    Indicatif
                  </span>
                )}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {dealScore.components.map((component) => (
                  <div key={component.key} className="rounded-lg border border-borderSubtle bg-ivoryCard p-2">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-emeraldDeep">{component.label}</span>
                      <span className="tabular-nums text-slateMuted">
                        {component.score === null ? "n/d" : `${Math.round(component.score)} / 100`}
                      </span>
                    </div>
                    <div className="mt-1 h-1.5 w-full rounded-full bg-ivoryWarm">
                      <div
                        className="h-1.5 rounded-full bg-emeraldDeep"
                        style={{ width: `${component.score === null ? 0 : Math.max(2, Math.min(100, component.score))}%` }}
                      />
                    </div>
                    {component.score === null && component.alerts[0] && (
                      <p className="mt-1 text-[11px] text-slateMuted">{component.alerts[0]}</p>
                    )}
                  </div>
                ))}
              </div>

              {dealScore.reasons.length > 0 && (
                <div className="text-emerald-800">
                  <strong>Éléments favorables :</strong>
                  <ul className="mt-1 list-disc pl-4 space-y-0.5">
                    {dealScore.reasons.slice(0, 5).map((reason) => <li key={reason}>{reason}</li>)}
                  </ul>
                </div>
              )}
              {dealScore.alerts.length > 0 && (
                <div className="text-red-800">
                  <strong>Points de vigilance :</strong>
                  <ul className="mt-1 list-disc pl-4 space-y-0.5">
                    {dealScore.alerts.slice(0, 5).map((alert) => <li key={alert}>{alert}</li>)}
                  </ul>
                </div>
              )}
              {dealScore.missing_data.length > 0 && (
                <p className="text-slateMuted">
                  <strong>Données manquantes :</strong> {dealScore.missing_data.join(" • ")}
                </p>
              )}
              <p className="text-[11px] text-slateMuted">
                Score calculé uniquement à partir des données disponibles pour ce bien et cet acquéreur.
                Aucune donnée de marché n&apos;est extrapolée lorsqu&apos;elle manque.
              </p>
            </div>
          )}
        </div>
      )}

      {tab === "visits" && (
        <div className="rounded-2xl bg-ivoryCard border border-borderSubtle p-5 space-y-4">
          <h3 className="font-display font-bold text-base text-emeraldDeep flex items-center gap-2">
            <CalendarCheck className="w-4 h-4 text-goldAntique" />
            Agenda &amp; Comptes-Rendus de Visites ({visits.length})
          </h3>
          {selectedProp && (
            <form onSubmit={handleAddVisit} className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-xs">
              <input
                type="text"
                value={newVisitBuyer}
                onChange={(e) => setNewVisitBuyer(e.target.value)}
                placeholder="Nom de l'acquéreur"
                className="rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2"
              />
              <input
                type="text"
                value={newVisitDate}
                onChange={(e) => setNewVisitDate(e.target.value)}
                placeholder="Date / créneau (ex: Vendredi 14h)"
                className="rounded-xl border border-borderSubtle bg-ivoryWarm px-3 py-2"
              />
              <button type="submit" className="px-3 py-2 rounded-xl bg-emeraldDeep text-goldChampagne font-bold">
                Planifier visite sur ce bien
              </button>
            </form>
          )}
          <div className="space-y-2 text-xs">
            {visits.length === 0 && (
              <p className="text-xs text-slateMuted rounded-xl border border-dashed border-borderSubtle bg-ivoryWarm p-4">
                Aucune visite enregistrée pour cette agence.
              </p>
            )}
            {visits.map((v) => (
              <div key={v.id} className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-xl bg-ivoryWarm border border-borderSubtle">
                <div>
                  <p className="font-bold text-emeraldDeep">{v.property_title} — {v.buyer_name}</p>
                  <p className="text-slateMuted">{v.date_label} • {v.feedback}</p>
                </div>
                <button
                  type="button"
                  onClick={() => handleToggleVisitStatus(v)}
                  className={`px-3 py-1 rounded-full font-semibold transition ${
                    v.status === "REALISEE"
                      ? "bg-emerald-100 text-emerald-900"
                      : "bg-emeraldDeep/10 text-emeraldDeep hover:bg-emeraldDeep/20"
                  }`}
                >
                  {v.status === "REALISEE" ? "REALISEE ✓" : `${v.status} (cliquer si réalisée)`}
                </button>
              </div>
            ))}
          </div>

          {agendaItems.length > 0 && (
            <div className="pt-4 border-t border-borderSubtle space-y-2 text-xs">
              <p className="font-bold text-emeraldDeep">
                Agenda Unifié Agence (Visites + Relances CRM + Échéances Notaire — {agendaItems.length})
              </p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {agendaItems.slice(0, 8).map((ag) => (
                  <div key={ag.id} className="rounded-xl bg-ivoryWarm border border-borderSubtle p-3 space-y-0.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="px-2 py-0.5 rounded bg-emeraldDeep text-goldChampagne text-[10px] font-bold">
                        {ag.kind}
                      </span>
                      <span className="text-[11px] font-mono text-slateMuted">{ag.date_iso}</span>
                    </div>
                    <p className="font-bold text-obsidianInk pt-1">{ag.title}</p>
                    <p className="text-slateMuted">{ag.subtitle}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {tab === "transactions" && (
        <div className="space-y-5">
          <div className="rounded-2xl bg-ivoryCard border border-borderSubtle p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-display font-bold text-base text-emeraldDeep flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-goldAntique" />
                Suivi Offres, Compromis &amp; Actes Notariés ({transactions.length})
              </h3>
              {selectedProp && (
                <button
                  type="button"
                  onClick={() => setShowAddTx((v) => !v)}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-emeraldDeep text-goldChampagne text-xs font-bold"
                >
                  <Plus className="w-3.5 h-3.5" />
                  Nouvelle offre / transaction
                </button>
              )}
            </div>
            {showAddTx && selectedProp && (
              <form
                onSubmit={handleCreateTransaction}
                className="grid grid-cols-1 sm:grid-cols-4 gap-2 text-xs p-3 rounded-xl bg-ivoryWarm border border-borderSubtle"
              >
                <input
                  type="text"
                  value={newTxBuyer}
                  onChange={(e) => setNewTxBuyer(e.target.value)}
                  placeholder="Acquéreur (ex: Claire Moreau)"
                  className="rounded-xl border border-borderSubtle bg-white px-3 py-2"
                />
                <input
                  type="number"
                  value={newTxOffer}
                  onChange={(e) => setNewTxOffer(Number(e.target.value) || 0)}
                  placeholder="Offre (€)"
                  className="rounded-xl border border-borderSubtle bg-white px-3 py-2"
                />
                <input
                  type="date"
                  value={newTxDate}
                  onChange={(e) => setNewTxDate(e.target.value)}
                  className="rounded-xl border border-borderSubtle bg-white px-3 py-2"
                />
                <button type="submit" className="px-3 py-2 rounded-xl bg-emeraldDeep text-goldChampagne font-bold">
                  Enregistrer l&apos;offre
                </button>
              </form>
            )}
            <div className="space-y-2.5 text-xs">
              {transactions.length === 0 && (
                <p className="text-xs text-slateMuted rounded-xl border border-dashed border-borderSubtle bg-ivoryWarm p-4">
                  Aucune offre ni transaction enregistrée pour cette agence.
                </p>
              )}
              {transactions.map((t) => (
                <div key={t.id} className="p-3.5 rounded-xl bg-ivoryWarm border border-borderSubtle flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="font-bold text-emeraldDeep">{t.property_title}</p>
                    <p className="text-slateMuted">
                      Acquéreur : {t.buyer_name} • Offre : <strong>{t.offer_euro.toLocaleString("fr-FR")} €</strong> • Objectif notaire : {t.notary_target_date || "À fixer"}
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    {(["OFFRE", "COMPROMIS", "ACTE"] as const).map((st) => (
                      <button
                        key={st}
                        type="button"
                        onClick={() => handleUpdateStage(t, st)}
                        className={`px-2.5 py-1 rounded-lg font-bold ${
                          t.stage === st ? "bg-emeraldDeep text-goldChampagne" : "bg-white border border-borderSubtle"
                        }`}
                      >
                        {t.stage === st && <CheckCircle2 className="w-3 h-3 inline mr-1" />}
                        {st}
                      </button>
                    ))}
                    <button
                      type="button"
                      onClick={() => setNotaryTxTarget((prev) => (prev?.id === t.id ? null : t))}
                      className="px-2.5 py-1 rounded-lg border border-goldAntique text-emeraldDeep bg-goldChampagne/20 font-bold hover:bg-goldChampagne/40"
                    >
                      {notaryTxTarget?.id === t.id ? "Masquer notaire" : "Transmettre au notaire"}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {notaryTxTarget && (
            <NotariesAndRnicPanel
              mode="pro"
              initialTab="notaries"
              prefillDossier={{
                dossierRef: `COMP-${notaryTxTarget.id.toUpperCase()}`,
                propertyTitle: notaryTxTarget.property_title,
                buyerName: notaryTxTarget.buyer_name,
                priceEuro: notaryTxTarget.offer_euro,
                targetDate: notaryTxTarget.notary_target_date,
                transactionId: notaryTxTarget.id,
                propertyId: notaryTxTarget.property_id,
              }}
            />
          )}
        </div>
      )}
    </div>
  );
}
