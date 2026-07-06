import pandas as pd

from models.schemas import ClassificationStructureDimension, ClassificationStructureResult

_STRUCTURE_TOKENS = {
    "tipo": "Tipo",
    "grupo": "Grupo",
    "categoria": "Categoria",
    "familia": "Familia",
    "subcategoria": "Subcategoria",
    "unspsc": "UNSPSC",
    "centro": "Centro",
    "almacen": "Almacen",
    "clase": "Clase",
}


def run(df: pd.DataFrame, col_name: str, params: dict) -> ClassificationStructureResult:
    dimensions: list[ClassificationStructureDimension] = []
    matched = 0
    for column in df.columns:
        normalized = str(column).lower()
        for token, label in _STRUCTURE_TOKENS.items():
            if token in normalized:
                series = df[column].fillna("").astype(str).str.strip()
                non_empty = series[series != ""]
                coverage = round(len(non_empty) / len(df) * 100, 2) if len(df) else 0.0
                dimensions.append(
                    ClassificationStructureDimension(
                        name=label if label not in [dim.name for dim in dimensions] else str(column),
                        coverage_pct=coverage,
                        unique_count=int(non_empty.nunique()),
                    )
                )
                matched += 1
                break

    return ClassificationStructureResult(
        column=col_name,
        hierarchy_detected=matched >= 2,
        dimensions=dimensions,
    )
