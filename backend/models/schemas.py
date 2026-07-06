from typing import Any, Literal

from pydantic import BaseModel, Field


AnalysisStateId = Literal["recommended", "available", "requires_configuration", "not_applicable"]
AnalysisSeverity = Literal["info", "medium", "high", "critical"]
DtypeDetected = Literal["text", "numeric", "code", "categorical", "mixed"]


class AnalysisParamOption(BaseModel):
    label: str
    value: str


class AnalysisParamDefinition(BaseModel):
    key: str
    label: str
    type: Literal["range", "number", "select", "text"]
    required: bool = False
    scope: Literal["analysis", "document"] = "analysis"
    min: float | None = None
    max: float | None = None
    step: float | None = None
    default: Any = None
    placeholder: str | None = None
    options: list[AnalysisParamOption] = Field(default_factory=list)


class AnalysisCatalogItem(BaseModel):
    id: str
    label: str
    description: str
    category: str
    compatible_dtypes: list[DtypeDetected] = Field(default_factory=list)
    default_selected: bool = False
    result_bucket: str
    supports_examples: bool = True
    required_columns: list[str] = Field(default_factory=list)
    required_params: list[AnalysisParamDefinition] = Field(default_factory=list)
    hidden: bool = False


class AnalysisState(BaseModel):
    analysis_id: str
    state: AnalysisStateId
    reason: str | None = None


class SelectedAnalysisConfig(BaseModel):
    analysis_id: str
    enabled: bool = True
    params: dict[str, Any] = Field(default_factory=dict)


class DocumentContext(BaseModel):
    client_name: str = "Cliente no especificado"
    project_name: str = "Diagnóstico de catálogo"
    source_system: str = "Archivo Excel"
    catalog_scope: str = "Catálogo cargado en la sesión actual"
    cut_off_date: str = ""
    scope_notes: str = ""


class UploadResponse(BaseModel):
    session_id: str
    sheets: list[str]
    row_count: int
    col_count: int
    preview_rows: list[dict[str, Any]]


class ColumnProfile(BaseModel):
    name: str
    dtype_detected: DtypeDetected
    null_rate: float
    null_count: int
    cardinality_ratio: float
    unique_count: int
    avg_length: float
    sample_values: list[str]
    suggested_analyses: list[str] = Field(default_factory=list)
    analysis_states: list[AnalysisState] = Field(default_factory=list)


class ProfilingResponse(BaseModel):
    session_id: str
    sheet_name: str
    total_rows: int
    columns: list[ColumnProfile]


class ColumnAnalysisConfig(BaseModel):
    col_name: str
    selected_analyses: list[SelectedAnalysisConfig] = Field(default_factory=list)


class AnalyzeRequest(BaseModel):
    session_id: str
    column_configs: list[ColumnAnalysisConfig]
    document_context: DocumentContext = Field(default_factory=DocumentContext)


class AnalyzeResponse(BaseModel):
    job_id: str


class JobStatus(BaseModel):
    job_id: str
    status: str
    progress: float
    error: str | None = None


class CompletenessResult(BaseModel):
    column: str
    total: int
    filled: int
    null_count: int
    null_rate: float


class DuplicateGroup(BaseModel):
    group_id: int
    count: int
    values: list[str]
    similarity: float | None = None


class DuplicatesResult(BaseModel):
    column: str
    mode: str
    total_duplicated_rows: int
    group_count: int
    groups: list[DuplicateGroup]


class DistributionItem(BaseModel):
    value: str
    count: int
    pct: float


class DistributionResult(BaseModel):
    column: str
    top_n: int
    total_unique: int
    items: list[DistributionItem]
    others_count: int


class TextQualityResult(BaseModel):
    column: str
    min_length: int
    max_length: int
    avg_length: float
    all_caps_count: int
    special_chars_count: int
    encoding_issues_count: int
    empty_count: int


class LanguageItem(BaseModel):
    value: str
    count: int
    pct: float


class LanguageResult(BaseModel):
    column: str
    distribution: list[LanguageItem]


class UomVariation(BaseModel):
    canonical: str
    variations: list[str]
    count: int


class UomResult(BaseModel):
    column: str
    total_unique: int
    standardizable_groups: int
    variations: list[UomVariation]
    suggested_base_units: list[str] = Field(default_factory=list)


class ClassificationResult(BaseModel):
    unspsc_col: str
    desc_col: str
    total: int
    correct: int
    incorrect: int
    correct_pct: float
    top_errors: list[DistributionItem]


class EnrichmentResult(BaseModel):
    columns_evaluated: list[str]
    avg_score: float
    score_distribution: list[DistributionItem]


class InformationSufficiencyResult(BaseModel):
    column: str
    insufficient_count: int
    insufficient_pct: float
    sample_values: list[str] = Field(default_factory=list)


class TaxonomyConsistencyResult(BaseModel):
    column: str
    consistency_pct: float
    dominant_pattern: str
    inconsistent_count: int
    sample_values: list[str] = Field(default_factory=list)


class ValueStandardizationGroup(BaseModel):
    canonical: str
    variants: list[str]
    count: int


class ValueStandardizationResult(BaseModel):
    column: str
    total_unique: int
    standardizable_groups: int
    groups: list[ValueStandardizationGroup] = Field(default_factory=list)


class ClassificationStructureDimension(BaseModel):
    name: str
    coverage_pct: float
    unique_count: int


class ClassificationStructureResult(BaseModel):
    column: str
    hierarchy_detected: bool
    dimensions: list[ClassificationStructureDimension] = Field(default_factory=list)


class CatalogSegmentationItem(BaseModel):
    segment: str
    count: int
    pct: float


class CatalogSegmentationResult(BaseModel):
    column: str
    total: int
    segments: list[CatalogSegmentationItem] = Field(default_factory=list)


class CodeSegment(BaseModel):
    position: int
    typical_length: int
    pattern: str


class CodeCompositionResult(BaseModel):
    column: str
    composition_type: str
    unique_rate: float
    duplicate_count: int
    has_separators: bool
    separator_chars: list[str]
    segment_count: int
    segments: list[CodeSegment]
    dominant_format: str
    sample_values: list[str] = Field(default_factory=list)


class StockItem(BaseModel):
    code: str
    stock: float
    location: str


class LocationStock(BaseModel):
    location: str
    total_stock: float
    item_count: int
    zero_stock_count: int


class StockRankingResult(BaseModel):
    column: str
    total_stock: float
    avg_stock: float
    zero_stock_count: int
    zero_stock_pct: float
    nonzero_items: int
    top_items: list[StockItem] = Field(default_factory=list)
    by_location: list[LocationStock] = Field(default_factory=list)


class ExecutiveFinding(BaseModel):
    analysis_id: str
    title: str
    summary: str
    severity: AnalysisSeverity
    evidence: str
    business_impact: str
    recommendation: str
    sample_rows: list[str] = Field(default_factory=list)


class CatalogOverview(BaseModel):
    total_rows: int
    total_columns: int
    analyzed_columns: int
    selected_analyses: int
    detected_dtypes: list[DistributionItem] = Field(default_factory=list)


class RawMetrics(BaseModel):
    completeness: list[CompletenessResult] = Field(default_factory=list)
    exact_duplicates: list[DuplicatesResult] = Field(default_factory=list)
    fuzzy_duplicates: list[DuplicatesResult] = Field(default_factory=list)
    token_duplicates: list[DuplicatesResult] = Field(default_factory=list)
    distribution: list[DistributionResult] = Field(default_factory=list)
    text_quality: list[TextQualityResult] = Field(default_factory=list)
    language: list[LanguageResult] = Field(default_factory=list)
    uom: list[UomResult] = Field(default_factory=list)
    classification: list[ClassificationResult] = Field(default_factory=list)
    enrichment: EnrichmentResult | None = None
    information_sufficiency: list[InformationSufficiencyResult] = Field(default_factory=list)
    taxonomy_consistency: list[TaxonomyConsistencyResult] = Field(default_factory=list)
    value_standardization: list[ValueStandardizationResult] = Field(default_factory=list)
    classification_structure: list[ClassificationStructureResult] = Field(default_factory=list)
    catalog_segmentation: list[CatalogSegmentationResult] = Field(default_factory=list)
    code_composition: list[CodeCompositionResult] = Field(default_factory=list)
    stock_ranking: list[StockRankingResult] = Field(default_factory=list)


class SessionResults(BaseModel):
    session_id: str
    document_context: DocumentContext = Field(default_factory=DocumentContext)
    catalog_overview: CatalogOverview | None = None
    executive_findings: list[ExecutiveFinding] = Field(default_factory=list)
    raw_metrics: RawMetrics = Field(default_factory=RawMetrics)
    operational_consequences: list[str] = Field(default_factory=list)
    expected_benefits: list[str] = Field(default_factory=list)
    completeness: list[CompletenessResult] = Field(default_factory=list)
    exact_duplicates: list[DuplicatesResult] = Field(default_factory=list)
    fuzzy_duplicates: list[DuplicatesResult] = Field(default_factory=list)
    distribution: list[DistributionResult] = Field(default_factory=list)
    text_quality: list[TextQualityResult] = Field(default_factory=list)
    language: list[LanguageResult] = Field(default_factory=list)
    uom: list[UomResult] = Field(default_factory=list)
    classification: list[ClassificationResult] = Field(default_factory=list)
    enrichment: EnrichmentResult | None = None
