from typing import Literal

import numpy as np
import pandas as pd
import scipy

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

    accepted["observed_at"] = dates.loc[accepted.index]
    accepted["x"] = x.loc[accepted.index]
    accepted["y"] = y.loc[accepted.index]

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


def correlation(df: pd.DataFrame):
    complete_pairs = df.loc[df["x"].notna() & df["y"].notna()]

    count = len(complete_pairs)

    if count < 3:
        return {"pairs": count, "r": None, "status": "insufficient_data"}

    if complete_pairs["x"].nunique() == 1 or complete_pairs["y"].nunique() == 1:
        return {"pairs": count, "r": None, "status": "constant_input"}

    pcc = scipy.stats.pearsonr(complete_pairs["x"], complete_pairs["y"]).statistic

    if not np.isfinite(pcc):
        raise RuntimeError("Invalid PCC.")

    return {"pairs": count, "r": float(pcc), "status": "ok"}


def complete_correlation(df: pd.DataFrame):
    return {
        "overall": correlation(df),
        "by_group": {name: correlation(group) for name, group in df.groupby("group")},
    }


def summarize(df: pd.DataFrame, t: float):
    grouped = df.groupby("group")

    rows = grouped.size()
    known_y = grouped["y"].count()
    missing_y = rows - known_y
    mean_y = grouped["y"].mean()
    median_y = grouped["y"].median()
    above_count = (df["y"] >= t).groupby(df["group"]).sum()

    res = (
        pd.DataFrame(
            {
                "rows": rows,
                "known_y": known_y,
                "missing_y": missing_y,
                "mean_y": mean_y,
                "median_y": median_y,
                "above_count": above_count,
            }
        )
        .reset_index()
        .sort_values(by=["group"])
    )

    return res


def numpy_summarize(df: pd.DataFrame):
    arr = df["y"].dropna().to_numpy()

    if len(arr) == 0:
        return None, None

    if not np.isfinite(arr).all():
        raise RuntimeError("Array contains non-finite values.")

    mean = float(np.mean(arr))
    std = float(np.std(arr, ddof=0))

    if not np.isfinite(mean) or not np.isfinite(std):
        raise RuntimeError("Invalid Mean or StD.")

    return mean, std
