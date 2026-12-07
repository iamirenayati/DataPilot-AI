export type Language = 'fa' | 'en'

export interface HealthInfo {
  status: string
  product: string
  version: string
  writes_enabled: boolean
  execution_mode: string
  llm_model?: string | null
  demo_reference_date: string
  currency: string
  dataset_synthetic: boolean
  tables_count: number
  total_orders: number
}

export interface ChartSeriesSpec {
  key: string
  label_en: string
  label_fa: string
  color: string
  unit: string
}

export interface ChartSpec {
  chart_type: 'kpi' | 'line' | 'bar' | 'row' | 'donut' | 'grouped_bar'
  title_en: string
  title_fa: string
  x_key?: string | null
  x_label_en: string
  x_label_fa: string
  y_label_en: string
  y_label_fa: string
  unit: string
  series: ChartSeriesSpec[]
  data: Array<Record<string, unknown>>
  grounded: boolean
  grounding_note_en: string
  grounding_note_fa: string
}

export interface AgentStageEvent {
  stage: string
  label_en: string
  label_fa: string
  status: 'completed' | 'skipped' | 'refused' | 'clarification' | 'failed'
  duration_ms: number
  summary_en: string
  summary_fa: string
  details: Record<string, unknown>
}

export interface ClarificationOption {
  label_en: string
  label_fa: string
  query_en: string
  query_fa: string
}

export interface AnalystContext {
  last_intent?: string | null
  last_metric?: string | null
  last_dimension?: string | null
  last_timeframe?: string | null
  last_zones?: string[]
  last_categories?: string[]
  last_sql?: string | null
}

export interface KPIHighlight {
  label_en: string
  label_fa: string
  value: number | string
  formatted_en: string
  formatted_fa: string
  unit: string
  delta_pct?: number | null
}

export interface AnalystQueryResponse {
  status: 'success' | 'clarification_needed' | 'refused' | 'unsupported' | 'error'
  mode: string
  demo_notice_en: string
  demo_notice_fa: string
  question: string
  normalized_question: string
  intent: string
  answer_en: string
  answer_fa: string
  kpis: KPIHighlight[]
  sql?: string | null
  tables_used: string[]
  metrics_used: string[]
  assumptions_en: string[]
  assumptions_fa: string[]
  causal_note_en?: string | null
  causal_note_fa?: string | null
  columns: string[]
  rows: Array<Array<unknown>>
  row_count: number
  truncated: boolean
  chart?: ChartSpec | null
  followup_suggestions: ClarificationOption[]
  clarification_options: ClarificationOption[]
  rejection_code?: string | null
  execution_ms: number
  total_ms: number
  trace: AgentStageEvent[]
  next_context: AnalystContext
}

export interface ShowcaseExample {
  id: string
  tag_en: string
  tag_fa: string
  question_en: string
  question_fa: string
}

export interface OverviewResponse {
  mode: string
  demo_notice_en: string
  demo_notice_fa: string
  reference_date: string
  currency: string
  filters_applied: {
    start_date: string
    end_date: string
    category: string
    zone: string
  }
  kpis: {
    total_orders: number
    gross_revenue_toman: number
    net_revenue_toman: number
    avg_order_value_toman: number
    return_rate_pct: number
    repeat_rate_pct: number
    delay_rate_pct: number
    delivered_orders: number
  }
  monthly_trend: Array<{
    month: string
    order_count: number
    net_revenue_toman: number
    gross_revenue_toman: number
  }>
  categories: Array<{
    category_code: string
    category_en: string
    category_fa: string
    order_count: number
    revenue_toman: number
    return_rate_pct: number
  }>
  zones: Array<{
    zone_code: string
    zone_name_en: string
    zone_name_fa: string
    sla_hours: number
    delivered_orders: number
    delayed_orders: number
    delay_rate_pct: number
    avg_delivery_hours: number
  }>
  top_returned_products: Array<{
    sku: string
    product_name_en: string
    product_name_fa: string
    category_en: string
    category_fa: string
    return_count: number
    refund_toman: number
  }>
  filter_options: {
    categories: Array<{ category_code: string; category_en: string; category_fa: string }>
    zones: Array<{ zone_code: string; zone_name_en: string; zone_name_fa: string }>
  }
}

export interface SchemaResponse {
  company: {
    name_fa: string
    name_en: string
    synthetic_notice_fa: string
    synthetic_notice_en: string
  }
  reference_date: string
  currency: {
    code: string
    name_en: string
    name_fa: string
    unit_rule_en: string
    unit_rule_fa: string
  }
  tables: Array<{
    name: string
    description_en: string
    description_fa: string
    primary_key: string
    foreign_keys: string[]
    enums: Record<string, string[]>
    columns: Array<{ name: string; type: string }>
    row_count: number
    sample_columns: string[]
    sample_rows: Array<Array<unknown>>
  }>
}

export interface MetricDefinition {
  id: string
  name_en: string
  name_fa: string
  unit: string
  formula_en: string
  formula_fa: string
  sql_expression: string
  tables: string[]
  assumptions_en: string[]
  assumptions_fa: string[]
  synonyms_en: string[]
  synonyms_fa: string[]
}

export interface EvaluationReport {
  generated_at_utc?: string
  reference_date?: string
  deterministic_suite?: {
    status: string
    mode: string
    total_cases: number
    passed_cases: number
    pass_rate_pct: number
    sql_execution_success_rate_pct: number
    result_accuracy_rate_pct: number
    chart_grounding_rate_pct: number
    safety_rejection_rate_pct: number
    median_latency_ms: number
    p95_latency_ms: number
    cases: Array<{
      id: string
      category: string
      language: string
      question: string
      expected_status: string
      actual_status: string
      result_match: boolean
      passed: boolean
      row_count: number
      chart_grounded: boolean | null
      rejection_code: string | null
      latency_ms: number
    }>
  }
  security_validator_battery?: {
    total: number
    passed: number
    pass_rate_pct: number
    cases: Array<{
      id: string
      sql: string
      expected_allowed: boolean
      actual_allowed: boolean
      rejection_code: string | null
      passed: boolean
    }>
  }
  live_llm_suite?: {
    status: string
    reason: string
  }
}
