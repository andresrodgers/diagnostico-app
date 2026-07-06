import re

import pandas as pd

from models.schemas import DuplicateGroup, DuplicatesResult


def _token_key(val: str) -> str:
    """Normaliza y ordena tokens para detectar reordenamientos."""
    normalized = re.sub(r'\s+', ' ', val.lower().strip())
    tokens = sorted(normalized.split())
    return ' '.join(tokens)


def run(df: pd.DataFrame, col_name: str, params: dict) -> DuplicatesResult:
    series = df[col_name].fillna('').astype(str).str.strip()
    non_empty = series[series != '']
    unique_vals = non_empty.unique().tolist()

    if len(unique_vals) < 2:
        return DuplicatesResult(
            column=col_name, mode='token',
            total_duplicated_rows=0, group_count=0, groups=[]
        )

    # Agrupar por forma canónica (tokens ordenados)
    groups_by_key: dict[str, list[str]] = {}
    for val in unique_vals:
        key = _token_key(val)
        groups_by_key.setdefault(key, []).append(val)

    # Solo grupos con ≥2 variantes distintas (reordenamiento real)
    reorder_groups = [(key, vals) for key, vals in groups_by_key.items() if len(vals) >= 2]

    result_groups: list[DuplicateGroup] = []
    total_duplicated = 0

    for gid, (_, vals) in enumerate(reorder_groups, start=1):
        mask = series.isin(vals)
        row_count = int(mask.sum())
        total_duplicated += row_count
        result_groups.append(
            DuplicateGroup(
                group_id=gid,
                count=row_count,
                values=vals[:10],
                similarity=100.0,
            )
        )

    result_groups.sort(key=lambda g: g.count, reverse=True)

    return DuplicatesResult(
        column=col_name,
        mode='token',
        total_duplicated_rows=total_duplicated,
        group_count=len(result_groups),
        groups=result_groups,
    )
