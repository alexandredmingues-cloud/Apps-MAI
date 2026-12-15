export type MontyRole =
  | "SUPER_ADMIN"
  | "DIRECTOR"
  | "ADMIN"
  | "AGENT"
  | "ASSISTANT"
  | "BUYER"
  | "SELLER";

export type NavSectionKey =
  | "dashboard"
  | "actualites"
  | "crm"
  | "buyers"
  | "sellers"
  | "properties"
  | "matching"
  | "estimation"
  | "visits"
  | "transactions"
  | "ai"
  | "marketplace"
  | "automations"
  | "documents"
  | "admin";

export type NewsCategory =
  | "TAUX_CREDIT"
  | "MARCHE_LOCAL"
  | "LOIS_FISCALITE"
  | "DPE_TRAVAUX"
  | "LOCATION_COPRO"
  | "INVESTISSEMENT"
  | "METIER_CONSEILLER";

export type AudienceScope = "BOTH" | "PRO_ONLY" | "PUBLIC_ONLY";

export type CountryCode = "FR" | "PT";
export type LocaleCode = "fr-FR" | "pt-PT" | "en-GB";

export interface CountryJurisdictionPack {
  country_code: CountryCode;
  name_fr: string;
  name_native: string;
  default_locale: LocaleCode;
  supported_locales: string[];
  currency_code: string;
  rollout_priority: string;
  regulation_jurisdiction: string;
  credit_regulator: string;
  max_debt_ratio_guideline_percent: number;
  tax_system_label: string;
  energy_certificate_label: string;
  regions: string[];
  major_cities: string[];
  official_data_sources: string[];
}

export interface PortugalAcquisitionCostResult {
  country_code: "PT";
  property_price_euro: number;
  is_primary_residence_hpp: boolean;
  is_imt_jovem_eligible: boolean;
  imt_euro: number;
  imposto_selo_acquisition_euro: number;
  imposto_selo_mortgage_euro: number;
  notary_registry_estimate_euro: number;
  total_taxes_and_costs_euro: number;
  total_budget_euro: number;
  disclaimer: string;
}

export interface NewsSource {
  id: string;
  country_code: CountryCode;
  locale: string;
  name: string;
  domain: string;
  base_url: string;
  reliability_tier: "OFFICIELLE" | "INSTITUTIONNELLE" | "PROFESSIONNELLE";
  last_verified_at: string;
}

export interface PublicNewsArticle {
  id: string;
  slug: string;
  country_code: CountryCode;
  locale: string;
  regulation_jurisdiction: string;
  source_name: string;
  source_url: string;
  category: NewsCategory;
  city: string;
  department_code: string;
  region_name: string;
  title: string;
  seo_meta_title: string;
  seo_meta_description: string;
  public_summary: string;
  public_takeaways: string[];
  ai_dual_generated: boolean;
  legal_disclaimer: string;
  status: "PUBLISHED" | "ARCHIVED";
  published_at: string;
}

export interface ProNewsArticle extends PublicNewsArticle {
  source_id: string;
  audience_scope: AudienceScope;
  pro_analysis: string;
  pro_commercial_arguments: string[];
  pro_key_metrics: Record<string, string>;
}

export interface DualBriefingResponse {
  mode: "openai_live" | "deterministic_fallback";
  model_used: string;
  sanitized_topic: string;
  pro_analysis: string;
  pro_commercial_arguments: string[];
  public_summary: string;
  public_takeaways: string[];
  legal_disclaimer: string;
}

export interface UserNewsPreferences {
  user_id: string;
  country_code: CountryCode;
  locale: string;
  city: string;
  department_code: string;
  region_name: string;
  interests: NewsCategory[];
  notifications_enabled: boolean;
  rgpd_consent_granted: boolean;
  rgpd_consent_date: string | null;
}

export interface HealthStatus {
  status: string;
  version?: string;
  service: string;
  environment: string;
  database_configured: boolean;
  database_reachable?: boolean | null;
  database_latency_ms?: number | null;
  storage_mode?: "postgresql_rls" | "in_memory_fallback";
  rls_enforced?: boolean | null;
  dev_auth_enabled?: boolean;
  redis_configured: boolean;
  redis_reachable?: boolean | null;
  redis_latency_ms?: number | null;
  openai_configured: boolean;
  stripe_configured: boolean;
  checked_at?: string;
}

export interface SessionInfo {
  access_token: string;
  user_id?: string;
  agency_id: string;
  agency_name?: string;
  display_name?: string;
  email?: string;
  role: MontyRole;
  permissions: string[];
}

export interface SaasPlanInfo {
  code: "INDIVIDUAL" | "AGENCY" | "NETWORK";
  name: string;
  monthly_price_euro: number;
  seat_limit: number;
  ai_monthly_quota_tokens: number;
  target_audience: string;
  features: string[];
}

export interface HcsfScenario {
  duration_years: number;
  max_borrowed_capital: number;
  max_property_price_net: number;
  is_hcsf_compliant: boolean;
}

export interface HcsfResult {
  max_monthly_debt_total: number;
  max_monthly_loan_payment: number;
  max_borrowed_capital: number;
  max_total_project_budget: number;
  max_property_price_net: number;
  estimated_notary_fees: number;
  total_credit_cost: number;
  effective_debt_ratio_percent: number;
  remainder_to_live: number;
  is_hcsf_ratio_compliant: boolean;
  is_hcsf_duration_compliant: boolean;
  duration_scenarios: HcsfScenario[];
}

export interface MonthlyPaymentResult {
  notary_fees: number;
  total_project_cost: number;
  borrowed_amount: number;
  monthly_excl_insurance: number;
  monthly_insurance: number;
  monthly_incl_insurance: number;
  total_credit_cost: number;
  debt_ratio_percent: number;
  remainder_to_live: number;
  real_monthly_housing_cost: number;
  scenario_20_years: number;
  scenario_25_years: number;
}

export interface NotaryFeesResult {
  property_price: number;
  is_neuf: boolean;
  department_code: string;
  dmto_taxes_euro: number;
  notaire_emoluments_ttc_euro: number;
  formalities_disbursements_euro: number;
  security_contribution_euro: number;
  total_notary_fees_euro: number;
  effective_rate_percent: number;
  total_acquisition_cost_euro: number;
  notes: string[];
}

export interface RentalYieldResult {
  total_investment_euro: number;
  annual_gross_rent_euro: number;
  annual_effective_rent_euro: number;
  annual_charges_euro: number;
  annual_net_rent_euro: number;
  gross_yield_percent: number;
  net_yield_percent: number;
  monthly_cashflow_euro: number;
  dpe_regulatory_alert: string;
  is_rentable_compliant_now: boolean;
}

export interface IndicativeEstimationResult {
  sector_name: string;
  base_price_m2: number;
  adjusted_price_m2: number;
  estimated_low_euro: number;
  estimated_mid_euro: number;
  estimated_high_euro: number;
  market_tension: string;
  data_date?: string;
  disclaimer: string;
}

export interface CapitalGainResult {
  is_exempt: boolean;
  exemption_reason: string;
  gross_capital_gain_euro: number;
  adjusted_purchase_price_euro: number;
  ir_abatement_percent: number;
  ps_abatement_percent: number;
  taxable_gain_ir_euro: number;
  taxable_gain_ps_euro: number;
  income_tax_19_euro: number;
  social_levies_17_2_euro: number;
  surtax_euro: number;
  total_tax_euro: number;
  net_gain_after_tax_euro: number;
  disclaimer: string;
}

// Phase 2 — CRM, Relances, CSV & RGPD
export type ContactRole = "BUYER" | "SELLER" | "LEAD" | "PROSPECT" | "PARTNER";
export type ExchangeChannel = "CALL" | "EMAIL" | "VISIT" | "OFFER" | "MEETING";
export type FollowUpPriority = "HIGH" | "MEDIUM" | "LOW";

export interface CrmSearchCriteria {
  sectors?: string[];
  property_types?: string[];
  min_rooms?: number;
  max_rooms?: number;
  min_bedrooms?: number;
  max_bedrooms?: number;
  min_surface_m2?: number;
  max_surface_m2?: number;
  min_budget_euro?: number;
  max_budget_euro?: number;
  essential_criteria?: string[];
  secondary_criteria?: string[];
  sector?: string;
  property_type?: string;
  rooms?: number;
  surface_m2?: number;
  asking_price_euro?: number;
  property_address?: string;
  mandate_status?: string;
  property_condition?: string;
}

export interface CrmContact {
  id: string;
  agency_id: string;
  assigned_user_id: string;
  country_code: CountryCode;
  full_name: string;
  email: string;
  phone: string;
  role: ContactRole;
  city: string;
  budget_euro: number;
  search_criteria?: CrmSearchCriteria;
  legal_basis: string;
  consent_granted: boolean;
  retention_until: string;
  created_at: string;
  last_contact_at: string;
  has_missing_docs: boolean;
  pending_offer_days: number;
  last_visit_days_ago: number | null;
  is_anonymized: boolean;
}

export interface AdvisorPrivateNote {
  id: string;
  agency_id: string;
  contact_id: string;
  author_user_id: string;
  content: string;
  created_at: string;
}

export interface ContactExchange {
  id: string;
  agency_id: string;
  contact_id: string;
  author_user_id: string;
  channel: ExchangeChannel;
  summary: string;
  created_at: string;
}

export interface FollowUpTask {
  id: string;
  agency_id: string;
  contact_id: string;
  contact_name: string;
  assigned_user_id: string;
  title: string;
  reason: string;
  priority: FollowUpPriority;
  due_date: string;
  is_auto_generated: boolean;
  completed: boolean;
}

export interface CsvImportSummary {
  imported_count: number;
  skipped_duplicates: number;
  rejected_rows: number;
  warnings: string[];
  created_contact_ids: string[];
}

// Phase 2 — Marketplace, Mobilité 6 modes & Publication Vendeur
export type PublisherType = "PARTICULIER" | "AGENCE";
export type TransportMode = "VOITURE" | "TRAM" | "BUS" | "TRAIN" | "VELO" | "PIED";
export type SearchPerimeterMode = "SECTOR_LIST" | "RADIUS_KM" | "TRAVEL_TIME";

export interface SearchPerimeter {
  country_code: CountryCode;
  publisher_type?: PublisherType;
  origin_address?: string;
  origin_lat?: number;
  origin_lon?: number;
  search_mode?: SearchPerimeterMode;
  transport_mode?: TransportMode;
  max_radius_km?: number;
  max_travel_minutes?: number;
  max_price_euro?: number;
  min_surface_m2?: number;
  only_within_perimeter?: boolean;
}

export interface SaleTimelineEstimate {
  status: "READY" | "INSUFFICIENT_DATA";
  low_days: number;
  likely_days: number;
  high_days: number;
  confidence_label: string;
}

export type ListingModerationStatus = "A_VERIFIER" | "PUBLIEE" | "REJETEE";

export interface MarketplaceListing {
  id: string;
  agency_id?: string;
  country_code: CountryCode;
  publisher_type: PublisherType;
  publisher_label: string;
  title: string;
  property_kind: string;
  city: string;
  region_name: string;
  sector_label: string;
  price_euro: number;
  surface_m2: number;
  rooms: number;
  dpe: string;
  condition_label: string;
  highlights: string[];
  description: string;
  photo_count: number;
  latitude: number;
  longitude: number;
  moderation_status?: ListingModerationStatus;
  moderation_note?: string;
  sale_timeline: SaleTimelineEstimate;
  price_index?: MontyPriceIndexResult;
  published_at: string;
}

export interface MarketplaceSearchHit {
  listing: MarketplaceListing;
  distance_km: number;
  estimated_minutes: number;
  transport_badge: string;
  within_perimeter: boolean;
}

export interface CopywritingResponse {
  suggested_title: string;
  suggested_description: string;
  photo_tip: string;
}

// V2 — Équipe, Abonnement, DVF Score MON-AGENT, Matching, Pré-État Daté L.721-2 & 11 Agents IA
export interface TeamMemberInfo {
  user_id: string;
  email: string;
  display_name: string;
  role: MontyRole;
  active: boolean;
}

export interface TeamInviteResult {
  invite_id: string;
  invite_code: string;
  target_email: string;
  role: MontyRole;
  expires_at: string;
}

export interface AgencySubscriptionInfo {
  agency_id: string;
  plan_code: "INDIVIDUAL" | "AGENCY" | "NETWORK";
  subscription_status: string;
  seat_limit: number;
}

export interface DvfComparableInput {
  mutation_id: string;
  date_mutation: string;
  year: number;
  price_euro: number;
  surface_m2: number;
  property_type: string;
  distance_meters: number;
}

export interface DvfValuationResult {
  estimated_low_euro: number;
  estimated_mid_euro: number;
  estimated_high_euro: number;
  raw_dvf_price_m2: number;
  adjusted_price_m2: number;
  total_adjustment_percent: number;
  valuation_score: number;
  score_label: string;
  comparables_used_count: number;
  outliers_removed_count: number;
  expanded_to_neighbor_sector: boolean;
  min_sample_required: number;
  confidence_index: number;
  confidence_label: string;
  data_date: string;
  disclaimer: string;
  justifications: string[];
}

export interface MatchingCalculationResult {
  score: number;
  matched_criteria: string[];
  incompatible_criteria: string[];
}

export interface CoproLotPayload {
  lot_number: string;
  nature: string;
  tantiemes_generaux: number;
  confidence: number;
  validated: boolean;
}

export interface PreEtatDatePayload {
  dossier_ref: string;
  seller_name: string;
  property_address: string;
  syndic_name: string;
  total_tantiemes_copro: number;
  lots: CoproLotPayload[];
  annual_budget_copro_euro: number;
  charges_n_minus_1_lot_euro: number;
  charges_n_minus_2_lot_euro: number;
  non_budget_works_voted_euro: number;
  seller_unpaid_charges_euro: number;
  works_fund_alur_balance_euro: number;
  current_quarter_called_euro: number;
  sale_date: string;
  quarter_start_date: string;
  quarter_end_date: string;
  custom_syndic_fee_euro: number;
  has_fiche_synthetique: boolean;
  has_reglement_copro_edd: boolean;
  has_pv_ag_3_years: boolean;
  has_carnet_entretien: boolean;
  has_dtg_or_pppt: boolean;
  has_financial_annex: boolean;
  has_pending_procedures_statement: boolean;
  has_alur_works_fund_statement: boolean;
  confidence_map: Record<string, number>;
  validated_fields: string[];
}

export interface ExtractedFieldCheck {
  field_key: string;
  label: string;
  value_preview: string;
  confidence: number;
  is_doubtful: boolean;
  validated: boolean;
}

export interface L7212ChecklistItem {
  code: string;
  label: string;
  present: boolean;
  mandatory: boolean;
}

export interface PreEtatDateComputeResult {
  dossier_ref: string;
  document_version: string;
  generated_at_iso: string;
  total_lot_tantiemes: number;
  tantiemes_share_percent: number;
  estimated_annual_lot_charges_euro: number;
  estimated_quarterly_lot_charges_euro: number;
  prorata_days_seller: number;
  prorata_days_total_quarter: number;
  seller_quarter_share_euro: number;
  buyer_quarter_reimbursement_euro: number;
  seller_net_balance_due_euro: number;
  works_fund_alur_attached_euro: number;
  estimated_syndic_savings_euro: number;
  savings_source_note: string;
  calculation_steps: string[];
  extracted_fields: ExtractedFieldCheck[];
  l721_2_checklist: L7212ChecklistItem[];
  missing_mandatory_items: string[];
  unvalidated_doubtful_fields: string[];
  export_allowed: boolean;
  blocking_reasons: string[];
}

export interface PreEtatDateExportResult {
  dossier_ref: string;
  document_version: string;
  generated_at_iso: string;
  filename: string;
  html_content: string;
}

export interface AutonomousAgentInfo {
  agent_id: string;
  name: string;
  category: string;
  model_tier: "sonnet" | "haiku";
  description: string;
  estimated_cost_euro: number;
}

export interface AgentCatalogResponse {
  agents: AutonomousAgentInfo[];
  kill_switch_enabled: boolean;
  kill_switch_reason: string;
  daily_spend_euro: number;
  daily_budget_euro: number;
}

export interface AgentExecutionLog {
  id: string;
  agency_id: string;
  actor_user_id: string;
  agent_id: string;
  agent_name: string;
  model_used: string;
  sanitized_input: string;
  output_summary: string;
  duration_ms: number;
  cost_euro: number;
  cache_hit: boolean;
  created_at: string;
}

export interface ScoutProposal {
  id: string;
  agency_id: string;
  created_by_user_id: string;
  target_contact_name: string;
  channel: "WHATSAPP" | "EMAIL" | "SMS";
  legal_basis: string;
  rgpd_notice: string;
  opt_out_keyword: string;
  message_draft: string;
  status: "A_VALIDER" | "VALIDEE" | "REJETEE";
  reviewed_by_user_id: string | null;
  created_at: string;
  reviewed_at?: string | null;
}

export interface KillSwitchResult {
  kill_switch_enabled: boolean;
  reason: string;
  updated_by: string;
}

export type FeedFormat = "JSON" | "XML" | "JSON_LD";

export interface AuthorizedFeedSource {
  id: string;
  agency_id: string;
  name: string;
  country_code: CountryCode;
  publisher_type: PublisherType;
  feed_format: FeedFormat;
  feed_url: string;
  agreement_confirmed: boolean;
  respect_robots_txt: boolean;
  auto_publish_verified_agency: boolean;
  last_synced_at: string | null;
  last_status: string;
  total_ingested: number;
}

export interface FeedSyncResult {
  feed_id: string;
  feed_name: string;
  status: "SYNCED" | "ROBOTS_BLOCKED" | "FETCH_ERROR";
  fetched_items: number;
  accepted_count: number;
  skipped_duplicates: number;
  rejected_count: number;
  created_listing_ids: string[];
  warnings: string[];
  synced_at: string;
}

export type LeadKind = "BUYER_CONCIERGE" | "SEARCH_ALERT" | "SELLER_VALUATION" | "VISIT_REQUEST";
export type LeadStatus = "NEW" | "CONTACTED" | "CONVERTED" | "ARCHIVED";

export interface PublicInboundLead {
  id: string;
  agency_id: string | null;
  crm_contact_id: string | null;
  lead_kind: LeadKind;
  country_code: CountryCode;
  full_name: string;
  email: string;
  phone: string;
  city: string;
  budget_euro: number;
  min_rooms: number;
  search_transport_mode: string;
  max_travel_minutes: number;
  horizon: string;
  property_title: string;
  notes: string;
  rgpd_consent_granted: boolean;
  rgpd_consent_at: string;
  status: LeadStatus;
  created_at: string;
  qualification_score?: number;
  intent_stage?: string;
  qualification_reasons?: string[];
  matched_keywords?: string[];
}

export type VisitStatus = "PLANIFIEE" | "REALISEE" | "ANNULEE";
export type TransactionStage = "OFFRE" | "COMPROMIS" | "ACTE";

export interface PortfolioProperty {
  id: string;
  agency_id?: string;
  title: string;
  sector: string;
  property_type: string;
  price: number;
  surface: number;
  bedrooms: number;
  rooms: number;
  dpe: string;
  mandate: "EXCLUSIF" | "SIMPLE";
  docs_ratio: number;
  created_at?: string;
}

export interface PortfolioVisit {
  id: string;
  agency_id?: string;
  property_id: string;
  property_title: string;
  buyer_name: string;
  date_label: string;
  status: VisitStatus;
  feedback: string;
  created_at?: string;
}

export interface PortfolioTransaction {
  id: string;
  agency_id?: string;
  property_id: string;
  property_title: string;
  buyer_name: string;
  offer_euro: number;
  stage: TransactionStage;
  notary_target_date: string;
  created_at?: string;
}

export interface OfficialNotaryOffice {
  siret: string;
  siren: string;
  office_name: string;
  street_address: string;
  postal_code: string;
  city: string;
  department_code: string;
  latitude: number | null;
  longitude: number | null;
  csn_directory_url: string;
  source: string;
}

export interface NotarySearchResponse {
  status: string;
  source: string;
  email_notice: string;
  count?: number;
  status_code?: number;
  error?: string;
  offices: OfficialNotaryOffice[];
}

export interface AgencyNotaryContact {
  id: string;
  agency_id: string;
  siret: string;
  office_name: string;
  notary_name: string;
  email: string;
  phone: string;
  street_address: string;
  postal_code: string;
  city: string;
  department_code: string;
  source: string;
  email_verified: boolean;
  is_official_notaire_domain: boolean;
  notes: string;
  created_at: string;
}

export type NotaryTransmissionType = "OUVERTURE_DOSSIER" | "SIGNATURE_COMPROMIS" | "COMPLEMENT_ALUR";

export interface NotaryTransmissionRecord {
  id: string;
  agency_id: string;
  notary_contact_id: string | null;
  transaction_id: string | null;
  property_id: string | null;
  dossier_ref: string;
  transmission_type: NotaryTransmissionType | string;
  recipient_email: string;
  recipient_office: string;
  recipient_address: string;
  subject: string;
  checklist_items: string[];
  eml_content: string;
  delivery_status: string;
  delivery_provider_id: string;
  created_at: string;
}

export interface RnicAccessStatus {
  role: string;
  free_tier_eligible: boolean;
  has_paid_pass: boolean;
  has_full_access: boolean;
  particulier_price_euro: number;
  pricing_policy: string;
}

export interface RnicCoproRecord {
  numero_immatriculation: string;
  nom_usage: string;
  adresse_reference: string;
  code_postal: string;
  commune: string;
  lot_count_band?: string;
  nombre_total_lots: number | null;
  nombre_lots_habitation: number | null;
  nombre_lots_stationnement: number | null;
  periode_construction: string;
  type_syndic: string;
  syndic_en_exercice: string;
  copro_en_difficulte: boolean | null;
  date_immatriculation: string;
  locked: boolean;
}

export interface RnicSearchResponse {
  status: string;
  source: string;
  resource_id?: string;
  access_tier: "FULL" | "PAID_REQUIRED";
  unlock_price_euro: number;
  message?: string;
  error?: string;
  count: number;
  records: RnicCoproRecord[];
}

export interface AgencyNotification {
  id: string;
  agency_id: string;
  event_type: string;
  title: string;
  detail: string;
  target_id: string;
  link_section: NavSectionKey | string;
  is_read: boolean;
  created_at: string;
}

export interface UnifiedAgendaItem {
  id: string;
  kind: "VISITE" | "RELANCE" | "NOTAIRE" | string;
  title: string;
  subtitle: string;
  date_iso: string;
  status: string;
  priority: string;
  link_section: NavSectionKey | string;
}

export interface ClientFavorite {
  id: string;
  user_id: string;
  agency_id: string;
  listing_id: string;
  listing_snapshot: Record<string, unknown>;
  created_at: string;
}

export interface ClientDocument {
  id: string;
  user_id: string;
  agency_id: string;
  title: string;
  doc_category: string;
  file_name: string;
  mime_type: string;
  file_size_bytes: number;
  notes: string;
  created_at: string;
}

export interface SellerListingSummary {
  id: string;
  title: string;
  city: string;
  sector: string;
  property_type: string;
  price_euro: number;
  surface_m2: number;
  rooms: number;
  dpe: string;
  moderation_status: string;
  moderation_note: string;
  created_at: string;
}

export interface AdminOverview {
  agency_id: string;
  properties_count: number;
  active_contacts_count: number;
  scheduled_visits_count: number;
  transactions_count: number;
  pipeline_volume_euro: number;
  open_followups_count: number;
  new_public_leads_count: number;
  unread_notifications_count: number;
  ai_daily_spend_euro: number;
}

export interface AuditLogEntry {
  id: string;
  agency_id: string;
  actor_user_id: string;
  actor_role: string;
  action_type: string;
  target_type: string;
  target_id: string;
  detail: string;
  created_at: string;
}

export interface AgencyFeatureFlags {
  agency_id: string;
  auto_matching_enabled: boolean;
  ai_copywriting_enabled: boolean;
  rnic_free_for_sellers: boolean;
  public_appointment_booking: boolean;
  notary_auto_task_on_compromis: boolean;
  updated_at?: string;
}

// Phase 4/5 — Géocodage BAN / Portugal & Distinction entités
export interface GeoEntitiesDistinction {
  postal_address: string;
  gps: string;
  building_ref: string;
  cadastral_parcel: string;
  copro_lot: string;
}

export interface AddressSuggestion {
  label: string;
  housenumber: string;
  street: string;
  postcode: string;
  city: string;
  department_code: string;
  region_name: string;
  country_code: CountryCode | string;
  latitude: number;
  longitude: number;
  ban_id: string;
  ban_type: string;
  score: number;
  source: string;
  homonym_warning: boolean;
  entities: GeoEntitiesDistinction;
}

// Phase 9 & 12 — MON-AGENT Leads Mots-clés & Module Feature Flags centralisés
export interface LeadKeywordRule {
  id: string;
  agency_id: string;
  category: "VENDEURS" | "ACQUEREURS" | "INVESTISSEURS" | "BAILLEURS" | string;
  keyword: string;
  geo_scope: string;
  created_at: string;
}

export type ModuleFlagStatus = "EN_DEVELOPPEMENT" | "EN_TEST" | "DISPONIBLE";

export interface ModuleFeatureFlag {
  module_key: string;
  label: string;
  category: string;
  status: ModuleFlagStatus;
  visible: boolean;
  critical: boolean;
  updated_by: string;
  updated_at: string;
}

export interface ModuleFlagHistoryEntry {
  id: string;
  agency_id: string;
  module_key: string;
  status: string;
  visible: boolean;
  updated_by: string;
  updated_at: string;
}

// Phase 27 — MON-AGENT AI Core
export type MontyAITaskType =
  | "CONVERSATION"
  | "QUICK_SUMMARY"
  | "DOCUMENT_ANALYSIS"
  | "WRITING"
  | "COMPLEX_REASONING"
  | "CONFIDENTIAL"
  | "LONG_CONTEXT"
  | "PRICE_EXPLANATION"
  | "MULTIMODAL";

export interface MontyAIChatResponse {
  conversation_id: string;
  assistant_name: string;
  response_text: string;
  execution_mode: "LOCAL_OPEN_SOURCE" | "EXTERNAL_PROVIDER" | "TOOL_ASSISTED_OFFLINE";
  confidential_mode: boolean;
  sources: { label: string; ref: string }[];
  tools_invoked: string[];
  latency_ms: number;
  requires_human_validation: boolean;
  pending_action: {
    id: string;
    action_type: string;
    title: string;
    summary: string;
    status: string;
  } | null;
}

export interface MontyAIConversationTurn {
  id: string;
  task_type: string;
  execution_mode: string;
  sanitized_prompt: string;
  response_text: string;
  sources: { label: string; ref: string }[];
  tools_invoked: string[];
  latency_ms: number;
  created_at: string;
}

export interface MontyAIMemoryEntry {
  id: string;
  agency_id: string;
  user_id: string;
  scope: "USER" | "AGENCY";
  title: string;
  content: string;
  source_ref: string;
  retention_until: string;
  created_at: string;
  updated_at: string;
}

export interface MontyAIPendingAction {
  id: string;
  action_type: string;
  title: string;
  summary: string;
  payload: Record<string, unknown>;
  status: "A_VALIDER" | "VALIDEE" | "REJETEE";
  requested_by_user_id: string;
  reviewed_by_user_id: string | null;
  created_at: string;
  reviewed_at: string | null;
}

export interface MontyAIEngineConfig {
  engine_id: string;
  provider: string;
  model_name: string;
  display_label: string;
  tier: "local" | "external";
  is_local: boolean;
  confidential_safe: boolean;
  enabled: boolean;
  is_default: boolean;
  is_fallback: boolean;
  priority: number;
  min_ram_gb: number;
  cost_per_1k_tokens_euro: number;
  configured: boolean;
  masked_api_key: string;
  updated_by: string;
  updated_at: string;
}

export interface MontyAIMetricsSummary {
  total_requests: number;
  avg_latency_ms: number;
  fallback_count: number;
  fallback_rate_percent: number;
  daily_spend_euro: number;
  requests_by_engine: Record<string, number>;
  recent_events: {
    id: string;
    engine_id: string;
    task_type: string;
    status: string;
    latency_ms: number;
    estimated_cost_euro: number;
    created_at: string;
  }[];
}

// Phase 28 — Mobile APK Releases
export interface MobileAppRelease {
  id: string;
  version_name: string;
  version_code: number;
  package_id: string;
  min_android_sdk: number;
  min_android_label: string;
  sha256: string;
  file_size_bytes: number;
  file_size_mb: number;
  file_name: string;
  release_notes: string;
  signature_verified: boolean;
  is_published: boolean;
  is_recommended: boolean;
  download_count: number;
  published_by: string;
  created_at: string;
  updated_at: string;
  download_path: string;
}

export interface LatestMobileReleaseResponse {
  available: boolean;
  message: string;
  release: MobileAppRelease | null;
}

// Phase 29 — MON-AGENT Price Index & ADEME Open Data DPE
export type PriceIndexCategory =
  | "EXCELLENTE_AFFAIRE"
  | "TRES_BONNE_AFFAIRE"
  | "BONNE_AFFAIRE"
  | "PRIX_COHERENT"
  | "AU_DESSUS_DU_MARCHE"
  | "TROP_CHER"
  | "DONNEES_INSUFFISANTES";

export interface AdemeDpeRecord {
  dpe_number: string;
  dpe_label: string;
  ges_label: string;
  conso_kwh_m2_an: number | null;
  emission_ges_kg_m2_an: number | null;
  city: string;
  postal_code: string;
  surface_m2: number | null;
  construction_year: number | null;
  issued_date: string;
  source: string;
}

export interface AdemeDpeLookupResponse {
  source: string;
  cached: boolean;
  reachable?: boolean;
  count: number;
  records: AdemeDpeRecord[];
  warning?: string;
}

export interface DealScoreComponentResult {
  key: string;
  label: string;
  score: number | null;
  weight: number;
  reasons: string[];
  alerts: string[];
}

export interface DealScoreResult {
  agency_id?: string;
  score: number;
  grade: string;
  confidence: number;
  confidence_label: string;
  is_reliable: boolean;
  matched: boolean;
  threshold: number;
  components: DealScoreComponentResult[];
  reasons: string[];
  alerts: string[];
  missing_data: string[];
  price_per_m2: number | null;
  market_price_per_m2: number | null;
  price_gap_percent: number | null;
}

export interface MontyPriceIndexResult {
  display_badge: boolean;
  category: PriceIndexCategory;
  category_label: string;
  confidence_tier: "HIGH" | "MEDIUM" | "LOW" | "INSUFFICIENT";
  confidence_label: string;
  reliability_score: number;
  asking_price_euro: number;
  asking_price_m2: number;
  estimated_market_value: number;
  estimated_price_m2: number;
  price_range_low: number;
  price_range_high: number;
  gap_percent: number;
  gap_euro: number;
  comparables: {
    comparables_found_count: number;
    comparables_retained_count: number;
    outliers_removed_count: number;
    median_price_m2: number;
    weighted_price_m2: number;
    q1_price_m2: number;
    q3_price_m2: number;
    dispersion_cv: number;
    avg_distance_m: number;
    distances_known_count?: number;
    source_label: string;
    data_date: string;
    data_is_live?: boolean;
    data_freshness_days?: number | null;
    data_provenance?: string;
    is_synthetic?: boolean;
    comparables_detail?: {
      mutation_id: string;
      date_mutation: string;
      price_euro: number;
      surface_m2: number;
      price_per_m2: number;
      distance_meters: number;
      property_type: string;
      source: string;
      latitude?: number | null;
      longitude?: number | null;
    }[];
  };
  data_is_live?: boolean;
  data_freshness_days?: number | null;
  data_provenance?: string;
  is_synthetic?: boolean;
  geocoding?: {
    label?: string;
    latitude?: number;
    longitude?: number;
    source?: string;
    postcode?: string;
    precision?: string;
  };
  adjustment_factors: { factor: string; impact: string }[];
  thresholds: {
    excellent_deal_pct?: number;
    very_good_deal_pct: number;
    good_deal_pct: number;
    above_market_pct: number;
    overpriced_pct: number;
  };
  calculated_at?: string;
  estimation_disclaimer?: string;
  explanation_grounded: string;
}

export interface PriceIndexConfig {
  agency_id: string;
  excellent_deal_pct?: number;
  very_good_deal_pct: number;
  good_deal_pct: number;
  above_market_pct: number;
  overpriced_pct: number;
  min_comparables_required: number;
  max_comparable_distance_m: number;
  max_comparable_age_months: number;
  updated_by: string;
  updated_at: string;
}

export interface PriceIndexHistoryRecord {
  id: string;
  agency_id: string;
  target_ref: string;
  title: string;
  country_code: string;
  city: string;
  property_kind: string;
  asking_price_euro: number;
  estimated_market_value: number;
  gap_percent: number;
  category: PriceIndexCategory | string;
  confidence_tier: string;
  comparables_count: number;
  evaluated_by: string;
  created_at: string;
}




// --- Cadastre & urbanisme (IGN APICarto) ---
export interface ParcelContextSource {
  name: string;
  url: string;
  licence: string;
  retrieved_at: string;
  status: "OK" | "UNAVAILABLE" | string;
}

export interface CadastreParcel {
  id: string | null;
  section: string | null;
  number: string | null;
  commune: string | null;
  code_insee: string | null;
  area_m2: number | null;
}

export interface UrbanismZone {
  label: string;
  description: string | null;
  type: string | null;
  document_id: string | null;
  valid_from: string | null;
  regulation_reference: string | null;
}

export interface UrbanismPrescription {
  label: string;
  type_code: string | null;
  subtype_code: string | null;
  nature: string | null;
  document: string | null;
  valid_from: string | null;
}

export interface UrbanismServitude {
  type: string | null;
  category: string | null;
  name: string | null;
  geometry_mode: string | null;
  document: string | null;
}

export interface ParcelContextResult {
  available: boolean;
  has_data: boolean;
  partial: boolean;
  cached: boolean;
  location: { lat: number; lon: number };
  municipality: { code_insee: string | null; name: string | null; has_local_urban_plan: boolean | null } | null;
  parcel: CadastreParcel | null;
  parcel_status: "FOUND" | "NOT_FOUND" | "UNAVAILABLE" | string;
  zoning: UrbanismZone[];
  urbanism_status: "ZONED" | "RNU" | "NOT_COVERED" | "UNAVAILABLE" | string;
  prescriptions: UrbanismPrescription[];
  servitudes: UrbanismServitude[];
  sources: ParcelContextSource[];
  limits: string[];
  reason: string | null;
}
