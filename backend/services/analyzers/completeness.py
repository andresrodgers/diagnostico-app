import pandas as pd
from models.schemas import CompletenessResult


def run(df: pd.DataFrame, col_name: str, params: dict) -> CompletenessResult:
    total = len(df)
    series = df[col_name]
    null_count = int(series.isna().sum() + (series.astype(str).str.strip() == "").sum())
    # Evitar doble conteo si la celda es NaN y str(NaN)=="nan"
    null_count = int(series.isna().sum())
    empty_count = int((series.fillna("").astype(str).str.strip() == "").sum()) - null_count
    null_count = null_count + max(empty_count, 0)
    null_count = min(null_count, total)
    filled = total - null_count

    return CompletenessResult(
        column=col_name,
        total=total,
        filled=filled,
        null_count=null_count,
        null_rate=round(null_count / total, 4) if total > 0 else 0.0,
    )
