export type DtypeDetected = 'text' | 'numeric' | 'code' | 'categorical' | 'mixed'
export type AnalysisStateId = 'recommended' | 'available' | 'requires_configuration' | 'not_applicable'
export type AnalysisSeverity = 'info' | 'medium' | 'high' | 'critical'

export interface UploadResponse {
  session_id: string
  sheets: string[]
  row_count: number
  col_count: number
  preview_rows: Record<string, string>[]
}

export interface AnalysisParamOption {
  label: string
  value: string
}

export interface AnalysisParamDefinition {
  key: string
  label: string
  type: 'range' | 'number' | 'select' | 'text'
  required: boolean
  scope: 'analysis' | 'document'
  min?: number | null
  max?: number | null
  step?: number | null
  default?: unknown
  placeholder?: string | null
  options: AnalysisParamOption[]
}

export interface AnalysisCatalogItem {
  id: string
  label: string
  description: string
  category: string
  compatible_dtypes: DtypeDetected[]
  default_selected: boolean
  result_bucket: string
  supports_examples: boolean
  required_columns: string[]
  required_params: AnalysisParamDefinition[]
  hidden: boolean
}

export interface AnalysisState {
  analysis_id: string
  state: AnalysisStateId
  reason?: string | null
}

export interface ColumnProfile {
  name: string
  dtype_detected: DtypeDetected
  null_rate: number
  null_count: number
  cardinality_ratio: number
  unique_count: number
  avg_length: number
  sample_values: string[]
  suggested_analyses: string[]
  analysis_states: AnalysisState[]
}

export interface ProfilingResponse {
  session_id: string
  sheet_name: string
  total_rows: number
  columns: ColumnProfile[]
}

export interface SelectedAnalysisConfig {
  analysis_id: string
  enabled: boolean
  params: Record<string, unknown>
}

export interface ColumnAnalysisConfig {
  col_name: string
  selected_analyses: SelectedAnalysisConfig[]
}

export interface DocumentContext {
  client_name: string
  project_name: string
  source_system: string
  catalog_scope: string
  cut_off_date: string
  scope_notes: string
}

export interface AnalyzeRequest {
  session_id: string
  column_configs: ColumnAnalysisConfig[]
  document_context: DocumentContext
}

export interface JobStatus {
  job_id: string
  status: 'pending' | 'running' | 'done' | 'error'
  progress: number
  error?: string | null
}

export interface DistributionItem {
  value: string
  count: number
  pct: number
}

export interface CompletenessResult {
  column: string
  total: number
  filled: number
  null_count: number
  null_rate: number
}

export interface DuplicateGroup {
  group_id: number
  count: number
  values: string[]
  similarity?: number | null
}

export interface DuplicatesResult {
  column: string
  mode: 'exact' | 'fuzzy' | 'token'
  total_duplicated_rows: number
  group_count: number
  groups: DuplicateGroup[]
}

export interface DistributionResult {
  column: string
  top_n: number
  total_unique: number
  items: DistributionItem[]
  others_count: number
}

export interface TextQualityResult {
  column: string
  min_length: number
  max_length: number
  avg_length: number
  all_caps_count: number
  special_chars_count: number
  encoding_issues_count: number
  empty_count: number
}

export interface LanguageItem {
  value: string
  count: number
  pct: number
}

export interface LanguageResult {
  column: string
  distribution: LanguageItem[]
}

export interface UomVariation {
  canonical: string
  variations: string[]
  count: number
}

export interface UomResult {
  column: string
  total_unique: number
  standardizable_groups: number
  variations: UomVariation[]
  suggested_base_units?: string[]
}

export interface ClassificationResult {
  unspsc_col: string
  desc_col: string
  total: number
  correct: number
  incorrect: number
  correct_pct: number
  top_errors: DistributionItem[]
}

export interface EnrichmentResult {
  columns_evaluated: string[]
  avg_score: number
  score_distribution: DistributionItem[]
}

export interface InformationSufficiencyResult {
  column: string
  insufficient_count: number
  insufficient_pct: number
  sample_values: string[]
}

export interface TaxonomyConsistencyResult {
  column: string
  consistency_pct: number
  dominant_pattern: string
  inconsistent_count: number
  sample_values: string[]
}

export interface ValueStandardizationGroup {
  canonical: string
  variants: string[]
  count: number
}

export interface ValueStandardizationResult {
  column: string
  total_unique: number
  standardizable_groups: number
  groups: ValueStandardizationGroup[]
}

export interface ClassificationStructureDimension {
  name: string
  coverage_pct: number
  unique_count: number
}

export interface ClassificationStructureResult {
  column: string
  hierarchy_detected: boolean
  dimensions: ClassificationStructureDimension[]
}

export interface CatalogSegmentationItem {
  segment: string
  count: number
  pct: number
}

export interface CatalogSegmentationResult {
  column: string
  total: number
  segments: CatalogSegmentationItem[]
}

export interface ExecutiveFinding {
  analysis_id: string
  title: string
  summary: string
  severity: AnalysisSeverity
  evidence: string
  business_impact: string
  recommendation: string
  sample_rows: string[]
}

export interface CatalogOverview {
  total_rows: number
  total_columns: number
  analyzed_columns: number
  selected_analyses: number
  detected_dtypes: DistributionItem[]
}

export interface CodeSegment {
  position: number
  typical_length: number
  pattern: string
}

export interface CodeCompositionResult {
  column: string
  composition_type: string
  unique_rate: number
  duplicate_count: number
  has_separators: boolean
  separator_chars: string[]
  segment_count: number
  segments: CodeSegment[]
  dominant_format: string
  sample_values: string[]
}

export interface StockItem {
  code: string
  stock: number
  location: string
}

export interface LocationStock {
  location: string
  total_stock: number
  item_count: number
  zero_stock_count: number
}

export interface StockRankingResult {
  column: string
  total_stock: number
  avg_stock: number
  zero_stock_count: number
  zero_stock_pct: number
  nonzero_items: number
  top_items: StockItem[]
  by_location: LocationStock[]
}

export interface RawMetrics {
  completeness: CompletenessResult[]
  exact_duplicates: DuplicatesResult[]
  fuzzy_duplicates: DuplicatesResult[]
  token_duplicates: DuplicatesResult[]
  distribution: DistributionResult[]
  text_quality: TextQualityResult[]
  language: LanguageResult[]
  uom: UomResult[]
  classification: ClassificationResult[]
  enrichment: EnrichmentResult | null
  information_sufficiency: InformationSufficiencyResult[]
  taxonomy_consistency: TaxonomyConsistencyResult[]
  value_standardization: ValueStandardizationResult[]
  classification_structure: ClassificationStructureResult[]
  catalog_segmentation: CatalogSegmentationResult[]
  code_composition: CodeCompositionResult[]
  stock_ranking: StockRankingResult[]
}

export interface SessionResults {
  session_id: string
  document_context: DocumentContext
  catalog_overview: CatalogOverview | null
  executive_findings: ExecutiveFinding[]
  raw_metrics: RawMetrics
  operational_consequences: string[]
  expected_benefits: string[]
  completeness: CompletenessResult[]
  exact_duplicates: DuplicatesResult[]
  fuzzy_duplicates: DuplicatesResult[]
  distribution: DistributionResult[]
  text_quality: TextQualityResult[]
  language: LanguageResult[]
  uom: UomResult[]
  classification: ClassificationResult[]
  enrichment: EnrichmentResult | null
}

