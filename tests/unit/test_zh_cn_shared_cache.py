"""The shared PoE2DB cache (src/zh_cn/shared_cache.py) and the Keywords page parser (keywords_page.py)."""
import json

import pytest
import requests

from src.catalog.spec import load_spec
from src.scrapers import common
from src.zh_cn import poe2db_fetch, shared_cache
from src.zh_cn.keywords_page import parse_keywords_page

pytestmark = pytest.mark.unit


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setenv(shared_cache.ENV, str(tmp_path))
    monkeypatch.setattr(shared_cache, "_FETCHERS", {})
    calls = []

    def opener(url):
        calls.append(url)
        return (200, b"<html>page</html>") if url.endswith("/Rings") else (404, b"")
    monkeypatch.setattr(poe2db_fetch, "_open", opener)
    monkeypatch.setattr(poe2db_fetch.Fetcher.__init__, "__defaults__",
                        (poe2db_fetch.DEFAULT_CACHE, poe2db_fetch.DELAY, None, opener, lambda s: None,
                         poe2db_fetch.time.time, None))
    return tmp_path, calls


def test_only_poe2db_urls_and_only_when_configured(cache, monkeypatch):
    assert shared_cache.handles("https://poe2db.tw/cn/Rings")
    assert shared_cache.handles("https://cdn.poe2db.tw/cache2/cn/Poe_Data_KeywordPopups_hover/ab")
    assert not shared_cache.handles("https://raw.githubusercontent.com/x/QuestRewards.lua")
    monkeypatch.delenv(shared_cache.ENV)
    assert not shared_cache.handles("https://poe2db.tw/cn/Rings")


def test_fetch_html_goes_through_the_shared_cache(cache):
    folder, calls = cache
    assert common.fetch_html("https://poe2db.tw/cn/Rings", delay=99) == "<html>page</html>"
    assert common.fetch_html("https://poe2db.tw/cn/Rings") == "<html>page</html>"
    assert calls == ["https://poe2db.tw/cn/Rings"]
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["pages"][0]["file"] == "cn/Rings.html"
    with pytest.raises(requests.HTTPError):
        common.fetch_html("https://poe2db.tw/cn/Nope")
    with pytest.raises(requests.HTTPError):
        common.fetch_html("https://poe2db.tw/cn/Nope")
    assert calls.count("https://poe2db.tw/cn/Nope") == 1      # the 404 is recorded, not asked again


def test_offline_reads_the_shared_cache(cache, tmp_path):
    folder, calls = cache
    (folder / "cn").mkdir()
    (folder / "cn" / "Belts.html").write_text("belts", encoding="utf-8")
    own = tmp_path / "own" / "Belts.html"
    assert common.cached_fetch("https://poe2db.tw/cn/Belts", own, fetch=None, offline=True) == "belts"
    assert common.cached_fetch("https://poe2db.tw/cn/Gone", own, fetch=None, offline=True) is None
    assert calls == []


def test_keywords_page_cards():
    html = ('<div><a href="Onslaught" class="strong fontinSmallCaps">Onslaught</a><div class="fontinRegular">'
            'Grants 20% increased <a data-keyword="SkillSpeed" href="Skill_Speed" class="KeywordPopups">Skill Speed'
            '</a>.<br />Lasts 4 seconds.</div></div>'
            '<div><a href="Maim" class="strong fontinSmallCaps">瘫痪</a><div class="fontinRegular">减速</div></div>')
    entries = parse_keywords_page(html, load_spec())
    assert entries["Onslaught"]["name"] == "Onslaught"
    assert entries["Onslaught"]["text"] == "Grants 20% increased Skill Speed.\nLasts 4 seconds."
    assert [r.slug for r in entries["Onslaught"]["refs"]] == ["Skill_Speed"]
    assert entries["Maim"] == {"slug": "Maim", "name": "瘫痪", "text": "减速", "refs": []}
