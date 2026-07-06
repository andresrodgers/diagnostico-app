import re
from collections import Counter

import pandas as pd

from models.schemas import CodeCompositionResult, CodeSegment

_SEPARATORS = ['-', '.', '/', '_', ' ']


def _detect_pattern(val: str) -> str:
    """Convierte un valor en su patrón de forma: N=dígito, A=letra, X=alfanumerico, S=separador."""
    pattern = []
    for ch in val:
        if ch.isdigit():
            pattern.append('N')
        elif ch.isalpha():
            pattern.append('A')
        elif ch in _SEPARATORS:
            pattern.append('S')
        else:
            pattern.append('X')
    # Compactar repeticiones consecutivas del mismo token
    compact = []
    for ch in pattern:
        if compact and compact[-1][0] == ch:
            compact[-1] = (ch, compact[-1][1] + 1)
        else:
            compact.append((ch, 1))
    return ''.join(f"{ch}{n}" if n > 1 else ch for ch, n in compact)


def _segment_info(values: list[str], sep: str) -> list[CodeSegment]:
    """Analiza longitud y tipo de cada segmento cuando hay separador dominante."""
    segments_data: list[list[str]] = []
    for val in values[:500]:
        parts = val.split(sep)
        for i, part in enumerate(parts):
            while len(segments_data) <= i:
                segments_data.append([])
            segments_data[i].append(part)

    result = []
    for pos, parts in enumerate(segments_data):
        if not parts:
            continue
        lengths = [len(p) for p in parts]
        typical_len = int(Counter(lengths).most_common(1)[0][0])
        numeric_ratio = sum(1 for p in parts if p.isdigit()) / len(parts)
        alpha_ratio = sum(1 for p in parts if p.isalpha()) / len(parts)
        if numeric_ratio > 0.7:
            pattern = 'numeric'
        elif alpha_ratio > 0.7:
            pattern = 'alpha'
        else:
            pattern = 'alphanumeric'
        result.append(CodeSegment(position=pos + 1, typical_length=typical_len, pattern=pattern))
    return result


def run(df: pd.DataFrame, col_name: str, params: dict) -> CodeCompositionResult:
    series = df[col_name].fillna('').astype(str).str.strip()
    non_empty = series[series != '']
    total = len(non_empty)

    if total == 0:
        return CodeCompositionResult(
            column=col_name,
            composition_type='sin_datos',
            unique_rate=0.0,
            duplicate_count=0,
            has_separators=False,
            separator_chars=[],
            segment_count=1,
            segments=[],
            dominant_format='',
            sample_values=[],
        )

    # Unicidad
    unique_count = non_empty.nunique()
    unique_rate = round(unique_count / total, 4)
    duplicate_count = total - unique_count

    # Detectar separadores dominantes (presente en > 50% de valores)
    dominant_seps = [s for s in _SEPARATORS if non_empty.str.contains(re.escape(s), regex=True).mean() > 0.5]
    has_separators = len(dominant_seps) > 0
    primary_sep = dominant_seps[0] if dominant_seps else None

    # Segmentos
    if primary_sep:
        segment_count = int(non_empty.str.split(re.escape(primary_sep)).apply(len).mode().iloc[0])
        segments = _segment_info(non_empty.tolist(), primary_sep)
    else:
        segment_count = 1
        segments = []

    # Tipo de composición
    is_all_numeric = non_empty.str.match(r'^\d+$').mean() > 0.8
    if has_separators:
        composition_type = 'semi_inteligente'
    elif is_all_numeric:
        # Verificar si es consecutivo
        try:
            nums = pd.to_numeric(non_empty, errors='coerce').dropna().sort_values()
            diffs = nums.diff().dropna()
            if len(diffs) > 0 and (diffs == 1).mean() > 0.5:
                composition_type = 'consecutivo'
            else:
                composition_type = 'numerico_por_rangos'
        except Exception:
            composition_type = 'numerico_por_rangos'
    elif non_empty.str.match(r'^[A-Za-z0-9]+$').mean() > 0.8:
        composition_type = 'alfanumerico'
    else:
        composition_type = 'mixto'

    # Patrón dominante
    patterns = non_empty.sample(min(200, total), random_state=42).apply(_detect_pattern)
    dominant_format = Counter(patterns).most_common(1)[0][0] if len(patterns) > 0 else ''

    sample_values = non_empty.drop_duplicates().head(6).tolist()

    return CodeCompositionResult(
        column=col_name,
        composition_type=composition_type,
        unique_rate=unique_rate,
        duplicate_count=duplicate_count,
        has_separators=has_separators,
        separator_chars=dominant_seps,
        segment_count=segment_count,
        segments=segments,
        dominant_format=dominant_format,
        sample_values=sample_values,
    )
