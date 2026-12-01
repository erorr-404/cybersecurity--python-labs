from labs.lab05.parsing import RawArticle, parse_page
from labs.lab05.analysis import clean_data
from pathlib import Path
from pandas import DataFrame
import re
from dataclasses import dataclass
from typing import Literal, Any

date_regex = r"^\d{4}\-(0[1-9]|1[012])\-(0[1-9]|[12][0-9]|3[01])$"
legal_groups = {"group-1", "group-2", "group-3", "group-4"}


def print_list(l: list[Any]) -> None:
    for i in l:
        print(i)


def read_file(path: Path) -> str:
    file = Path(path)

    if not file.exists():
        raise ValueError("File does not exist.")

    with open(file, mode="r", encoding="utf-8") as f:
        return f.read()


def main():
    f1 = Path("labs/lab05/data/variant_03/page_1.html")
    f2 = Path("labs/lab05/data/variant_03/page_2.html")

    data: list[RawArticle] = []

    for file in (f1, f2):
        content: str = read_file(file)
        articles: list[RawArticle] = parse_page(content, file.name)
        data += articles

    df = DataFrame(data)

    accepted, rejected, statistics = clean_data(df)

    for key, val in statistics.items():
        print(f"{key}: {val}")


if __name__ == "__main__":
    main()


# Засобами pandas застосуйте правила розділу 3.3. Збережіть clean.csv і rejected.csv . Дати
# записуйте як YYYY-MM-DD , пропущений y у CSV — порожньою коміркою. Навіть порожній файл
# відхилень повинен мати заголовки.
