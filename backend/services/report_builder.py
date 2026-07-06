from models.schemas import (
    CatalogOverview, DistributionItem, ExecutiveFinding, RawMetrics, SessionResults,
)
from services.analysis_catalog import summarize_dtype_distribution


# ── Auto-detección de columnas clave ─────────────────────────────────────────

def _detect_key_columns(df) -> tuple[str | None, str | None]:
    """
    Detecta (codigo_col, desc_col) por contenido, no por nombre.

    codigo_col → alta unicidad, valores cortos, patrón alfanumérico dominante.
    desc_col   → mayor longitud promedio de texto con espacios naturales.
    """
    total = len(df)
    if total == 0:
        return None, None

    best_code = (None, -1.0)
    best_desc = (None, -1.0)

    for col in df.columns:
        series = df[col].dropna().astype(str).str.strip()
        n = len(series)
        if n < total * 0.85:   # columna con >15% nulos → no es buen identificador
            continue

        unique_ratio = series.nunique() / n if n > 0 else 0
        avg_len = series.str.len().mean()

        # Puntuación de código: unicidad alta + valores cortos + patrón alfanumérico
        if unique_ratio > 0.5 and avg_len <= 30:
            alnum_ratio = series.str.match(r'^[A-Za-z0-9\-_\./]+$').mean()
            length_factor = max(0.0, 1.0 - max(0, avg_len - 8) / 22)
            code_score = unique_ratio * (0.35 + 0.65 * alnum_ratio) * (0.6 + 0.4 * length_factor)
            if code_score > best_code[1]:
                best_code = (col, code_score)

        # Puntuación de descripción: texto largo con espacios naturales
        space_ratio = series.str.contains(' ').mean()
        if avg_len > 12 and space_ratio > 0.25:
            desc_score = min(avg_len, 120) * (0.4 + 0.6 * space_ratio)
            if desc_score > best_desc[1]:
                best_desc = (col, desc_score)

    codigo_col = best_code[0]
    desc_col = best_desc[0]
    if codigo_col and codigo_col == desc_col:
        desc_col = None
    return codigo_col, desc_col


def _lookup_row_context(df, col: str, val: str, codigo_col: str | None, desc_col: str | None) -> dict:
    """Devuelve {'code': ..., 'desc': ...} buscando la fila donde col == val."""
    try:
        mask = df[col].fillna('').astype(str).str.strip() == str(val).strip()
        rows = df[mask]
        if rows.empty:
            return {'code': '', 'desc': val}
        row = rows.iloc[0]

        def clean(v: object) -> str:
            s = str(v).strip()
            return '' if s in ('nan', 'None', '') else s

        code = clean(row[codigo_col]) if codigo_col and codigo_col != col else ''
        desc = clean(row[desc_col]) if desc_col and desc_col != col else ''
        return {'code': code, 'desc': desc or val}
    except Exception:
        return {'code': '', 'desc': val}


def _fmt(ctx: dict) -> str:
    """Formatea {'code', 'desc'} como 'CODIGO — Descripción'."""
    if ctx['code'] and ctx['desc']:
        return f"{ctx['code']} — {ctx['desc']}"
    return ctx['desc'] or ctx['code'] or ''


def _null_samples(df, col: str, codigo_col: str | None, desc_col: str | None, max_rows: int = 5) -> list[str]:
    """Retorna ejemplos de filas donde col está vacío, con contexto código-descripción."""
    null_mask = df[col].isna() | (df[col].fillna('').astype(str).str.strip() == '')
    results = []
    for _, row in df[null_mask].head(max_rows).iterrows():
        def clean(c: str | None) -> str:
            if not c or c not in df.columns:
                return ''
            v = str(row.get(c, '')).strip()
            return '' if v in ('nan', 'None', '') else v

        code = clean(codigo_col) if codigo_col and codigo_col != col else ''
        desc = clean(desc_col) if desc_col and desc_col != col else ''
        label = ' — '.join(p for p in [code, desc] if p)
        if label:
            results.append(label)
    return results


# ── Severidad ────────────────────────────────────────────────────────────────

def _severity_from_pct(pct: float, high: float, critical: float) -> str:
    if pct >= critical:
        return "critical"
    if pct >= high:
        return "high"
    if pct > 0:
        return "medium"
    return "info"


# ── Construcción de hallazgos ─────────────────────────────────────────────────

def _build_findings(raw: RawMetrics, df=None) -> list[ExecutiveFinding]:
    findings: list[ExecutiveFinding] = []
    codigo_col, desc_col = _detect_key_columns(df) if df is not None else (None, None)

    # Completitud
    for item in raw.completeness:
        pct = round(item.null_rate * 100, 2)
        if pct <= 5:
            continue
        samples = _null_samples(df, item.column, codigo_col, desc_col) if df is not None else []
        findings.append(ExecutiveFinding(
            analysis_id="completeness",
            title=f"Completitud insuficiente en {item.column}",
            summary=f"La columna presenta {pct}% de registros vacíos o nulos ({item.null_count:,} de {item.total:,}).",
            severity=_severity_from_pct(pct, 15, 30),
            evidence=f"{item.null_count:,} registros sin dato sobre {item.total:,} totales.",
            business_impact="Impide búsquedas, compras y clasificaciones confiables sobre este campo.",
            recommendation="Definir la obligatoriedad del campo y ejecutar un plan de diligenciamiento.",
            sample_rows=samples,
        ))

    # Información insuficiente
    for item in raw.information_sufficiency:
        if item.insufficient_pct <= 0:
            continue
        findings.append(ExecutiveFinding(
            analysis_id="information_sufficiency",
            title=f"Descripciones insuficientes en {item.column}",
            summary=f"{item.insufficient_pct:.1f}% de los valores no entregan contexto suficiente para compra o catalogación.",
            severity=_severity_from_pct(item.insufficient_pct, 10, 25),
            evidence=f"{item.insufficient_count:,} registros marcados como genéricos o demasiado cortos.",
            business_impact="Dificulta la homologación, eleva errores operativos y reduce la calidad del maestro.",
            recommendation="Definir estructura mínima de descripción y enriquecer los registros genéricos.",
            sample_rows=item.sample_values[:6],
        ))

    # Consistencia taxonómica
    for item in raw.taxonomy_consistency:
        inconsistency_pct = round(100 - item.consistency_pct, 2)
        if inconsistency_pct <= 10:
            continue
        findings.append(ExecutiveFinding(
            analysis_id="taxonomy_consistency",
            title=f"Patrón descriptivo inestable en {item.column}",
            summary=f"Solo {item.consistency_pct:.1f}% de los textos siguen el patrón dominante «{item.dominant_pattern}».",
            severity=_severity_from_pct(inconsistency_pct, 20, 35),
            evidence=f"{item.inconsistent_count:,} registros se apartan del patrón dominante detectado.",
            business_impact="Complica la construcción de taxonomías, búsqueda inteligente y procesos de normalización.",
            recommendation="Definir una sintaxis objetivo para las descripciones y estandarizar el orden de atributos.",
            sample_rows=item.sample_values[:6],
        ))

    # Estandarización de valores
    for item in raw.value_standardization:
        if item.standardizable_groups <= 0:
            continue
        findings.append(ExecutiveFinding(
            analysis_id="value_standardization",
            title=f"Valores equivalentes no estandarizados en {item.column}",
            summary=f"Se identificaron {item.standardizable_groups} grupos de abreviaturas o variantes equivalentes ({item.total_unique:,} valores únicos).",
            severity="medium" if item.standardizable_groups < 8 else "high",
            evidence=f"{item.total_unique:,} valores únicos; grupos con variantes consolidables detectados.",
            business_impact="Reduce consistencia analítica y dificulta reglas automatizadas sobre atributos del catálogo.",
            recommendation="Definir diccionarios canónicos y aplicar homologación de valores equivalentes.",
            sample_rows=[v for grp in item.groups[:4] for v in grp.variants[:3]],
        ))

    # Duplicados exactos
    for item in raw.exact_duplicates:
        if item.total_duplicated_rows <= 0:
            continue
        avg_per_group = round(item.total_duplicated_rows / max(item.group_count, 1), 1)
        samples: list[str] = []
        for group in item.groups[:6]:
            if not group.values:
                continue
            if df is not None:
                ctx = _lookup_row_context(df, item.column, group.values[0], codigo_col, desc_col)
                label = _fmt(ctx)
            else:
                label = group.values[0]
            samples.append(f"{group.count}×  {label}")
        findings.append(ExecutiveFinding(
            analysis_id="exact_duplicates",
            title=f"Duplicados exactos en {item.column}",
            summary=f"Se detectaron {item.total_duplicated_rows:,} filas con valores idénticos en {item.group_count:,} grupos (promedio {avg_per_group} filas/grupo).",
            severity="high" if item.total_duplicated_rows >= 20 else "medium",
            evidence=f"{item.group_count:,} grupos con contenido exactamente igual en la columna analizada.",
            business_impact="Genera dispersión del gasto, ambigüedad operativa y errores de conteo en el catálogo.",
            recommendation="Consolidar registros equivalentes y definir reglas de alta para evitar recurrencia.",
            sample_rows=samples,
        ))

    # Duplicados por reordenamiento de tokens
    for item in raw.token_duplicates:
        if item.group_count <= 0:
            continue
        samples = []
        for group in item.groups[:6]:
            if len(group.values) < 2:
                continue
            samples.append(f"«{group.values[0]}»  ⟺  «{group.values[1]}»")
        findings.append(ExecutiveFinding(
            analysis_id="token_duplicates",
            title=f"Duplicados por reordenamiento en {item.column}",
            summary=f"Se identificaron {item.group_count:,} grupos con las mismas palabras en distinto orden ({item.total_duplicated_rows:,} filas afectadas).",
            severity="medium" if item.group_count < 10 else "high",
            evidence=f"Cada grupo agrupa variantes semánticamente idénticas que solo difieren en el orden de los términos.",
            business_impact="Genera registros duplicados invisibles para búsquedas exactas, afectando consolidación y análisis de catálogo.",
            recommendation="Definir un orden canónico para las descripciones y consolidar las variantes detectadas.",
            sample_rows=samples,
        ))

    # Duplicados fuzzy
    for item in raw.fuzzy_duplicates:
        if item.group_count <= 0:
            continue
        samples = []
        for group in item.groups[:5]:
            if len(group.values) < 2:
                continue
            val_a, val_b = group.values[0], group.values[1]
            if df is not None:
                ctx_a = _lookup_row_context(df, item.column, val_a, codigo_col, desc_col)
                ctx_b = _lookup_row_context(df, item.column, val_b, codigo_col, desc_col)
                label_a = _fmt(ctx_a)
                label_b = _fmt(ctx_b)
            else:
                label_a, label_b = val_a, val_b
            samples.append(f"{label_a}  ≈  {label_b}")
        findings.append(ExecutiveFinding(
            analysis_id="fuzzy_duplicates",
            title=f"Posibles duplicados similares en {item.column}",
            summary=f"Se encontraron {item.group_count:,} grupos de valores parecidos que ameritan revisión y homologación ({item.total_duplicated_rows:,} filas afectadas).",
            severity="high" if item.group_count >= 10 else "medium",
            evidence=f"Cada par representa variantes del mismo concepto descritas con texto diferente.",
            business_impact="Dispersión semántica, posible duplicación de compras y dificultad para estandarizar el catálogo.",
            recommendation="Revisar los grupos propuestos y consolidar variantes textuales equivalentes.",
            sample_rows=samples,
        ))

    # UOM
    for item in raw.uom:
        if item.standardizable_groups <= 0:
            continue
        samples = []
        for group in item.variations[:4]:
            for variant in group.variations[:2]:
                if df is not None:
                    ctx = _lookup_row_context(df, item.column, variant, codigo_col, desc_col)
                    label = _fmt(ctx)
                    samples.append(f"«{variant}» → {group.canonical}  |  {label}")
                else:
                    samples.append(f"«{variant}» → {group.canonical}")
        findings.append(ExecutiveFinding(
            analysis_id="uom_standardization",
            title=f"Variantes de unidad de medida en {item.column}",
            summary=f"Se detectaron {item.standardizable_groups} grupos de unidades estandarizables sobre {item.total_unique:,} valores únicos.",
            severity="medium" if item.standardizable_groups < 5 else "high",
            evidence=f"Variantes no canónicas que deberían unificarse a una sola forma estándar.",
            business_impact="Afecta conversiones, requisiciones y consolidación de consumos entre centros y almacenes.",
            recommendation="Definir catálogo canónico de UOM y homologar variantes al cargar o depurar datos.",
            sample_rows=samples,
        ))

    # Clasificación UNSPSC
    for item in raw.classification:
        if item.total <= 0:
            continue
        incorrect_pct = round(100 - item.correct_pct, 2)
        if incorrect_pct <= 0:
            continue
        findings.append(ExecutiveFinding(
            analysis_id="classification_validation",
            title="Inconsistencia entre clasificación y descripción",
            summary=f"El {incorrect_pct:.1f}% de los registros no es consistente entre {item.unspsc_col} y {item.desc_col}.",
            severity=_severity_from_pct(incorrect_pct, 10, 25),
            evidence=f"Acierto: {item.correct_pct:.1f}% sobre {item.total:,} registros evaluados.",
            business_impact="Compromete reportes, analítica de gasto y gobierno del maestro de catálogo.",
            recommendation="Revisar reglas de asignación UNSPSC y fortalecer relación con descripción larga.",
            sample_rows=[entry.value for entry in item.top_errors[:5]],
        ))

    # Composición del código
    for item in raw.code_composition:
        dup_pct = round((1 - item.unique_rate) * 100, 2)
        type_labels = {
            'consecutivo': 'consecutivo (numérico secuencial)',
            'semi_inteligente': f'semi-inteligente con separador «{"», «".join(item.separator_chars)}» — {item.segment_count} segmentos',
            'numerico_por_rangos': 'numérico por rangos',
            'alfanumerico': 'alfanumérico',
            'mixto': 'mixto (sin patrón dominante claro)',
            'sin_datos': 'sin datos suficientes',
        }
        type_label = type_labels.get(item.composition_type, item.composition_type)
        findings.append(ExecutiveFinding(
            analysis_id="code_composition",
            title=f"Composición del código: {item.column}",
            summary=f"El esquema de codificación es {type_label}. Unicidad: {item.unique_rate * 100:.1f}% ({item.duplicate_count:,} códigos duplicados).",
            severity="high" if dup_pct > 5 else "info",
            evidence=f"Patrón dominante detectado: «{item.dominant_format}». {item.duplicate_count:,} registros comparten código con al menos otro.",
            business_impact="Un esquema de código con duplicados o sin estructura clara impide la trazabilidad y la integración con sistemas ERP.",
            recommendation="Definir un esquema de codificación estándar y depurar los códigos duplicados antes de migrar al maestro.",
            sample_rows=item.sample_values[:6],
        ))

    # Stock
    for item in raw.stock_ranking:
        findings.append(ExecutiveFinding(
            analysis_id="stock_ranking",
            title=f"Stock actual: {item.column}",
            summary=f"Stock total: {item.total_stock:,.0f} unidades. {item.zero_stock_pct:.1f}% de los ítems ({item.zero_stock_count:,}) tienen stock cero.",
            severity="high" if item.zero_stock_pct > 50 else "medium" if item.zero_stock_pct > 30 else "info",
            evidence=f"{item.nonzero_items:,} ítems con stock activo sobre {item.zero_stock_count + item.nonzero_items:,} totales.",
            business_impact="Un alto porcentaje de ítems con stock cero puede indicar materiales obsoletos, codificaciones duplicadas o fallas en el registro de movimientos.",
            recommendation="Depurar ítems sin stock; validar si son obsoletos, duplicados o errores de captura.",
            sample_rows=[f"{r.code} — {r.stock:,.0f} u.  {r.location}".strip(' —') for r in item.top_items[:6]],
        ))

    severity_order = {"critical": 0, "high": 1, "medium": 2, "info": 3}
    findings.sort(key=lambda f: severity_order[f.severity])
    return findings


# ── Construcción del resultado completo ───────────────────────────────────────

def build_session_results(
    session_id: str,
    df,
    document_context,
    raw: RawMetrics,
    selected_analysis_count: int,
    analyzed_columns: int,
) -> SessionResults:
    findings = _build_findings(raw, df)

    overview = CatalogOverview(
        total_rows=len(df),
        total_columns=len(df.columns),
        analyzed_columns=analyzed_columns,
        selected_analyses=selected_analysis_count,
        detected_dtypes=[DistributionItem(**item) for item in summarize_dtype_distribution(raw_dtype_list(df))],
    )

    # Consecuencias y beneficios basados en los hallazgos reales
    null_findings = [f for f in findings if f.analysis_id == 'completeness']
    fuzzy_findings = [f for f in findings if f.analysis_id == 'fuzzy_duplicates']
    exact_findings = [f for f in findings if f.analysis_id == 'exact_duplicates']
    token_dup_findings = [f for f in findings if f.analysis_id == 'token_duplicates']
    uom_findings = [f for f in findings if f.analysis_id == 'uom_standardization']
    desc_findings = [f for f in findings if f.analysis_id in ('information_sufficiency', 'taxonomy_consistency')]
    stock_findings = [f for f in findings if f.analysis_id == 'stock_ranking']

    consequences: list[str] = []
    benefits: list[str] = []

    if null_findings:
        cols = ', '.join(f.title.split('en ', 1)[-1] for f in null_findings[:2])
        consequences.append(
            f"Campos con alto porcentaje de datos vacíos ({cols}) "
            f"obstaculizan búsquedas, clasificaciones y procesos de compra."
        )
    if fuzzy_findings:
        total_groups = sum(r.group_count for r in raw.fuzzy_duplicates)
        consequences.append(
            f"Los {total_groups:,} grupos de posibles duplicados similares generan dispersión "
            f"del catálogo y dificultan la consolidación de la demanda."
        )
    if exact_findings:
        total_exact = sum(r.total_duplicated_rows for r in raw.exact_duplicates)
        consequences.append(
            f"Se detectaron {total_exact:,} filas con duplicidad exacta que producen "
            f"ambigüedad operativa y posibles errores de abastecimiento."
        )
    if uom_findings:
        consequences.append(
            "Las variantes de unidad de medida no estandarizadas afectan conversiones, "
            "requisiciones y análisis de consumo entre centros y almacenes."
        )
    if stock_findings:
        total_zero = sum(r.zero_stock_count for r in raw.stock_ranking)
        consequences.append(
            f"Se detectaron {total_zero:,} ítems con stock cero, lo que puede indicar materiales obsoletos "
            f"o fallas en el registro de movimientos de inventario."
        )
    if desc_findings:
        consequences.append(
            "Las inconsistencias descriptivas dificultan la búsqueda inteligente, "
            "la homologación y el gobierno del dato maestro."
        )
    if not consequences:
        consequences = [
            "Las brechas detectadas reducen la confiabilidad del catálogo "
            "en operaciones de compra, abastecimiento y control de inventarios."
        ]

    if null_findings or desc_findings:
        benefits.append(
            "El diligenciamiento de campos críticos y la estandarización descriptiva "
            "habilitarán búsquedas más precisas y reducirán tiempos en procesos de compra."
        )
    if token_dup_findings:
        total_token = sum(r.group_count for r in raw.token_duplicates)
        consequences.append(
            f"Los {total_token:,} grupos de duplicados por reordenamiento de palabras "
            f"pasan inadvertidos en búsquedas exactas y multiplican entradas equivalentes en el catálogo."
        )
    if fuzzy_findings or exact_findings or token_dup_findings:
        benefits.append(
            "La consolidación de registros duplicados o similares disminuirá la dispersión "
            "del catálogo y mejorará el control de inventarios y el análisis de gasto."
        )
    if uom_findings:
        benefits.append(
            "La estandarización de unidades de medida eliminará errores de conversión "
            "y facilitará la consolidación de demanda entre centros y almacenes."
        )
    benefits.append(
        "Un maestro de materiales de calidad eleva la confiabilidad de los reportes ERP "
        "y apoya la toma de decisiones operativas y estratégicas."
    )
    benefits.append(
        "Proporciona las bases para automatizar procesos técnicos y administrativos "
        "en catalogación y abastecimiento."
    )

    return SessionResults(
        session_id=session_id,
        document_context=document_context,
        catalog_overview=overview,
        executive_findings=findings,
        raw_metrics=raw,
        operational_consequences=consequences,
        expected_benefits=benefits,
        completeness=raw.completeness,
        exact_duplicates=raw.exact_duplicates,
        fuzzy_duplicates=raw.fuzzy_duplicates,
        distribution=raw.distribution,
        text_quality=raw.text_quality,
        language=raw.language,
        uom=raw.uom,
        classification=raw.classification,
        enrichment=raw.enrichment,
    )


def raw_dtype_list(df) -> list[str]:
    detected = []
    for dtype in df.dtypes:
        kind = str(dtype)
        detected.append("numeric" if ("int" in kind or "float" in kind) else "text")
    return detected
