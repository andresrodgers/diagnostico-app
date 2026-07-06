import re

import pandas as pd

from models.schemas import LocationStock, StockItem, StockRankingResult


def _parse_stock_series(series: pd.Series) -> pd.Series:
    """
    Convierte una columna de stock a numérico tolerando formatos reales de Excel:
    - Enteros: 1500
    - Decimales con punto: 1500.5
    - Miles con coma: 1,500 o 1,500.00
    - Formato europeo: 1.500 o 1.500,00
    - Strings vacíos o no numéricos → 0
    """
    # Si ya es numérica, retornar directo
    if pd.api.types.is_numeric_dtype(series):
        return series.fillna(0.0)

    raw = series.fillna('').astype(str).str.strip()

    def _to_float(val: str) -> float:
        if not val or val in ('nan', 'None', '-', ''):
            return 0.0
        # Quitar símbolo de moneda y espacios al inicio/fin
        val = re.sub(r'[$€£]', '', val).strip()

        # Detectar formato: si tiene coma Y punto, el último es el decimal
        has_comma = ',' in val
        has_dot = '.' in val
        try:
            if has_comma and has_dot:
                last_comma = val.rfind(',')
                last_dot = val.rfind('.')
                if last_comma > last_dot:
                    # Formato europeo: 1.500,00
                    val = val.replace('.', '').replace(',', '.')
                else:
                    # Formato US: 1,500.00
                    val = val.replace(',', '')
            elif has_comma and not has_dot:
                parts = val.split(',')
                if len(parts) == 2 and len(parts[1]) <= 2:
                    val = val.replace(',', '.')   # decimal europeo
                else:
                    val = val.replace(',', '')    # miles sin decimal
            return float(val)
        except (ValueError, TypeError):
            pass

        # Último recurso: extraer el primer número del string (ej. "1500 UN", "250 EA")
        match = re.search(r'[\d]+(?:[.,]\d+)*', val)
        if match:
            return _to_float(match.group())
        return 0.0

    return raw.apply(_to_float)


def run(df: pd.DataFrame, col_name: str, params: dict) -> StockRankingResult:
    codigo_col = params.get('codigo_col') or None
    planta_col = params.get('planta_col') or None
    centro_col = params.get('centro_col') or None
    almacen_col = params.get('almacen_col') or None

    stock_series = _parse_stock_series(df[col_name])

    total_stock = float(stock_series.sum())
    avg_stock = float(stock_series.mean()) if len(stock_series) > 0 else 0.0
    zero_stock_count = int((stock_series == 0).sum())
    nonzero_items = int((stock_series > 0).sum())
    zero_stock_pct = round(zero_stock_count / len(stock_series) * 100, 2) if len(stock_series) > 0 else 0.0

    # Top items por código
    top_items: list[StockItem] = []
    if codigo_col and codigo_col in df.columns:
        temp = df[[codigo_col]].copy()
        temp['_stock'] = stock_series.values

        loc_parts = [c for c in [planta_col, centro_col, almacen_col] if c and c in df.columns]
        temp['_loc'] = df[loc_parts].astype(str).agg(' / '.join, axis=1) if loc_parts else ''

        top_df = temp.nlargest(20, '_stock')
        for _, row in top_df.iterrows():
            top_items.append(StockItem(
                code=str(row[codigo_col]),
                stock=float(row['_stock']),
                location=str(row['_loc']),
            ))

    # Resumen por ubicación
    by_location: list[LocationStock] = []
    loc_cols = [c for c in [planta_col, centro_col, almacen_col] if c and c in df.columns]
    if loc_cols:
        temp2 = df[loc_cols].copy()
        temp2['_stock'] = stock_series.values
        temp2['_loc'] = temp2[loc_cols].astype(str).agg(' / '.join, axis=1)

        loc_summary = temp2.groupby('_loc')['_stock'].agg(['sum', 'count']).reset_index()
        zero_by_loc = temp2[temp2['_stock'] == 0].groupby('_loc').size().reset_index(name='zeros')
        loc_summary = loc_summary.merge(zero_by_loc, on='_loc', how='left').fillna(0)
        loc_summary = loc_summary.sort_values('sum', ascending=False)

        for _, row in loc_summary.head(20).iterrows():
            by_location.append(LocationStock(
                location=str(row['_loc']),
                total_stock=float(row['sum']),
                item_count=int(row['count']),
                zero_stock_count=int(row['zeros']),
            ))

    return StockRankingResult(
        column=col_name,
        total_stock=total_stock,
        avg_stock=round(avg_stock, 2),
        zero_stock_count=zero_stock_count,
        zero_stock_pct=zero_stock_pct,
        nonzero_items=nonzero_items,
        top_items=top_items,
        by_location=by_location,
    )
