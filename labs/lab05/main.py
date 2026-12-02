import argparse
import json
import sys
from pathlib import Path

from pandas import DataFrame
from rich import print_json

from labs.lab05.analysis import (
    clean_data,
    complete_correlation,
    numpy_summarize,
    summarize,
)
from labs.lab05.parsing import ParsingException, RawArticle, parse_page
from shared.student import VARIANT_NUMBER

T = 500.0


def setup_argparse() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="Lab5")

    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--output-dir", required=True)

    return parser


def read_file(path: Path) -> str:
    file = Path(path)

    if not file.exists():
        raise ValueError(f"File {path} does not exist.")

    try:
        with open(file, mode="r", encoding="utf-8") as f:
            return f.read()
    except UnicodeError as e:
        raise ValueError(f"Cannot read {path}: {e}") from e


def build_report(
    variant: int,
    t: float,
    stats: dict,
    mean: float | None,
    std: float | None,
    cor: dict,
):
    return {
        "variant": variant,
        "threshold": t,
        "quality": stats,
        "numpy_summary": {"mean_y": mean, "std_y": std},
        "correlation": cor,
    }


def save_report(report: dict, dir_path: Path):
    dir_path.mkdir(parents=True, exist_ok=True)
    with open(dir_path / "summary.json", "w", encoding="utf-8") as f:
        json.dump(report, f, allow_nan=False)


def save_csv(df: DataFrame, file_path: Path):
    file_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(
        file_path, index=False, encoding="utf-8", na_rep="", date_format="%Y-%m-%d"
    )


def is_dir_empty(p: Path) -> bool:
    if not p.exists():
        return True
    return next(p.iterdir(), None) is None


def main(argv=None):

    parser = setup_argparse()
    args = parser.parse_args(argv)

    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)

    if output_dir.is_file() or input_dir.is_file():
        raise ValueError("--input-dir and --output-dir can not be a file.")

    f1 = input_dir / "page_1.html"
    f2 = input_dir / "page_2.html"

    data: list[RawArticle] = []

    for file in (f1, f2):
        content: str = read_file(file)
        articles: list[RawArticle] = parse_page(content, file.name)
        data += articles

    df = DataFrame(data)

    clean, rejected, statistics = clean_data(df)

    if clean.empty:
        raise ValueError("No valid records.")

    summary = summarize(clean, T)
    mean, std = numpy_summarize(clean)
    cor = complete_correlation(clean)

    report = build_report(VARIANT_NUMBER, T, statistics, mean, std, cor)

    if not is_dir_empty(output_dir):
        raise ValueError(f"Output directory {output_dir} must be empty.")

    try:
        save_report(report, output_dir)

        save_csv(clean, output_dir / "clean.csv")
        save_csv(rejected, output_dir / "rejected.csv")
        save_csv(summary, output_dir / "group_summary.csv")

    except (OSError, ValueError) as e:
        raise RuntimeError(f"Output may be incomplete in {output_dir}: {e}") from e

    print_json(data=report)
    print(f"Results successfully saved to {output_dir}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except ParsingException as e:
        print(f"Error during parsing file {e.file}: {e}.", file=sys.stderr)
        sys.exit(1)

# T — мінімальне значення y , за якого запис потрапляє до відбору
# Книжковий каталог: видання, X: Кількість сторінок, Y: Ціна, грн поріг T: 500
