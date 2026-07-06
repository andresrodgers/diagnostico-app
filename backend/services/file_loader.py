import io
import re
import unicodedata
from typing import Any

import numpy as np
import pandas as pd


# ── Migrado de carga_datos.py (lineas 11-19) ─────────────────────────────────

def normalizar_texto_encabezado(texto: str) -> str:
    if not isinstance(texto, str):
        return ""
    texto = texto.lower()
    texto = unicodedata.normalize("NFKD", texto).encode("ASCII", "ignore").decode()
    texto = re.sub(r"[^a-z0-9 ]", " ", texto)
    texto = re.sub(r"\s+", " ", texto)
    return texto.strip()


# ── Migrado de carga_datos.py (lineas 22-30) ─────────────────────────────────

def limpiar_valores_df(df: pd.DataFrame) -> pd.DataFrame:
    def limpiar_valor(val: Any) -> Any:
        if isinstance(val, str):
            val = unicodedata.normalize("NFKD", val).encode("ASCII", "ignore").decode()
            val = val.replace("​", "").replace('"', "").replace("—", "-")
            val = val.strip().lower()
            val = re.sub(r"\s+", " ", val)
        return val

    return df.map(limpiar_valor)


# ── Carga flexible de Excel ───────────────────────────────────────────────────

def get_sheets(file_bytes: bytes) -> list[str]:
    xf = pd.ExcelFile(io.BytesIO(file_bytes), engine="openpyxl")
    return xf.sheet_names


def _detect_header_row(df_raw: pd.DataFrame, max_scan: int = 10) -> int:
    """
    Detecta en qué fila está el header real buscando la fila con más celdas
    no-nulas y con texto. Escanea las primeras max_scan filas.
    Retorna el índice (0-based) de la fila que será el header.
    """
    best_row = 0
    best_score = -1
    limit = min(max_scan, len(df_raw))

    for i in range(limit):
        row = df_raw.iloc[i]
        filled = row.notna().sum()
        has_text = sum(1 for v in row if isinstance(v, str) and len(v.strip()) > 1)
        score = filled + has_text * 2
        if score > best_score:
            best_score = score
            best_row = i

    return best_row


def load_sheet(file_bytes: bytes, sheet_name: str) -> pd.DataFrame:
    """
    Carga una hoja con detección automática de la fila de headers.
    Limpia filas completamente vacías y normaliza los tipos a str.
    """
    # Primera pasada: leer sin header para detectar dónde está
    df_raw = pd.read_excel(
        io.BytesIO(file_bytes),
        sheet_name=sheet_name,
        header=None,
        dtype=str,
        engine="openpyxl",
    )
    df_raw.replace({np.nan: None, "nan": None, "None": None, "NaT": None}, inplace=True)

    header_row = _detect_header_row(df_raw)

    # Segunda pasada: leer con el header correcto
    df = pd.read_excel(
        io.BytesIO(file_bytes),
        sheet_name=sheet_name,
        header=header_row,
        dtype=str,
        engine="openpyxl",
    )

    # Limpiar filas completamente vacías
    df.dropna(how="all", inplace=True)
    df.reset_index(drop=True, inplace=True)

    # Eliminar columnas Unnamed que Pandas genera cuando hay celdas vacías antes del header
    df = df.loc[:, ~df.columns.astype(str).str.startswith("Unnamed")]

    # Normalizar valores NaN/None como None uniforme
    df = df.where(pd.notna(df), None)

    return df


def load_all_sheets(file_bytes: bytes) -> dict[str, pd.DataFrame]:
    sheets = get_sheets(file_bytes)
    return {s: load_sheet(file_bytes, s) for s in sheets}


def get_preview(df: pd.DataFrame, n: int = 10) -> list[dict[str, Any]]:
    """Primeras n filas como lista de dicts, None donde hay nulos."""
    subset = df.head(n).copy()
    # Reemplazar None/nan por cadena vacía para serialización JSON
    subset = subset.fillna("")
    return subset.to_dict("records")
