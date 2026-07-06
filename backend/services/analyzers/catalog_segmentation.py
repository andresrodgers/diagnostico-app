import pandas as pd

from models.schemas import CatalogSegmentationItem, CatalogSegmentationResult


SERVICE_HINTS = ("servicio", "mantenimiento", "instalacion", "reparacion", "soporte", "consultoria")


def run(df: pd.DataFrame, col_name: str, params: dict) -> CatalogSegmentationResult:
    series = df[col_name].fillna("").astype(str).str.strip()
    non_empty = series[series != ""]
    total = len(non_empty)

    if total == 0:
        return CatalogSegmentationResult(column=col_name, total=0, segments=[])

    service_mask = non_empty.str.lower().apply(lambda value: any(token in value for token in SERVICE_HINTS))
    service_count = int(service_mask.sum())
    material_count = total - service_count

    segments = [
        CatalogSegmentationItem(segment="Articulos / materiales", count=material_count, pct=round(material_count / total * 100, 2)),
        CatalogSegmentationItem(segment="Servicios", count=service_count, pct=round(service_count / total * 100, 2)),
    ]

    return CatalogSegmentationResult(column=col_name, total=total, segments=segments)
