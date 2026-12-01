export interface PriorityInvestigation {
  finding_id: string;
  title: string;
  category: string;
  severity: string;
  risk_score: number;
  status: string;
  advisor_id: string | null;
  advisor_name: string | null;
  store_id: string | null;
  store_name: string | null;
  short_explanation: string;
  date: string;
}

export interface ActivityItem {
  finding_id: string;
  previous_status: string | null;
  new_status: string;
  changed_by: string;
  comment: string | null;
  changed_at: string;
}

export interface DashboardSummary {
  total_transactions_analysed: number;
  total_product_records: number;
  findings_requiring_attention: number;
  fairness_signals_requiring_review: number;
  compliance_risk_distribution: Record<string, number>;
  findings_by_category: Record<string, number>;
  priority_investigations: PriorityInvestigation[];
  recent_investigation_activity: ActivityItem[];
  last_analysis_run: {
    run_id: string;
    completed_at: string;
    compliance_findings_count: number;
    anomaly_findings_count: number;
    fairness_findings_count: number;
  } | null;
}

export interface TrendPoint {
  month: string;
  transactions: number;
  compliance_findings: number;
  anomaly_findings: number;
}

export interface FindingSummary {
  finding_id: string;
  engine_source: string;
  category: string;
  rule_or_method: string;
  severity: string;
  risk_score: number;
  finding_classification: string;
  title: string;
  summary: string;
  transaction_id: string | null;
  transaction_product_id: string | null;
  store_id: string | null;
  advisor_id: string | null;
  product_type: string | null;
  event_date: string | null;
  status: string;
  detected_at: string;
  updated_at: string;
}

export interface FindingEvidence {
  id: number;
  evidence_type: string;
  label: string;
  expected_value: string | null;
  actual_value: string | null;
  metric_value: string | null;
  comparison_baseline: string | null;
}

export interface InvestigationNote {
  id: number;
  author: string;
  note_text: string;
  created_at: string;
}

export interface InvestigationHistory {
  id: number;
  previous_status: string | null;
  new_status: string;
  changed_by: string;
  comment: string | null;
  changed_at: string;
}

export interface FindingDetail extends FindingSummary {
  risk_rationale: string;
  what_happened: string;
  why_flagged: string;
  comparable_group: string | null;
  recommended_action: string;
  reviewed_by: string | null;
  reviewed_at: string | null;
  evidence_items: FindingEvidence[];
  notes: InvestigationNote[];
  history: InvestigationHistory[];
}

export interface FindingDetailResponse {
  finding: FindingDetail;
  context: Record<string, any>;
}

export interface FairnessGroupMetric {
  group_key: string;
  group_label: string;
  total_evaluated: number;
  eligible_count: number;
  ineligible_count: number;
  offered_count: number;
  purchased_count: number;
  declined_count: number;
  not_offered_eligible_count: number;
  offer_rate: number;
  purchase_rate_among_offered: number;
  ci_low: number;
  ci_high: number;
  median_price: number | null;
  median_comparable_pct_diff: number | null;
  sufficient_sample: boolean;
}

export interface FairnessLabResponse {
  product_type: string;
  store_id: string | null;
  advisor_id: string | null;
  metric: string;
  group_by: string;
  min_sample_size: number;
  groups: FairnessGroupMetric[];
  pricing_groups: Array<{
    group_key: string;
    coverage_level: string;
    coverage_term_months: number;
    sample_size: number;
    group_median_price: number;
    comparable_median_price: number;
    pct_diff_from_comparable: number;
    sufficient_sample: boolean;
  }>;
  small_sample_notices: Array<{
    group_label: string;
    sample_size: number;
    minimum_required: number;
    message: string;
  }>;
  interpretation: string;
}

export interface FairnessSimulationResponse {
  is_hypothetical_simulation: boolean;
  disclaimer: string;
  product_type: string;
  reference_price: number;
  comparable_count: number;
  before_overall_median: number;
  after_overall_median: number;
  before_max_group_gap_pct: number;
  after_max_group_gap_pct: number;
  groups: Array<{
    group_key: string;
    group_label: string;
    sample_size: number;
    before_median_price: number;
    before_gap_vs_median_pct: number;
    after_simulated_price: number;
    after_gap_vs_reference_pct: number;
  }>;
}

export interface DataHealthFile {
  file_name: string;
  records_in_db: number;
  records_in_last_file: number;
  records_inserted_last_run: number;
  records_skipped_last_run: number;
  missing_values_count: number;
  duplicate_ids_count: number;
  integrity_errors_count: number;
  validation_status: string;
  validation_summary: string;
  last_imported_at: string | null;
  file_present_on_disk: boolean;
}

export interface DataHealthSummary {
  overall_status: string;
  last_import_at: string | null;
  total_records_in_db: number;
  total_missing_values: number;
  total_duplicate_ids: number;
  total_integrity_errors: number;
  referential_integrity_checks: Record<string, number>;
  ground_truth_excluded_from_engines: boolean;
  files: DataHealthFile[];
}

export interface AnalyticsFilters {
  stores: Array<{ store_id: string; store_name: string; region: string; state: string }>;
  advisors: Array<{ advisor_id: string; advisor_name: string; store_id: string; advisor_role: string }>;
  product_types: string[];
  vehicle_categories: string[];
  financing_types: string[];
}

export interface AuthUser {
  username: string;
  full_name: string;
  role: string;
}
