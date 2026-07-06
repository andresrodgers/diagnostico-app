import re
import pandas as pd
from rapidfuzz import fuzz
from models.schemas import UomResult, UomVariation

# Mapa canónico de unidades comunes en catálogos industriales LATAM
UOM_CANONICAL_MAP: dict[str, list[str]] = {
    "ea":     ["each", "cada", "und", "unidad", "unidades", "pza", "pieza", "piezas", "pcs", "pc", "un"],
    "m":      ["metros", "metro", "mts", "mt", "mtr"],
    "cm":     ["centimetro", "centimetros", "cms"],
    "mm":     ["milimetro", "milimetros", "mms"],
    "kg":     ["kilogramo", "kilogramos", "kgr", "kgs", "kilo", "kilos"],
    "g":      ["gramo", "gramos", "grs", "gr"],
    "lb":     ["libra", "libras", "lbs"],
    "l":      ["litro", "litros", "lts", "lt"],
    "ml":     ["mililitro", "mililitros", "mls"],
    "gl":     ["galon", "galones", "gal", "gallon"],
    "ft":     ["feet", "pie", "pies", "foot"],
    "in":     ["inch", "inches", "pulgada", "pulgadas", "pulg"],
    "par":    ["pares", "pr", "pair"],
    "caja":   ["cja", "box", "cajas", "bx"],
    "rollo":  ["roll", "rl", "rollos"],
    "set":    ["juego", "kit", "sets", "juegos"],
    "m2":     ["metro cuadrado", "metros cuadrados", "m²", "mts2", "m2"],
    "m3":     ["metro cubico", "metros cubicos", "m³", "mts3", "m3"],
    "hr":     ["hora", "horas", "h", "hrs"],
    "dia":    ["dias", "day", "days"],
}

# Construir índice inverso: variante → canonical
_VAR_TO_CANONICAL: dict[str, str] = {}
for canon, variants in UOM_CANONICAL_MAP.items():
    _VAR_TO_CANONICAL[canon] = canon
    for v in variants:
        _VAR_TO_CANONICAL[v.lower()] = canon


def _normalize_uom(val: str) -> str:
    val = val.strip().lower()
    val = re.sub(r"[.\s]+$", "", val)  # quitar puntos y espacios finales
    return val


def run(df: pd.DataFrame, col_name: str, params: dict) -> UomResult:
    series = df[col_name].fillna("").astype(str).str.strip()
    series = series[series != ""]

    normalized = series.apply(_normalize_uom)
    unique_vals = normalized.unique().tolist()
    total_unique = len(unique_vals)

    # Agrupar por canónico conocido
    canonical_groups: dict[str, list[str]] = {}

    for val in unique_vals:
        canon = _VAR_TO_CANONICAL.get(val)
        if canon:
            canonical_groups.setdefault(canon, []).append(val)
        else:
            # Intentar matching fuzzy contra los canónicos conocidos
            best_score = 0
            best_canon = None
            for c in UOM_CANONICAL_MAP:
                score = fuzz.ratio(val, c)
                if score > best_score and score >= 75:
                    best_score = score
                    best_canon = c
            if best_canon:
                canonical_groups.setdefault(best_canon, []).append(val)

    # Contar filas por variación
    variations: list[UomVariation] = []
    for canon, vars_list in canonical_groups.items():
        if len(vars_list) > 1:  # Solo reportar si hay más de 1 variante
            count = int(normalized.isin(vars_list).sum())
            variations.append(
                UomVariation(canonical=canon, variations=vars_list, count=count)
            )

    variations.sort(key=lambda v: v.count, reverse=True)

    return UomResult(
        column=col_name,
        total_unique=total_unique,
        standardizable_groups=len(variations),
        variations=variations,
    )
