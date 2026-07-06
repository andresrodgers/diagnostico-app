import re

import pandas as pd

from models.schemas import InformationSufficiencyResult

_GENERIC_TERMS = {
    "filtro", "aceite", "anillo", "tornillo", "kit", "servicio", "repuesto",
    "material", "elemento", "pieza", "herramienta", "equipo", "insumo",
}


def run(df: pd.DataFrame, col_name: str, params: dict) -> InformationSufficiencyResult:
    series = df[col_name].fillna("").astype(str).str.strip()
    non_empty = series[series != ""]
    total = len(non_empty)

    def is_insufficient(value: str) -> bool:
        normalized = re.sub(r"\s+", " ", value.lower()).strip()
        tokens = [token for token in re.split(r"[^a-z0-9]+", normalized) if token]
        if len(normalized) <= 8:
            return True
        if len(tokens) <= 2:
            return True
        if normalized in _GENERIC_TERMS:
            return True
        return len(set(tokens)) == 1 and len(tokens) <= 3

    flagged = non_empty[non_empty.apply(is_insufficient)]
    return InformationSufficiencyResult(
        column=col_name,
        insufficient_count=int(len(flagged)),
        insufficient_pct=round(len(flagged) / total * 100, 2) if total else 0.0,
        sample_values=flagged.drop_duplicates().head(8).tolist(),
    )
