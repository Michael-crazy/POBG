"""
keywords_page.py — keyword names and explanations from poe2db's Keywords page (/us|cn|tw/Keywords).

The page lists every glossary term as a card: <a href="<Slug>" class="strong fontinSmallCaps">name</a>
followed by <div class="fontinRegular">explanation</div>. overlay.glossary uses it for what the keyword
hovers do not give: the English side (poe2db's English listing pages carry no hover hashes since
2026-11-21) and terms no /cn/ hover was found for. Entries have the shape of
hover.parse_keyword_hover: {'slug', 'name', 'text', 'refs'}.
"""

from __future__ import annotations

from src.catalog.spec import Spec
from src.scrapers.common import clean_text, make_soup, slug_from_href
from src.scrapers.hover import keyword_refs

CARD_TITLE = "a.strong.fontinSmallCaps[href]"


def parse_keywords_page(html: str, spec: Spec) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for title in make_soup(html).select(CARD_TITLE):
        slug = slug_from_href(title.get("href"))
        body = title.find_next_sibling("div", class_="fontinRegular")
        if not slug or slug in out or body is None:
            continue
        refs = keyword_refs(body, spec)
        for br in body.find_all("br"):
            br.replace_with("\n")
        text = "\n".join(clean_text(line) for line in body.get_text("").split("\n"))
        out[slug] = {"slug": slug, "name": clean_text(title.get_text(" ", strip=True)) or None,
                     "text": "\n".join(line for line in text.split("\n") if line) or None, "refs": refs}
    return out
