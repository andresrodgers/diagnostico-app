import pandas as pd
import numpy as np
from rapidfuzz import fuzz, process
from models.schemas import DuplicatesResult, DuplicateGroup

_BLOCK_SIZE = 2000   # procesar por bloques para datasets grandes


def _find_fuzzy_groups(values: list[str], threshold: float) -> list[list[int]]:
    """
    Agrupa índices de valores similares usando union-find simple.
    Usa rapidfuzz.process.cdist() para eficiencia.
    Procesa por bloques si hay más de _BLOCK_SIZE valores únicos.
    """
    n = len(values)
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        pa, pb = find(a), find(b)
        if pa != pb:
            parent[pa] = pb

    # Para datasets grandes, trabajar por bloques
    if n > _BLOCK_SIZE:
        step = _BLOCK_SIZE
        for start in range(0, n, step):
            block = values[start: start + step]
            matrix = process.cdist(block, values, scorer=fuzz.token_sort_ratio)
            for i, row in enumerate(matrix):
                for j, score in enumerate(row):
                    if i + start != j and score >= threshold:
                        union(i + start, j)
    else:
        matrix = process.cdist(values, values, scorer=fuzz.token_sort_ratio)
        rows, cols = np.where((matrix >= threshold))
        for i, j in zip(rows, cols):
            if i < j:
                union(int(i), int(j))

    # Reunir grupos
    clusters: dict[int, list[int]] = {}
    for idx in range(n):
        root = find(idx)
        clusters.setdefault(root, []).append(idx)

    return [idxs for idxs in clusters.values() if len(idxs) >= 2]


def run(df: pd.DataFrame, col_name: str, params: dict) -> DuplicatesResult:
    threshold = float(params.get("threshold", 85))

    series = df[col_name].fillna("").astype(str).str.strip()
    # Ignorar vacíos
    non_empty = series[series != ""]
    unique_vals = non_empty.unique().tolist()

    if len(unique_vals) < 2:
        return DuplicatesResult(
            column=col_name, mode="fuzzy",
            total_duplicated_rows=0, group_count=0, groups=[]
        )

    raw_groups = _find_fuzzy_groups(unique_vals, threshold)

    groups: list[DuplicateGroup] = []
    total_duplicated = 0

    for gid, idx_list in enumerate(raw_groups, start=1):
        group_values = [unique_vals[i] for i in idx_list]
        # Contar filas originales que pertenecen a este grupo
        mask = series.isin(group_values)
        row_count = int(mask.sum())
        total_duplicated += row_count

        # Calcular similitud promedio del grupo (vs el primer elemento)
        pivot = group_values[0]
        scores = [fuzz.token_sort_ratio(pivot, v) for v in group_values[1:]]
        avg_sim = round(sum(scores) / len(scores), 1) if scores else 100.0

        groups.append(
            DuplicateGroup(
                group_id=gid,
                count=row_count,
                values=group_values[:10],
                similarity=avg_sim,
            )
        )

    # Ordenar por tamaño de grupo descendente
    groups.sort(key=lambda g: g.count, reverse=True)

    return DuplicatesResult(
        column=col_name,
        mode="fuzzy",
        total_duplicated_rows=total_duplicated,
        group_count=len(groups),
        groups=groups,
    )
