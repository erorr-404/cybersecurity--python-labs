from bs4.element import AttributeValueList
from bs4 import BeautifulSoup, Tag
from dataclasses import dataclass


class ParsingException(Exception):
    pass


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

    container: Tag | None = parser.select_one("#measurements")

    if container is None:
        raise ParsingException("Can not find container.")

    for art in container.find_all("article"):

        c_index_tag: Tag | None = art.select_one("h2 > span")
        c_index_raw: str = get_simple_value(c_index_tag)

        try:
            c_index: int = int(c_index_raw)
        except ValueError:
            c_index = -1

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
        raise ParsingException("Can not find articles.")

    return articles
