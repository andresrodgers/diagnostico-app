import re
import unicodedata

import pandas as pd

from models.schemas import ColumnProfile
from services.analysis_catalog import build_analysis_states, infer_default_analyses

_CODE_PATTERN = re.compile(r"^[A-Z0-9\-\.\/ ]+$", re.IGNORECASE)


def _normalize_col_name(name: str) -> str:
    text = unicodedata.normalize("NFKD", str(name)).encode("ASCII", "ignore").decode()
    return re.sub(r"\s+", " ", text.lower()).strip()


def _is_description_column(name: str) -> bool:
    normalized = _normalize_col_name(name)
    return any(token in normalized for token in ("descripcion", "description", "desc larga", "desc corta"))


def _detect_dtype(series: pd.Series, cardinality_ratio: float, avg_length: float) -> str:
    if len(series) == 0:
        return "text"

    sample = series.dropna().astype(str)
    if len(sample) == 0:
        return "text"

    if cardinality_ratio > 0.6 and avg_length <= 20:
        code_matches = sample.apply(lambda v: bool(_CODE_PATTERN.match(v.strip()))).sum()
        if code_matches / len(sample) > 0.80:
            return "code"

    numeric_count = pd.to_numeric(sample, errors="coerce").notna().sum()
    if numeric_count / len(sample) > 0.90:
        return "numeric"

    if cardinality_ratio < 0.15:
        return "categorical"

    has_digits = sample.str.match(r"^\d+").sum()
    if 0.1 < has_digits / len(sample) < 0.9:
        return "mixed"

    return "text"


def _safe_avg_length(series: pd.Series) -> float:
    clean = series.dropna().astype(str).str.strip()
    if len(clean) == 0:
        return 0.0
    return float(clean.str.len().mean())


def profile_dataframe(df: pd.DataFrame) -> list[ColumnProfile]:
    total = len(df)
    profiles: list[ColumnProfile] = []
    all_column_names = [str(column) for column in df.columns]

    for col in df.columns:
        series = df[col]

        null_mask = series.isna() | (series.astype(str).str.strip() == "")
        null_count = int(null_mask.sum())
        null_rate = null_count / total if total > 0 else 0.0

        series_clean = series[~null_mask].astype(str).str.strip()
        unique_count = int(series_clean.nunique())
        cardinality_ratio = unique_count / total if total > 0 else 0.0
        avg_length = _safe_avg_length(series_clean)

        dtype_detected = _detect_dtype(series_clean, cardinality_ratio, avg_length)
        is_description = _is_description_column(str(col))
        if is_description and dtype_detected == "code":
            dtype_detected = "text"

        sample_values = [str(v) for v in series_clean.unique().tolist()[:5]]
        suggested = infer_default_analyses(dtype_detected, avg_length, str(col))
        if is_description and "text_quality" not in suggested:
            suggested.append("text_quality")

        profiles.append(
            ColumnProfile(
                name=str(col),
                dtype_detected=dtype_detected,
                null_rate=round(null_rate, 4),
                null_count=null_count,
                cardinality_ratio=round(cardinality_ratio, 4),
                unique_count=unique_count,
                avg_length=round(avg_length, 2),
                sample_values=sample_values,
                suggested_analyses=suggested,
                analysis_states=build_analysis_states(str(col), dtype_detected, suggested, all_column_names),
            )
        )

    return profiles
