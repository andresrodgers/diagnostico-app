import re
import pandas as pd
from models.schemas import TextQualityResult

_SPECIAL_CHARS = re.compile(r"[^\w\s,.\-\/()%&:;+]", re.UNICODE)
_NON_ASCII = re.compile(r"[^\x00-\x7F]")


def run(df: pd.DataFrame, col_name: str, params: dict) -> TextQualityResult:
    series = df[col_name].fillna("").astype(str)
    non_empty = series[series.str.strip() != ""]
    empty_count = int((series.str.strip() == "").sum())

    if len(non_empty) == 0:
        return TextQualityResult(
            column=col_name,
            min_length=0, max_length=0, avg_length=0.0,
            all_caps_count=0, special_chars_count=0,
            encoding_issues_count=0, empty_count=empty_count,
        )

    lengths = non_empty.str.len()

    all_caps_count = int(
        non_empty.apply(lambda x: x.strip().isupper() and len(x.strip()) > 2).sum()
    )
    special_chars_count = int(non_empty.apply(lambda x: bool(_SPECIAL_CHARS.search(x))).sum())
    encoding_issues_count = int(non_empty.apply(lambda x: bool(_NON_ASCII.search(x))).sum())

    return TextQualityResult(
        column=col_name,
        min_length=int(lengths.min()),
        max_length=int(lengths.max()),
        avg_length=round(float(lengths.mean()), 2),
        all_caps_count=all_caps_count,
        special_chars_count=special_chars_count,
        encoding_issues_count=encoding_issues_count,
        empty_count=empty_count,
    )
