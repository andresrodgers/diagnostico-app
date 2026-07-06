import pandas as pd
from models.schemas import DistributionResult, DistributionItem


def run(df: pd.DataFrame, col_name: str, params: dict) -> DistributionResult:
    top_n = int(params.get("top_n", 10))
    series = df[col_name].fillna("(vacío)").astype(str).str.strip()
    series = series.replace("", "(vacío)")

    counts = series.value_counts()
    total = len(series)
    total_unique = int(len(counts))

    top = counts.head(top_n)
    others_count = int(counts.iloc[top_n:].sum()) if len(counts) > top_n else 0

    items = [
        DistributionItem(
            value=str(val),
            count=int(cnt),
            pct=round(cnt / total * 100, 2),
        )
        for val, cnt in top.items()
    ]

    return DistributionResult(
        column=col_name,
        top_n=top_n,
        total_unique=total_unique,
        items=items,
        others_count=others_count,
    )
