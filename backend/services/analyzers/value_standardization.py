import re
import unicodedata
from collections import defaultdict

import pandas as pd

from models.schemas import ValueStandardizationGroup, ValueStandardizationResult


def _canonicalize(value: str) -> str:
    normalized = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode('ascii')
    normalized = normalized.lower().strip()
    normalized = re.sub(r"[\._\-/]+", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized



def run(df: pd.DataFrame, col_name: str, params: dict) -> ValueStandardizationResult:
    series = df[col_name].fillna("").astype(str).str.strip()
    non_empty = series[series != ""]
    unique_values = non_empty.drop_duplicates().tolist()

    groups: dict[str, list[str]] = defaultdict(list)
    for value in unique_values:
        canonical = _canonicalize(value)
        groups[canonical].append(value)

    result_groups: list[ValueStandardizationGroup] = []
    for canonical, variants in groups.items():
        distinct_variants = list(dict.fromkeys(variants))
        if len(distinct_variants) <= 1:
            continue
        count = int(non_empty.isin(distinct_variants).sum())
        result_groups.append(
            ValueStandardizationGroup(
                canonical=canonical,
                variants=distinct_variants[:8],
                count=count,
            )
        )

    result_groups.sort(key=lambda item: item.count, reverse=True)
    return ValueStandardizationResult(
        column=col_name,
        total_unique=int(non_empty.nunique()),
        standardizable_groups=len(result_groups),
        groups=result_groups[:20],
    )
