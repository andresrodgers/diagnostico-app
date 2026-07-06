from __future__ import annotations

import re
import unicodedata
from collections import Counter

from models.schemas import AnalysisCatalogItem, AnalysisParamDefinition, AnalysisState


def _normalize_name(name: str) -> str:
    text = unicodedata.normalize("NFKD", str(name)).encode("ASCII", "ignore").decode()
    return re.sub(r"\s+", " ", text.lower()).strip()


ANALYSIS_CATALOG: dict[str, AnalysisCatalogItem] = {
    "completeness": AnalysisCatalogItem(
        id="completeness",
        label="Completitud",
        description="Calcula campos vacios y porcentaje de completitud por columna.",
        category="completitud",
        compatible_dtypes=["text", "numeric", "code", "categorical", "mixed"],
        default_selected=True,
        result_bucket="completeness",
        supports_examples=False,
    ),
    "text_quality": AnalysisCatalogItem(
        id="text_quality",
        label="Calidad de texto",
        description="Mide longitud minima, maxima y promedio; vacios, mayusculas y caracteres especiales.",
        category="calidad_descriptiva",
        compatible_dtypes=["text", "mixed", "code"],
        default_selected=False,
        result_bucket="text_quality",
    ),
    "information_sufficiency": AnalysisCatalogItem(
        id="information_sufficiency",
        label="Descripciones genéricas",
        description="Detecta descripciones demasiado genericas o insuficientes para catalogacion y compra.",
        category="calidad_descriptiva",
        compatible_dtypes=["text", "mixed", "code"],
        default_selected=False,
        result_bucket="information_sufficiency",
        hidden=True,
    ),
    "taxonomy_consistency": AnalysisCatalogItem(
        id="taxonomy_consistency",
        label="Taxonomia",
        description="Evalua si las descripciones siguen un patron estable de construccion tecnica.",
        category="calidad_descriptiva",
        compatible_dtypes=["text", "mixed"],
        default_selected=False,
        result_bucket="taxonomy_consistency",
    ),
    "exact_duplicates": AnalysisCatalogItem(
        id="exact_duplicates",
        label="Duplicados exactos",
        description="Detecta valores repetidos exactamente iguales.",
        category="duplicidad",
        compatible_dtypes=["text", "code", "categorical", "mixed"],
        default_selected=False,
        result_bucket="exact_duplicates",
    ),
    "fuzzy_duplicates": AnalysisCatalogItem(
        id="fuzzy_duplicates",
        label="Duplicados similares",
        description="Agrupa textos parecidos con umbral de similitud configurable.",
        category="duplicidad",
        compatible_dtypes=["text", "mixed"],
        default_selected=False,
        result_bucket="fuzzy_duplicates",
        required_params=[
            AnalysisParamDefinition(
                key="threshold",
                label="Similitud minima (%)",
                type="range",
                required=True,
                min=50,
                max=100,
                step=5,
                default=85,
            )
        ],
    ),
    "token_duplicates": AnalysisCatalogItem(
        id="token_duplicates",
        label="Duplicados por reordenamiento",
        description="Detecta descripciones con las mismas palabras en distinto orden (ej. «cable 5A» y «5A cable»).",
        category="duplicidad",
        compatible_dtypes=["text", "mixed"],
        default_selected=False,
        result_bucket="token_duplicates",
    ),
    "distribution": AnalysisCatalogItem(
        id="distribution",
        label="Distribución de valores",
        description="Muestra los valores mas frecuentes y cuantos registros quedan agrupados como Otros.",
        category="estructura",
        compatible_dtypes=["text", "numeric", "categorical", "code", "mixed"],
        default_selected=False,
        result_bucket="distribution",
        supports_examples=False,
        required_params=[
            AnalysisParamDefinition(
                key="top_n",
                label="Top N valores",
                type="number",
                required=True,
                min=5,
                max=50,
                step=1,
                default=10,
            )
        ],
    ),
    "language_detection": AnalysisCatalogItem(
        id="language_detection",
        label="Idioma",
        description="Estima si el texto esta en espanol, ingles, mezcla o vacio.",
        category="calidad_descriptiva",
        compatible_dtypes=["text", "mixed", "code"],
        default_selected=False,
        result_bucket="language",
        hidden=True,
    ),
    "uom_standardization": AnalysisCatalogItem(
        id="uom_standardization",
        label="Unidades de medida",
        description="Busca variantes de unidades de medida y sugiere unidades base canonicas.",
        category="estandarizacion",
        compatible_dtypes=["text", "categorical"],
        default_selected=False,
        result_bucket="uom",
    ),
    "value_standardization": AnalysisCatalogItem(
        id="value_standardization",
        label="Variantes equivalentes",
        description="Detecta abreviaturas o variantes equivalentes no estandarizadas.",
        category="estandarizacion",
        compatible_dtypes=["text", "categorical", "mixed"],
        default_selected=False,
        result_bucket="value_standardization",
    ),
    "classification_validation": AnalysisCatalogItem(
        id="classification_validation",
        label="Validación UNSPSC",
        description="Valida coherencia entre UNSPSC y descripcion larga.",
        category="clasificacion",
        compatible_dtypes=["text", "code", "categorical", "mixed"],
        default_selected=False,
        result_bucket="classification",
        required_columns=["unspsc_col", "desc_larga_col"],
        hidden=True,
        required_params=[
            AnalysisParamDefinition(
                key="unspsc_col",
                label="Columna UNSPSC",
                type="select",
                required=True,
            ),
            AnalysisParamDefinition(
                key="desc_larga_col",
                label="Columna descripcion larga",
                type="select",
                required=True,
            ),
        ],
    ),
    "classification_structure": AnalysisCatalogItem(
        id="classification_structure",
        label="Estructura jerárquica",
        description="Mide presencia y cobertura de columnas de estructura como tipo, grupo, categoria y UNSPSC.",
        category="clasificacion",
        compatible_dtypes=["text", "categorical", "code", "mixed"],
        default_selected=False,
        result_bucket="classification_structure",
        hidden=True,
    ),
    "catalog_segmentation": AnalysisCatalogItem(
        id="catalog_segmentation",
        label="Segmentacion",
        description="Resume la composicion del catalogo, por ejemplo articulos vs servicios.",
        category="estructura",
        compatible_dtypes=["text", "categorical", "code", "mixed"],
        default_selected=False,
        result_bucket="catalog_segmentation",
        hidden=True,
    ),
    "code_composition": AnalysisCatalogItem(
        id="code_composition",
        label="Composición del código",
        description="Determina si el código es consecutivo, semi-inteligente o por rangos, y detecta su estructura de segmentos.",
        category="estructura",
        compatible_dtypes=["code", "text", "mixed"],
        default_selected=False,
        result_bucket="code_composition",
        supports_examples=False,
    ),
    "stock_ranking": AnalysisCatalogItem(
        id="stock_ranking",
        label="Análisis de stock",
        description="Rankea códigos de mayor a menor stock y resume la distribución por planta, centro y almacén.",
        category="inventario",
        compatible_dtypes=["text", "numeric", "code", "categorical", "mixed"],
        default_selected=False,
        result_bucket="stock_ranking",
        supports_examples=False,
        required_params=[
            AnalysisParamDefinition(
                key="codigo_col",
                label="Columna código",
                type="select",
                required=False,
            ),
            AnalysisParamDefinition(
                key="planta_col",
                label="Columna planta",
                type="select",
                required=False,
            ),
            AnalysisParamDefinition(
                key="centro_col",
                label="Columna centro",
                type="select",
                required=False,
            ),
            AnalysisParamDefinition(
                key="almacen_col",
                label="Columna almacén",
                type="select",
                required=False,
            ),
        ],
    ),
}


def get_analysis_catalog() -> list[AnalysisCatalogItem]:
    return list(ANALYSIS_CATALOG.values())


def get_analysis_item(analysis_id: str) -> AnalysisCatalogItem | None:
    return ANALYSIS_CATALOG.get(analysis_id)


def infer_default_analyses(
    dtype_detected: str,
    avg_length: float,
    column_name: str,
) -> list[str]:
    name = _normalize_name(column_name)
    suggested = ["completeness"]

    if dtype_detected == "code":
        suggested += ["exact_duplicates", "code_composition"]

    elif dtype_detected == "text":
        if avg_length > 30:
            suggested += ["exact_duplicates", "token_duplicates", "fuzzy_duplicates", "taxonomy_consistency", "text_quality"]
        else:
            suggested += ["text_quality"]

    elif dtype_detected == "categorical":
        is_uom = any(t in name for t in ("unidad", "uom", "umb", "medida"))
        is_location = any(t in name for t in ("planta", "centro", "almacen", "bodega", "ubicacion"))
        if is_uom:
            suggested += ["uom_standardization"]
        elif not is_location:
            suggested += ["distribution", "value_standardization"]

    elif dtype_detected == "numeric":
        is_stock = any(t in name for t in ("stock", "inventario", "cantidad", "saldo", "existencia", "disponible"))
        if is_stock:
            suggested += ["stock_ranking"]

    elif dtype_detected == "mixed":
        suggested += ["exact_duplicates", "text_quality"]

    return suggested


def build_analysis_states(
    column_name: str,
    dtype_detected: str,
    suggested_ids: list[str],
    all_column_names: list[str],
) -> list[AnalysisState]:
    states: list[AnalysisState] = []

    for item in get_analysis_catalog():
        if item.hidden:
            continue

        if dtype_detected not in item.compatible_dtypes:
            states.append(
                AnalysisState(
                    analysis_id=item.id,
                    state="not_applicable",
                    reason=f"No aplica para columnas de tipo {dtype_detected}.",
                )
            )
            continue

        if item.required_columns:
            states.append(
                AnalysisState(
                    analysis_id=item.id,
                    state="requires_configuration",
                    reason="Requiere seleccionar columnas relacionadas antes de ejecutar.",
                )
            )
            continue

        if item.id in suggested_ids:
            states.append(AnalysisState(analysis_id=item.id, state="recommended"))
        else:
            states.append(AnalysisState(analysis_id=item.id, state="available"))

    return states


def summarize_dtype_distribution(dtypes: list[str]) -> list[dict[str, float | int | str]]:
    total = len(dtypes)
    counts = Counter(dtypes)
    return [
        {
            "value": key,
            "count": count,
            "pct": round(count / total * 100, 2) if total else 0.0,
        }
        for key, count in counts.items()
    ]


def _has_structure_candidates(column_names: list[str]) -> bool:
    joined = " ".join(name.lower() for name in column_names)
    return any(token in joined for token in ("tipo", "grupo", "categoria", "unspsc", "familia", "almacen", "centro"))
