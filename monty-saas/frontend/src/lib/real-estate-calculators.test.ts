import { describe, expect, it } from "vitest";

import {
  computeCapitalGainLocal,
  computeHcsfLocal,
  computeIndicativeEstimationLocal,
  computeMonthlyPaymentLocal,
  computeNotaryFeesLocal,
  computePortugalAcquisitionLocal,
  computeRentalYieldLocal,
} from "./real-estate-calculators";

describe("computeMonthlyPaymentLocal", () => {
  const base = {
    price: 300_000,
    down_payment: 50_000,
    notary_rate_percent: 7.8,
    duration_years: 25,
    interest_rate_percent: 3.5,
    insurance_rate_percent: 0.3,
    monthly_income: 9_000,
    existing_credits: 0,
    monthly_charges: 0,
  };

  it("reproduit le barème notaire + mensualité + assurance", () => {
    const r = computeMonthlyPaymentLocal(base);
    expect(r.notary_fees).toBe(23_400);
    expect(r.total_project_cost).toBe(323_400);
    expect(r.borrowed_amount).toBe(273_400);
    expect(r.monthly_excl_insurance).toBe(1_369);
    expect(r.monthly_insurance).toBe(68);
    expect(r.monthly_incl_insurance).toBe(1_437);
    expect(r.total_credit_cost).toBe(157_716);
    expect(r.debt_ratio_percent).toBe(16);
    expect(r.scenario_25_years).toBe(1_437);
    expect(r.scenario_20_years).toBeGreaterThan(r.scenario_25_years);
    expect(r.real_monthly_housing_cost).toBe(1_437);
  });

  it("gère un taux zéro sans produire NaN", () => {
    const r = computeMonthlyPaymentLocal({
      ...base,
      interest_rate_percent: 0,
      insurance_rate_percent: 0,
    });
    expect(r.monthly_excl_insurance).toBe(Math.round(273_400 / 300));
    expect(Number.isNaN(r.monthly_incl_insurance)).toBe(false);
    expect(r.scenario_20_years).toBe(Math.round(273_400 / 240));
  });

  it("retourne des zéros quand l'apport couvre tout le projet", () => {
    const r = computeMonthlyPaymentLocal({ ...base, down_payment: 500_000 });
    expect(r.borrowed_amount).toBe(0);
    expect(r.monthly_excl_insurance).toBe(0);
    expect(r.monthly_incl_insurance).toBe(0);
    expect(r.total_credit_cost).toBe(0);
    expect(r.scenario_20_years).toBe(0);
  });

  it("déduit les crédits existants et les charges du reste à vivre", () => {
    const r = computeMonthlyPaymentLocal({ ...base, existing_credits: 400, monthly_charges: 250 });
    expect(r.debt_ratio_percent).toBe(20.4);
    expect(r.remainder_to_live).toBe(9_000 - 1_437 - 400 - 250);
    expect(r.real_monthly_housing_cost).toBe(1_437 + 250);
  });
});

describe("computeHcsfLocal", () => {
  const base = {
    monthly_net_income: 6_000,
    existing_monthly_credits: 300,
    down_payment: 80_000,
    duration_years: 25,
    interest_rate_percent: 3.5,
    insurance_rate_percent: 0.3,
    notary_rate_percent: 7.8,
    is_vefa_neuf: false,
  };

  it("applique la règle des 35 % et produit trois scénarios", () => {
    const r = computeHcsfLocal(base);
    expect(r.max_monthly_debt_total).toBe(2_100);
    expect(r.max_monthly_loan_payment).toBe(1_800);
    expect(r.is_hcsf_ratio_compliant).toBe(true);
    expect(r.is_hcsf_duration_compliant).toBe(true);
    expect(r.duration_scenarios).toHaveLength(3);
    expect(r.max_total_project_budget).toBe(r.max_borrowed_capital + 80_000);
  });

  it("refuse une durée > 25 ans hors VEFA mais l'accepte en VEFA", () => {
    const long = computeHcsfLocal({ ...base, duration_years: 27 });
    expect(long.is_hcsf_duration_compliant).toBe(false);
    const vefa = computeHcsfLocal({ ...base, duration_years: 27, is_vefa_neuf: true });
    expect(vefa.is_hcsf_duration_compliant).toBe(true);
  });

  it("annule la capacité d'emprunt quand les crédits saturent les 35 %", () => {
    const r = computeHcsfLocal({ ...base, monthly_net_income: 3_000, existing_monthly_credits: 1_200 });
    expect(r.max_monthly_loan_payment).toBe(0);
    expect(r.max_borrowed_capital).toBe(0);
    // Achat comptant : l'apport reste mobilisable, net des frais de notaire.
    expect(r.max_property_price_net).toBe(74_212);
    expect(r.max_total_project_budget).toBe(80_000);
  });

  it("borne la durée dans [5, 30] ans", () => {
    const tooShort = computeHcsfLocal({ ...base, duration_years: 1 });
    const tooLong = computeHcsfLocal({ ...base, duration_years: 45 });
    expect(tooShort.max_borrowed_capital).toBe(computeHcsfLocal({ ...base, duration_years: 5 }).max_borrowed_capital);
    expect(tooLong.max_borrowed_capital).toBe(computeHcsfLocal({ ...base, duration_years: 30 }).max_borrowed_capital);
  });
});

describe("computeNotaryFeesLocal", () => {
  it("applique le barème neuf réduit", () => {
    const neuf = computeNotaryFeesLocal({
      property_price: 300_000,
      is_neuf: true,
      department_code: "34",
      use_increased_dmto_if_applicable: true,
    });
    expect(neuf.dmto_taxes_euro).toBe(2_145);
    expect(neuf.notes[0]).toContain("Neuf / VEFA");
  });

  it("applique la hausse DMTO uniquement dans les départements tendus", () => {
    const hérault = computeNotaryFeesLocal({
      property_price: 300_000,
      is_neuf: false,
      department_code: "34",
      use_increased_dmto_if_applicable: true,
    });
    const creuse = computeNotaryFeesLocal({
      property_price: 300_000,
      is_neuf: false,
      department_code: "23",
      use_increased_dmto_if_applicable: true,
    });
    expect(hérault.dmto_taxes_euro).toBe(18_956);
    expect(creuse.dmto_taxes_euro).toBe(17_420);
    expect(hérault.total_notary_fees_euro).toBeGreaterThan(creuse.total_notary_fees_euro);
  });

  it("ignore la hausse DMTO si le drapeau est désactivé et borne les prix négatifs", () => {
    const r = computeNotaryFeesLocal({
      property_price: -50_000,
      is_neuf: false,
      department_code: "34",
      use_increased_dmto_if_applicable: false,
    });
    expect(r.property_price).toBe(0);
    expect(r.total_notary_fees_euro).toBe(1_215);
    expect(r.effective_rate_percent).toBe(0);
  });
});

describe("computeRentalYieldLocal", () => {
  const base = {
    purchase_price: 200_000,
    notary_fees: 15_000,
    works_cost: 10_000,
    monthly_rent_hc: 900,
    vacancy_months_per_year: 1,
    non_recoverable_charges_year: 1_200,
    property_tax_year: 900,
    management_fee_percent: 7,
    insurance_pno_gli_year: 300,
    monthly_loan_payment: 800,
    dpe: "D",
  };

  it("calcule rendements brut/net et cashflow", () => {
    const r = computeRentalYieldLocal(base);
    expect(r.total_investment_euro).toBe(225_000);
    expect(r.annual_gross_rent_euro).toBe(10_800);
    expect(r.annual_effective_rent_euro).toBe(9_900);
    expect(r.gross_yield_percent).toBe(4.8);
    expect(r.net_yield_percent).toBeCloseTo(3.03, 2);
    expect(r.monthly_cashflow_euro).toBe(Math.round(r.annual_net_rent_euro / 12 - 800));
  });

  it("signale l'interdiction de louer un DPE G", () => {
    const g = computeRentalYieldLocal({ ...base, dpe: "g" });
    expect(g.is_rentable_compliant_now).toBe(false);
    expect(g.dpe_regulatory_alert).toContain("interdit à la location depuis 2025");
    expect(computeRentalYieldLocal({ ...base, dpe: "F" }).is_rentable_compliant_now).toBe(true);
  });
});

describe("computeIndicativeEstimationLocal", () => {
  const base = {
    sector_name: "Montpellier (Occitanie)",
    property_kind: "Appartement",
    surface_m2: 70,
    dpe: "C",
    condition_label: "Bon état",
    has_terrace_or_garden: false,
    has_parking: false,
  };

  it("arrondit au pas de 500 € et encadre la valeur médiane", () => {
    const r = computeIndicativeEstimationLocal(base);
    expect(r.base_price_m2).toBe(4_150);
    expect(r.estimated_mid_euro % 500).toBe(0);
    expect(r.estimated_low_euro).toBeLessThan(r.estimated_mid_euro);
    expect(r.estimated_high_euro).toBeGreaterThan(r.estimated_mid_euro);
  });

  it("valorise extérieur + parking et pénalise un DPE G", () => {
    const plain = computeIndicativeEstimationLocal(base);
    const premium = computeIndicativeEstimationLocal({
      ...base,
      has_terrace_or_garden: true,
      has_parking: true,
    });
    const passoire = computeIndicativeEstimationLocal({ ...base, dpe: "G" });
    expect(premium.adjusted_price_m2).toBeGreaterThan(plain.adjusted_price_m2);
    expect(passoire.adjusted_price_m2).toBeLessThan(plain.adjusted_price_m2);
  });

  it("retombe sur un secteur par défaut si le secteur est inconnu", () => {
    const r = computeIndicativeEstimationLocal({ ...base, sector_name: "Atlantide" });
    expect(r.sector_name).toBe("Lyon (Auvergne-Rhône-Alpes)");
  });
});

describe("computeCapitalGainLocal", () => {
  const base = {
    purchase_price: 200_000,
    sale_price: 320_000,
    holding_years: 10,
    is_primary_residence: false,
    use_flat_acquisition_7_5_pct: false,
    use_flat_works_15_pct: false,
  };

  it("exonère la résidence principale", () => {
    const r = computeCapitalGainLocal({ ...base, is_primary_residence: true });
    expect(r.is_exempt).toBe(true);
    expect(r.total_tax_euro).toBe(0);
    expect(r.net_gain_after_tax_euro).toBe(120_000);
  });

  it("applique les abattements IR et PS à 10 ans de détention", () => {
    const r = computeCapitalGainLocal(base);
    expect(r.gross_capital_gain_euro).toBe(120_000);
    expect(r.ir_abatement_percent).toBe(30);
    expect(r.ps_abatement_percent).toBe(8.25);
    expect(r.income_tax_19_euro).toBe(15_960);
    expect(r.social_levies_17_2_euro).toBe(18_937);
    // Base IR 84 000 € > 50 000 € => surtaxe de 2 %
    expect(r.surtax_euro).toBe(1_680);
    expect(r.total_tax_euro).toBe(36_577);
  });

  it("exonère totalement après 30 ans et applique la surtaxe au-delà de 50 k€", () => {
    const longHold = computeCapitalGainLocal({ ...base, holding_years: 30 });
    expect(longHold.is_exempt).toBe(true);
    expect(longHold.total_tax_euro).toBe(0);

    const big = computeCapitalGainLocal({ ...base, sale_price: 700_000, holding_years: 6 });
    // 6 ans de détention => abattement IR de 6 % : 500 000 × 0,94
    expect(big.taxable_gain_ir_euro).toBe(470_000);
    expect(big.surtax_euro).toBe(9_400);
  });

  it("n'applique les forfaits travaux qu'au-delà de 5 ans", () => {
    const early = computeCapitalGainLocal({ ...base, use_flat_works_15_pct: true, holding_years: 4 });
    const late = computeCapitalGainLocal({ ...base, use_flat_works_15_pct: true, holding_years: 6 });
    expect(early.adjusted_purchase_price_euro).toBe(200_000);
    expect(late.adjusted_purchase_price_euro).toBe(230_000);
  });
});

describe("computePortugalAcquisitionLocal", () => {
  const base = {
    property_price_euro: 250_000,
    loan_amount_euro: 200_000,
    is_primary_residence_hpp: true,
    is_imt_jovem_eligible: false,
  };

  it("applique le barème IMT + Imposto do Selo", () => {
    const r = computePortugalAcquisitionLocal(base);
    expect(r.country_code).toBe("PT");
    expect(r.imt_euro).toBe(7_478);
    expect(r.imposto_selo_acquisition_euro).toBe(2_000);
    expect(r.imposto_selo_mortgage_euro).toBe(1_200);
    expect(r.total_budget_euro).toBe(r.property_price_euro + r.total_taxes_and_costs_euro);
  });

  it("exonère l'IMT Jovem sous le plafond et taxe le surplus au-delà", () => {
    const young = computePortugalAcquisitionLocal({
      ...base,
      is_imt_jovem_eligible: true,
    });
    expect(young.imt_euro).toBe(0);
    expect(young.imposto_selo_acquisition_euro).toBe(0);

    const above = computePortugalAcquisitionLocal({
      ...base,
      property_price_euro: 400_000,
      is_imt_jovem_eligible: true,
    });
    expect(above.imt_euro).toBe(Math.round((400_000 - 316_772) * 0.08));
  });
});
