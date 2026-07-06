import re
import pandas as pd
from models.schemas import ClassificationResult, DistributionItem


# ── Migrado de utils/helpers.py ───────────────────────────────────────────────

def extraer_producto_unspc(texto_unspc: str) -> str:
    """Migrado de helpers.py lineas 61-71."""
    if pd.isna(texto_unspc) or not texto_unspc:
        return ""
    patron = r"^[^\s]+(?:\s*-\s*|\s+)(.*)"
    match = re.match(patron, texto_unspc)
    if match:
        return match.group(1).strip()
    return texto_unspc.strip()


def extraer_primera_parte_desc_larga(desc_larga: str) -> str:
    """Migrado de helpers.py lineas 75-79."""
    if pd.isna(desc_larga) or not desc_larga:
        return ""
    partes = desc_larga.split(",", maxsplit=1)
    return partes[0].strip()


def extraer_caracteristicas(desc_larga: str) -> list[str]:
    """Migrado de helpers.py lineas 83-96."""
    if pd.isna(desc_larga) or not desc_larga.strip():
        return []
    partes = desc_larga.split(",")
    caracteristicas = []
    for p in partes:
        p = p.strip()
        if ":" in p:
            etiqueta = p.split(":", maxsplit=1)[0].strip()
            caracteristicas.append(etiqueta)
    return caracteristicas


# ── Analyzer ──────────────────────────────────────────────────────────────────

def run(df: pd.DataFrame, col_name: str, params: dict) -> ClassificationResult:
    """
    Valida coherencia UNSPSC: compara texto del Producto UNSPSC con el inicio
    de la Descripción Larga.
    params:
      - unspsc_col: nombre de la columna UNSPSC (default: col_name)
      - desc_larga_col: nombre de la columna de descripción larga
    """
    unspsc_col = params.get("unspsc_col", col_name)
    desc_col = params.get("desc_larga_col", "")

    if not desc_col or desc_col not in df.columns or unspsc_col not in df.columns:
        return ClassificationResult(
            unspsc_col=unspsc_col, desc_col=desc_col,
            total=0, correct=0, incorrect=0, correct_pct=0.0, top_errors=[],
        )

    unspsc_parsed = df[unspsc_col].fillna("").astype(str).apply(extraer_producto_unspc)
    desc_inicio = df[desc_col].fillna("").astype(str).apply(extraer_primera_parte_desc_larga)

    match = unspsc_parsed.str.lower().str.strip() == desc_inicio.str.lower().str.strip()

    total = len(df)
    correct = int(match.sum())
    incorrect = total - correct

    # Top 10 errores más frecuentes por valor UNSPSC
    error_counts = df[~match][unspsc_col].value_counts().head(10)
    top_errors = [
        DistributionItem(value=str(v), count=int(c), pct=round(c / total * 100, 2))
        for v, c in error_counts.items()
    ]

    return ClassificationResult(
        unspsc_col=unspsc_col,
        desc_col=desc_col,
        total=total,
        correct=correct,
        incorrect=incorrect,
        correct_pct=round(correct / total * 100, 2) if total > 0 else 0.0,
        top_errors=top_errors,
    )
