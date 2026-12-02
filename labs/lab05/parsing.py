from dataclasses import dataclass

from bs4 import BeautifulSoup, Tag
from bs4.element import AttributeValueList


class ParsingException(Exception):
    def __init__(
        self,
        *args: object,
        file: str,
    ) -> None:
        super().__init__(*args)
        self.file = file


@dataclass
class RawArticle:
    source_file: str
    card_index: int
    record_id: str  # data-id
    observed_at: str  # datetime
    group: str
    x: str
    y: str


def get_simple_value(tag: Tag | None) -> str:
    if tag is None:
        return ""

    return tag.get_text().strip()


def parse_page(html: str, source_file: str) -> list[RawArticle]:
    parser = BeautifulSoup(html, "html.parser")

    articles: list[RawArticle] = []

    container: Tag | None = parser.select_one("main#measurements")

    if container is None:
        raise ParsingException("Can not find container.", file=source_file)

    for c_index, art in enumerate(container.select("article.measurement"), start=1):
        record_id_attr: str | AttributeValueList = art.attrs.get("data-id", "")
        record_id: str = (
            record_id_attr.strip() if isinstance(record_id_attr, str) else ""
        )

        datetime_tag: Tag | None = art.select_one("time")
        if datetime_tag is not None:
            d_time_attr: str | AttributeValueList = datetime_tag.attrs.get(
                "datetime", ""
            )
            d_time: str = d_time_attr.strip() if isinstance(d_time_attr, str) else ""
        else:
            d_time: str = ""

        group: str = get_simple_value(art.select_one(".group"))
        x: str = get_simple_value(art.select_one(".x"))
        y: str = get_simple_value(art.select_one(".y"))

        article = RawArticle(source_file, c_index, record_id, d_time, group, x, y)
        articles.append(article)

    if len(articles) == 0:
        raise ParsingException("Can not find articles.", file=source_file)

    return articles
