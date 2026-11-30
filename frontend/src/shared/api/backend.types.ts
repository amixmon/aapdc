import type { Permission, UserRole, UserStatus } from '../../features/auth/model/auth.types';

export interface PaginationMeta {
  page: number;
  page_size: number;
  total: number;
  pages: number;
}

export interface ApiRole {
  id: string;
  code: UserRole;
  name: string;
  description: string;
  is_system: boolean;
  created_at: string;
  updated_at: string;
}

export interface ApiUser {
  id: string;
  email: string;
  full_name: string;
  status: UserStatus;
  last_login_at: string | null;
  roles: ApiRole[];
  role_codes: UserRole[];
  permissions: Permission[];
  bank_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApiUserCreated {
  user: ApiUser;
  one_time_password: string | null;
}

export interface BankProfile {
  id: string;
  bank_id: string;
  year_established: number | null;
  establishment_calendar: string | null;
  operational_start_date: string | null;
  headquarters_address: string | null;
  addis_ababa_sub_city: string | null;
  website: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface Bank {
  id: string;
  code: string;
  name_en: string;
  name_am: string | null;
  short_name: string | null;
  bank_type: string;
  ownership_type: string;
  is_active: boolean;
  logo_url: string | null;
  logo_width: number | null;
  logo_height: number | null;
  logo_size_bytes: number | null;
  profile: BankProfile | null;
  created_at: string;
  updated_at: string;
}

export type UnitCategory =
  | 'MONETARY'
  | 'COUNT'
  | 'PERCENTAGE'
  | 'RATIO'
  | 'AREA'
  | 'LENGTH'
  | 'OTHER';

export interface Unit {
  id: string;
  code: string;
  name_en: string;
  name_am: string | null;
  symbol: string | null;
  category: UnitCategory;
  multiplier_to_base: string;
  is_active: boolean;
}

export interface Currency {
  id: string;
  code: string;
  name_en: string;
  name_am: string | null;
  symbol: string | null;
  decimal_places: number;
  is_active: boolean;
}

export type MetricValueType = 'MONEY' | 'NUMBER' | 'PERCENTAGE' | 'RATIO';

export interface Metric {
  id: string;
  code: string;
  name_en: string;
  name_am: string | null;
  category: string;
  value_type: MetricValueType;
  default_unit: Unit;
  default_currency: Currency | null;
  is_percentage: boolean;
  is_required: boolean;
  allow_negative: boolean;
  minimum_value: string | null;
  maximum_value: string | null;
  description: string | null;
  is_active: boolean;
}

export type CalendarSystem = 'ETHIOPIAN' | 'GREGORIAN';
export type StatisticStatus =
  | 'DRAFT'
  | 'VALIDATED'
  | 'NEEDS_REVIEW'
  | 'VERIFIED'
  | 'REJECTED';
export type QualityConfidence = 'LOW' | 'MEDIUM' | 'HIGH';
export type SourceType =
  | 'DOCX'
  | 'PDF'
  | 'EXCEL'
  | 'CSV'
  | 'ANNUAL_REPORT'
  | 'MANUAL_ENTRY'
  | 'OTHER';

export interface ReportingPeriod {
  id: string;
  calendar_system: CalendarSystem;
  year: number;
  label: string;
  gregorian_start_year: number | null;
  gregorian_end_year: number | null;
}

export interface StatisticSource {
  id: string;
  source_type: SourceType;
  title: string;
  organization: string | null;
  document_name: string | null;
  report_year: number | null;
  page_or_section: string | null;
  file_path: string | null;
  notes: string | null;
  bank_id: string | null;
  reporting_period_id: string | null;
  mime_type: string | null;
  file_size_bytes: number | null;
  document_version: number;
  created_by_id: string;
  created_at: string;
  updated_at: string;
}

export interface DocumentCoverage {
  year: number;
  calendar_system: string;
  expected_banks: number;
  banks_with_documents: number;
  percentage: number;
  missing_bank_ids: string[];
  missing_bank_names: string[];
}

export interface Statistic {
  id: string;
  bank_id: string;
  reporting_period: ReportingPeriod;
  metric: Metric;
  value: string | null;
  is_missing: boolean;
  original_value_text: string | null;
  original_unit_text: string | null;
  unit: Unit;
  currency: Currency | null;
  source: StatisticSource | null;
  status: StatisticStatus;
  quality_confidence: QualityConfidence | null;
  notes: string | null;
  rejection_reason: string | null;
  created_by_id: string;
  updated_by_id: string;
  approved_by_id: string | null;
  approved_at: string | null;
  revised_from_id: string | null;
  revision_reason: string | null;
  version: number;
  is_current_approved: boolean;
  created_at: string;
  updated_at: string;
}

export interface BranchStatistic {
  id: string;
  bank_id: string;
  reporting_period: ReportingPeriod;
  addis_ababa_branches: number;
  regional_branches: number;
  nationwide_total_branches: number;
  branch_growth_percentage: string | null;
  source: StatisticSource | null;
  status: StatisticStatus;
  notes: string | null;
  created_by_id: string;
  updated_by_id: string;
  created_at: string;
  updated_at: string;
}

export interface BankInfrastructure {
  id: string;
  bank_id: string;
  headquarters_ownership: 'OWNED' | 'RENTED' | 'PURCHASED' | 'UNDER_CONSTRUCTION' | 'OTHER';
  building_name: string | null;
  address: string | null;
  cost: string | null;
  currency_id: string | null;
  number_of_floors: number | null;
  basement_floors: number | null;
  height_meters: string | null;
  year_completed: number | null;
  completion_calendar: CalendarSystem | null;
  status: string | null;
  source: StatisticSource | null;
  notes: string | null;
  created_by_id: string;
  updated_by_id: string;
  created_at: string;
  updated_at: string;
}

export interface AuditLog {
  id: string;
  actor_user_id: string | null;
  action: string;
  entity_type: string;
  entity_id: string | null;
  old_values: Record<string, unknown> | null;
  new_values: Record<string, unknown> | null;
  reason: string | null;
  ip_address: string | null;
  occurred_at: string;
}

export interface AnalyticsPoint {
  year: number;
  calendar_system: string;
  value: number;
}

export interface GrowthPoint {
  year: number;
  percentage: number | null;
}

export interface DescriptiveSummary {
  count: number;
  mean: number | null;
  median: number | null;
  minimum: number | null;
  maximum: number | null;
  variance: number | null;
  standard_deviation: number | null;
  range: number | null;
  percentage_change: number | null;
  cagr: number | null;
  trend_slope: number | null;
  yoy_growth: GrowthPoint[];
}

export interface MetricSeries {
  metric_code: string;
  metric_name: string;
  unit_code: string;
  points: AnalyticsPoint[];
  summary: DescriptiveSummary;
  observations: string[];
}

export interface RankingEntry {
  bank_id: string;
  bank_name: string;
  value: number;
  year: number;
}

export interface MetricRanking {
  metric_code: string;
  metric_name: string;
  unit_code: string;
  entries: RankingEntry[];
}

export interface CompletenessCell {
  bank_id: string;
  bank_name: string;
  year: number;
  observed: number;
  expected: number;
  percentage: number;
  missing_metric_codes: string[];
}

export interface CompletenessAnalytics {
  expected_metric_codes: string[];
  observed: number;
  expected: number;
  percentage: number;
  cells: CompletenessCell[];
}

export interface DashboardAnalytics {
  available_years: number[];
  kpis: {
    total_banks: number;
    banks_with_verified_data: number;
    reporting_periods: number;
    current_verified_records: number;
    low_confidence_records: number;
  };
  metric_trends: MetricSeries[];
  rankings: MetricRanking[];
  branch_distribution: {
    addis_ababa: number;
    regional: number;
    nationwide: number;
    banks_reporting: number;
  };
  completeness: CompletenessAnalytics;
  observations: string[];
}

export type ReportFormat = 'csv' | 'xlsx' | 'pdf';

export interface ReportFilters {
  bank_id?: string;
  year_from?: number;
  year_to?: number;
  metric_code?: string;
  confidence?: QualityConfidence;
}

export interface ReportSummary {
  approved_records: number;
  banks: number;
  metrics: number;
  sources: number;
  available_years: number[];
  confidence_counts: Record<QualityConfidence, number>;
  filters: ReportFilters;
}

export interface ReportHistory {
  id: string;
  format: string;
  filename: string;
  record_count: number;
  filters: ReportFilters;
  generated_by_user_id: string | null;
  generated_at: string;
}

export interface ForecastPoint { year: number; value: number; forecast: boolean }
export interface Forecast {
  bank_id: string; bank_name: string; metric_code: string; metric_name: string;
  unit_code: string; method: 'LINEAR' | 'CAGR'; horizon: number;
  points: ForecastPoint[]; warning: string | null;
}

export interface ImportRow {
  id: string; row_number: number; record_type: string; bank_code: string | null;
  raw_year: string | null; raw_label: string | null; raw_value: string | null;
  raw_unit: string | null; normalized_data: Record<string, unknown> | null;
  issues: string[]; status: 'READY' | 'NEEDS_REVIEW' | 'ERROR' | 'IMPORTED' | 'SKIPPED';
}
export interface ImportBatch {
  id: string; source_type: string; source_name: string;
  status: 'EXTRACTED' | 'IMPORTED' | 'PARTIAL' | 'FAILED'; total_rows: number;
  ready_rows: number; review_rows: number; error_rows: number; imported_rows: number;
  created_at: string; rows: ImportRow[];
}

export interface BankCycleProgress {
  bank_id: string; bank_name: string; observed: number; expected: number;
  percentage: number; state: 'MISSING' | 'SUBMITTED' | 'REVIEWED'; missing_metric_codes: string[];
}
export interface SubmissionCycle {
  id: string; year: number; calendar_system: CalendarSystem; label: string;
  due_date: string | null; status: 'OPEN' | 'CLOSED'; closed_at: string | null;
  bank_progress: BankCycleProgress[]; created_at: string;
}
export interface Notification {
  id: string; kind: string; title: string; message: string; link: string | null;
  read_at: string | null; created_at: string;
}

export interface Correlation {
  first_metric_code: string;
  second_metric_code: string;
  coefficient: number;
  observations: number;
}

export interface BankAnalytics {
  bank: Bank;
  available_years: number[];
  metric_series: MetricSeries[];
  ratio_series: MetricSeries[];
  correlations: Correlation[];
  completeness: CompletenessAnalytics;
  quality: {
    total: number;
    low_confidence: number;
    missing: number;
    without_source: number;
  };
  branches: BranchStatistic[];
  infrastructure: BankInfrastructure[];
  observations: string[];
}

export interface ComparisonSeries extends MetricSeries {
  bank_id: string;
  bank_name: string;
}

export type ComparisonMode = 'ABSOLUTE' | 'GROWTH' | 'INDEXED' | 'NORMALIZED';

export interface ComparisonAnalytics {
  mode: ComparisonMode;
  available_years: number[];
  series: ComparisonSeries[];
  rankings: MetricRanking[];
}
