import pandas as pd
import numpy as np
from typing import Literal

valid_groups = {f"group-{i}" for i in range(1, 5)}
date_regex = r"^\d{4}\-(0[1-9]|1[012])\-(0[1-9]|[12][0-9]|3[01])$"


def clean_data(
    articles: pd.DataFrame,
) -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    dict[
        Literal[
            "raw_count",
            "rejected_count",
            "duplicate_count",
            "clean_count",
            "missing_y_count",
        ],
        int,
    ],
]:
    df = articles.copy()

    invalid_record_id = df["record_id"].isna() | df["record_id"].str.strip().eq("")
    invalid_group = ~df["group"].isin(valid_groups)

    dates = pd.to_datetime(df["observed_at"], format="%Y-%m-%d", errors="coerce")
    invalid_date = dates.isna() | ~df["observed_at"].str.fullmatch(date_regex, na=False)

    x = pd.to_numeric(
        df["x"].str.strip().str.replace(",", ".", regex=False), errors="coerce"
    )
    invalid_x = ~np.isfinite(x) | (x < 0)

    y_raw = df["y"].str.strip()
    missing_y = y_raw.isin(["", "—"])
    y = pd.to_numeric(
        y_raw.str.replace(",", ".", regex=False),
        errors="coerce",
    )
    invalid_y = ~missing_y & (y.isna() | ~np.isfinite(y) | (y < 0))

    df["reason"] = ""
    df.loc[invalid_record_id, "reason"] = "Invalid record_id."
    df.loc[invalid_group, "reason"] = "Illegal group."
    df.loc[invalid_date, "reason"] = "Invalid date."
    df.loc[invalid_x, "reason"] = "Invalid x."
    df.loc[invalid_y, "reason"] = "Invalid y."

    invalid = invalid_record_id | invalid_group | invalid_date | invalid_x | invalid_y

    rejected = df.loc[invalid].copy()
    accepted = df.loc[~invalid].copy()

    accepted["observed_at"] = dates
    accepted["x"] = x
    accepted["y"] = y

    accepted = accepted.drop(columns=["reason"])

    duplicates = accepted.duplicated(subset=["record_id"], keep="first")
    clean = accepted.loc[~duplicates].copy()

    raw_count = len(articles)
    rejected_count = len(rejected)
    duplicate_count = int(duplicates.sum())
    clean_count = len(clean)
    missing_y_count = int(clean["y"].isna().sum())

    if raw_count != rejected_count + duplicate_count + clean_count:
        raise RuntimeError("Data integrity check failed.")

    return (
        clean,
        rejected,
        {
            "raw_count": raw_count,
            "rejected_count": rejected_count,
            "duplicate_count": duplicate_count,
            "clean_count": clean_count,
            "missing_y_count": missing_y_count,
        },
    )
