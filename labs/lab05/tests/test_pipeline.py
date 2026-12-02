import pandas as pd
import pytest

from labs.lab05.analysis import (
    clean_data,
    complete_correlation,
    correlation,
    numpy_summarize,
    summarize,
)
from labs.lab05.parsing import ParsingException, parse_page


def make_row(record_id="A", x="10", y="20", **kwargs):
    return {
        "source_file": "page_1.html",
        "card_index": 1,
        "record_id": record_id,
        "observed_at": "2026-10-19",
        "group": "group-1",
        "x": x,
        "y": y,
        **kwargs,
    }


def test_parse_page():
    html = """
    <article class="measurement" data-id="OUTSIDE"></article>
    <main id="measurements">
        <article data-id="SERVICE"></article>
        <article class="measurement" data-id="A">
            <h2>Observation <span>99</span></h2>
            <time datetime="2026-10-19"></time>
            <span class="group"> group-1 </span>
            <span class="x"> 12,5 </span>
            <span class="y"> — </span>
        </article>
    </main>
    """
    records = parse_page(html, "page_1.html")
    assert len(records) == 1
    record = records[0]
    assert record.source_file == "page_1.html"
    assert record.card_index == 1
    assert record.record_id == "A"
    assert record.observed_at == "2026-10-19"
    assert record.group == "group-1"
    assert record.x == "12,5"
    assert record.y == "—"


def test_clean_data():
    raw = pd.DataFrame(
        [
            make_row("A", x="12,5", y="30,5"),
            make_row("B", y="—"),
            make_row("C", y="abc"),
        ]
    )
    clean, rejected, quality = clean_data(raw)
    assert clean["record_id"].tolist() == ["A", "B"]
    assert clean.iloc[0]["x"] == pytest.approx(12.5)
    assert clean.iloc[0]["y"] == pytest.approx(30.5)
    assert pd.isna(clean.iloc[1]["y"])
    assert clean.iloc[0]["observed_at"] == pd.Timestamp("2026-10-19")
    assert rejected["record_id"].tolist() == ["C"]
    assert rejected.iloc[0]["y"] == "abc"
    assert rejected.iloc[0]["reason"]
    assert quality == {
        "raw_count": 3,
        "rejected_count": 1,
        "duplicate_count": 0,
        "clean_count": 2,
        "missing_y_count": 1,
    }


def test_duplicates():
    raw = pd.DataFrame(
        [
            make_row("A", x="abc"),
            make_row("A", x="10", card_index=2),
            make_row("A", x="99", source_file="page_2.html"),
        ]
    )
    clean, rejected, quality = clean_data(raw)
    assert len(clean) == 1
    assert len(rejected) == 1
    assert clean.iloc[0]["x"] == 10
    assert clean.iloc[0]["source_file"] == "page_1.html"
    assert clean.iloc[0]["card_index"] == 2
    assert quality["duplicate_count"] == 1


def test_control_example():
    df = pd.DataFrame(
        {
            "group": ["group-1"] * 3,
            "x": [1, 2, 3],
            "y": [10, None, 30],
        }
    )
    summary = summarize(df, 30)
    assert len(summary) == 1
    row = summary.iloc[0]
    assert row["group"] == "group-1"
    assert row["rows"] == 3
    assert row["known_y"] == 2
    assert row["missing_y"] == 1
    assert row["mean_y"] == pytest.approx(20)
    assert row["median_y"] == pytest.approx(20)
    assert row["above_count"] == 1
    mean, std = numpy_summarize(df)
    assert mean == pytest.approx(20)
    assert std == pytest.approx(10)
    expected = {"pairs": 2, "r": None, "status": "insufficient_data"}
    assert complete_correlation(df) == {
        "overall": expected,
        "by_group": {"group-1": expected},
    }


def test_negative_correlation():
    df = pd.DataFrame({"x": [1, 2, 3], "y": [3, 2, 1]})
    result = correlation(df)
    assert result["pairs"] == 3
    assert result["status"] == "ok"
    assert result["r"] == pytest.approx(-1.0)


@pytest.mark.parametrize("html", ["<html></html>", '<main id="measurements"></main>'])
def test_invalid_html(html):
    with pytest.raises(ParsingException) as exc:
        parse_page(html, "page_1.html")
    assert exc.value.file == "page_1.html"


@pytest.mark.parametrize(
    "field,value",
    [
        ("record_id", " "),
        ("group", "group-9"),
        ("observed_at", "2026-02-31"),
        ("observed_at", "2026-1-01"),
        ("x", "-1"),
        ("x", "inf"),
        ("x", "NaN"),
        ("y", "-1"),
        ("y", "inf"),
        ("y", "NaN"),
    ],
)
def test_invalid_values(field, value):
    clean, rejected, quality = clean_data(pd.DataFrame([make_row(**{field: value})]))
    assert clean.empty
    assert len(rejected) == 1
    assert rejected.iloc[0][field] == value
    assert rejected.iloc[0]["reason"]
    assert quality["rejected_count"] == 1


def test_constant_input():
    df = pd.DataFrame({"x": [5, 5, 5], "y": [1, 2, 3]})
    assert correlation(df) == {"pairs": 3, "r": None, "status": "constant_input"}


def test_all_y_missing():
    df, rejected, quality = clean_data(
        pd.DataFrame(
            [
                make_row("A", x="0", y=""),
                make_row("B", y="—"),
            ]
        )
    )
    assert rejected.empty
    assert "reason" in rejected.columns
    assert quality["missing_y_count"] == 2
    row = summarize(df, 500).iloc[0]
    assert row["rows"] == 2
    assert row["known_y"] == 0
    assert row["missing_y"] == 2
    assert row["above_count"] == 0
    assert pd.isna(row["mean_y"])
    assert pd.isna(row["median_y"])
    assert numpy_summarize(df) == (None, None)
    assert correlation(df) == {"pairs": 0, "r": None, "status": "insufficient_data"}
