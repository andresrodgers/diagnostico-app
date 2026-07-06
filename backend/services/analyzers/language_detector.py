import pandas as pd
from langdetect import detect, DetectorFactory
from models.schemas import LanguageResult, LanguageItem

DetectorFactory.seed = 0   # Reproducibilidad (migrado de carga_datos.py)


def _detectar_idioma(texto: str) -> str:
    """Migrado exactamente de carga_datos.py lineas 97-109."""
    if not texto or texto.strip() == "":
        return "Nulo/Vacío"
    try:
        idioma = detect(texto)
        if idioma == "es":
            return "Español"
        elif idioma == "en":
            return "Inglés"
        else:
            return "Mezcla"
    except Exception:
        return "Mezcla"


def run(df: pd.DataFrame, col_name: str, params: dict) -> LanguageResult:
    series = df[col_name].fillna("").astype(str)
    idiomas = series.apply(_detectar_idioma)

    total = len(series)
    counts = idiomas.value_counts()

    distribution = [
        LanguageItem(
            value=str(val),
            count=int(cnt),
            pct=round(cnt / total * 100, 2),
        )
        for val, cnt in counts.items()
    ]

    return LanguageResult(column=col_name, distribution=distribution)
