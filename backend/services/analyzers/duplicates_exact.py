import pandas as pd
from models.schemas import DuplicatesResult, DuplicateGroup


def run(df: pd.DataFrame, col_name: str, params: dict) -> DuplicatesResult:
    """
    Duplicados exactos usando la lógica de diagnostico.py (lineas 27-32):
    ordena los tokens separados por coma antes de comparar, para que
    'tornillo,acero,m8' y 'acero,m8,tornillo' se consideren duplicados.
    """
    series = df[col_name].fillna("").astype(str)

    # Ordenar tokens por coma (migrado de diagnostico.py)
    sorted_series = series.apply(lambda x: ",".join(sorted(x.split(","))))

    dup_mask = sorted_series.duplicated(keep=False)
    total_duplicated = int(dup_mask.sum())

    # Agrupar duplicados
    groups: list[DuplicateGroup] = []
    if total_duplicated > 0:
        grouped = (
            df[dup_mask]
            .assign(_sorted=sorted_series[dup_mask])
            .groupby("_sorted")[col_name]
            .apply(list)
        )
        for gid, (key, values) in enumerate(grouped.items(), start=1):
            groups.append(
                DuplicateGroup(
                    group_id=gid,
                    count=len(values),
                    values=list(dict.fromkeys(str(v) for v in values))[:10],
                )
            )

    return DuplicatesResult(
        column=col_name,
        mode="exact",
        total_duplicated_rows=total_duplicated,
        group_count=len(groups),
        groups=groups,
    )
