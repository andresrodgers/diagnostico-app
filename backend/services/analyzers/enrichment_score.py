import pandas as pd
from models.schemas import EnrichmentResult, DistributionItem


def run(df: pd.DataFrame, col_name: str, params: dict) -> EnrichmentResult:
    """
    Calcula score de enriquecimiento por registro.
    params:
      - selected_columns: lista de columnas a evaluar (si vacío, usa todas)
      - weights: dict col → peso (default: todas peso 1)
    """
    selected = params.get("selected_columns", list(df.columns))
    selected = [c for c in selected if c in df.columns]

    if not selected:
        selected = list(df.columns)

    weights: dict[str, float] = params.get("weights", {})

    def row_score(row: pd.Series) -> float:
        total_weight = 0.0
        filled_weight = 0.0
        for col in selected:
            w = weights.get(col, 1.0)
            total_weight += w
            val = row.get(col, None)
            if val is not None and str(val).strip() not in ("", "nan", "None"):
                filled_weight += w
        return (filled_weight / total_weight * 100) if total_weight > 0 else 0.0

    scores = df.apply(row_score, axis=1)
    avg_score = round(float(scores.mean()), 2)

    # Distribución en 4 rangos
    bins = [(0, 25), (26, 50), (51, 75), (76, 100)]
    dist: list[DistributionItem] = []
    total = len(scores)
    for low, high in bins:
        if low == 0:
            count = int(((scores >= low) & (scores <= high)).sum())
        else:
            count = int(((scores > low - 1) & (scores <= high)).sum())
        dist.append(
            DistributionItem(
                value=f"{low}-{high}%",
                count=count,
                pct=round(count / total * 100, 2) if total > 0 else 0.0,
            )
        )

    return EnrichmentResult(
        columns_evaluated=selected,
        avg_score=avg_score,
        score_distribution=dist,
    )
