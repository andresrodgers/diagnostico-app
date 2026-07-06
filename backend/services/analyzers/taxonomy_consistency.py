import re
from collections import Counter

import pandas as pd

from models.schemas import TaxonomyConsistencyResult


def _pattern_of(text: str) -> str:
    tokens = [token for token in re.split(r"\s+", text.strip()) if token]
    parts: list[str] = []
    for token in tokens[:6]:
        if any(char.isdigit() for char in token):
            parts.append("N")
        elif len(token) <= 3:
            parts.append("S")
        else:
            parts.append("W")
    return "-".join(parts) if parts else "EMPTY"



def run(df: pd.DataFrame, col_name: str, params: dict) -> TaxonomyConsistencyResult:
    series = df[col_name].fillna("").astype(str).str.strip()
    non_empty = series[series != ""]
    if non_empty.empty:
        return TaxonomyConsistencyResult(
            column=col_name,
            consistency_pct=0.0,
            dominant_pattern="EMPTY",
            inconsistent_count=0,
            sample_values=[],
        )

    patterns = non_empty.apply(_pattern_of)
    pattern_counts = Counter(patterns.tolist())
    dominant_pattern, dominant_count = pattern_counts.most_common(1)[0]
    inconsistent = non_empty[patterns != dominant_pattern]

    return TaxonomyConsistencyResult(
        column=col_name,
        consistency_pct=round(dominant_count / len(non_empty) * 100, 2),
        dominant_pattern=dominant_pattern,
        inconsistent_count=int(len(inconsistent)),
        sample_values=inconsistent.drop_duplicates().head(8).tolist(),
    )
