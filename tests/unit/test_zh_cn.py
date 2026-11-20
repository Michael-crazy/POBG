"""Simplified Chinese (src/zh_cn): the catalog patch, data files, answers and the fixed wording."""
import json
import re
import string

import pytest

from src import zh_cn
from src.catalog.spec import SPEC_PATH, load_spec
from src.tools import atlas, build_tools, campaign, currency, search_string
from src.zh_cn import text
from src.zh_cn.overlay import copy_overlay

pytestmark = pytest.mark.unit

DATA = SPEC_PATH.parent.parent.parent / "data"


@pytest.fixture
def cn(monkeypatch):
    monkeypatch.setattr(zh_cn, "VARIANT", "cn")


def test_every_catalog_patch_entry_replaces_an_existing_one():
    base = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    patch = json.loads((zh_cn.HERE / "catalog.json").read_text(encoding="utf-8"))
    patch.pop("_note")

    def walk(b, p, path):
        for key, value in p.items():
            assert key in b, f"{'/'.join(path + [key])} is not in the source catalog"
            if isinstance(value, dict):
                walk(b[key], value, path + [key])
    walk(base, patch, [])


def test_the_chinese_slot_points_at_cn_only_when_active(cn, monkeypatch):
    spec = load_spec()
    assert spec.resolve_url("Fireball", "zh-tw") == "https://poe2db.tw/cn/Fireball"
    assert spec.section_ids("passive_keystones", "list")["zh-tw"] == "基石天赋Passive"
    assert spec.source("atlas")["panes"]["zh-tw"]["tiers"] == "引路石物品"
    monkeypatch.setattr(zh_cn, "VARIANT", "tw")
    assert load_spec().resolve_url("Fireball", "zh-tw") == "https://poe2db.tw/tw/Fireball"


def test_polite_delay_can_be_raised_for_a_collector_run(cn, monkeypatch):
    monkeypatch.setenv("POBG_POLITE_DELAY", "4")
    robots = load_spec().raw["robots"]
    assert robots["polite_delay_seconds"] == robots["hover_delay_seconds"] == 4.0


def test_data_files_come_from_the_overlay_when_it_has_them(cn, tmp_path):
    (tmp_path / "data" / "zh_cn" / "kg").mkdir(parents=True)
    (tmp_path / "data" / "kg").mkdir()
    shared, own = tmp_path / "data" / "kg" / "keywords.jsonl", tmp_path / "data" / "kg" / "other.jsonl"
    overlay = tmp_path / "data" / "zh_cn" / "kg" / "keywords.jsonl"
    for path in (shared, own, overlay):
        path.write_text("{}\n", encoding="utf-8")
    assert zh_cn.data_path(shared) == overlay
    assert zh_cn.data_path(own) == own
    assert zh_cn.graph_name("knowledge_graph.json") == "knowledge_graph.zh_cn.json"


def test_nothing_changes_when_not_active(tmp_path):
    (tmp_path / "data" / "zh_cn").mkdir(parents=True)
    (tmp_path / "data" / "zh_cn" / "a.json").write_text("{}", encoding="utf-8")
    assert zh_cn.data_path(tmp_path / "data" / "a.json") == tmp_path / "data" / "a.json"
    result = {"name_zh_tw": "火球", "lang": "zh-tw"}
    assert zh_cn.present(result) is result
    assert zh_cn.lang("zh-cn") == "zh-cn" and zh_cn.refuse("update_data") is None


def test_answers_name_the_slot_zh_cn(cn):
    result = {"name_zh_tw": "火球术", "lang": "zh-tw", "sources": [{"label": "poe2db (zh-TW)", "url": "u"}],
              "rows": [("zh-tw", {"stats_zh_tw": ["a"]})], "count": 3,
              "url_zh_tw": "https://poe2db.tw/tw/Fireball", "md": "[火球](https://poe2db.tw/tw/Fireball)"}
    assert zh_cn.present(result) == {"name_zh_cn": "火球术", "lang": "zh-cn",
                                     "sources": [{"label": "poe2db (zh-CN)", "url": "u"}],
                                     "rows": [("zh-cn", {"stats_zh_cn": ["a"]})], "count": 3,
                                     "url_zh_cn": "https://poe2db.tw/cn/Fireball",
                                     "md": "[火球](https://poe2db.tw/cn/Fireball)"}
    assert zh_cn.lang("zh-cn") == zh_cn.lang("zh-hans") == "zh-tw"
    assert "POBG_ZH=cn" in zh_cn.refuse("update_data") and zh_cn.refuse("get_gem") is None


def placeholders(value) -> list:
    if isinstance(value, str):
        return sorted(f for _, f, _, _ in string.Formatter().parse(value) if f)
    if isinstance(value, dict):
        return sorted((k, placeholders(v)) for k, v in value.items())
    return [placeholders(v) for v in value]


def test_the_simplified_wording_matches_the_traditional_tables():
    tw = build_tools.TEXT["zh-tw"]
    assert set(text.BUILD_TOOLS) == set(tw)
    for key in tw:
        assert placeholders(text.BUILD_TOOLS[key]) == placeholders(tw[key]), key
    pairs = [(text.CAMPAIGN["PENALTY_NOT_IN_DATA"], campaign.PENALTY_NOT_IN_DATA["zh-tw"]),
             (text.CAMPAIGN["NOT_IN_DATA"], campaign.NOT_IN_DATA["zh-tw"]),
             (text.CAMPAIGN["LIMIT_NOTES"], campaign.LIMIT_NOTES["zh-tw"]),
             (text.CAMPAIGN["MAP_NOTES"], campaign.MAP_NOTES["zh-tw"]),
             (text.ATLAS["NOT_IN_DATA"], atlas.NOT_IN_DATA["zh-tw"]), (text.ATLAS["TIER_NAME"], atlas.TIER_NAME["zh-tw"]),
             (text.SEARCH_STRING["NOTES"], search_string.NOT_CHECKED["zh-tw"]),
             (text.CURRENCY["NOT_IN_DATA"], currency.NOT_IN_DATA["zh-tw"]),
             (text.CURRENCY["ESSENCE_NOTE"], currency.ESSENCE_NOTE["zh-tw"])]
    for cn_value, tw_value in pairs:
        assert placeholders(cn_value) == placeholders(tw_value)
    assert set(text.SEARCH_STRING["HOW_TO_USE"]) == set(search_string.HOW_TO_USE)
    for tw_word in text.CAMPAIGN["REWARD_WORDS"]:
        assert any(tw_word in words for _, words in campaign.REWARD_TAGS)
    assert text.ATLAS["TIER_WORDS"].match("阶级 16").group(1) == "16"
    assert text.ATLAS["TIER_WORDS"].match("第 3 阶").group(2) == "3"


def test_the_simplified_wording_has_no_traditional_characters():
    traditional = re.compile("[們個這過與從於為後來會無點樣種實現發動們開關門們應該當點擊數據]")
    texts = json.dumps([text.BUILD_TOOLS, text.CAMPAIGN["NOT_IN_DATA"], text.CAMPAIGN["LIMIT_NOTES"],
                        text.CAMPAIGN["MAP_NOTES"], text.ATLAS["NOT_IN_DATA"], text.SEARCH_STRING,
                        text.CURRENCY["NOT_IN_DATA"]], ensure_ascii=False)
    assert not traditional.findall(texts)


@pytest.mark.skipif(not (DATA / "zh_cn").exists(), reason="no Simplified Chinese data in this checkout")
def test_every_game_term_in_the_wording_is_in_the_simplified_data():
    blob = "".join(p.read_text(encoding="utf-8") for p in (DATA / "zh_cn").rglob("*.json*"))
    missing = [term for term in text.GAME_TERMS if term not in blob]
    assert missing == []


def test_overlay_copies_what_the_run_changed(tmp_path):
    run, data = tmp_path / "run" / "data", tmp_path / "data"
    for folder in (run / "kg", run / "passive_tree", data / "kg", data / "passive_tree", run / "skill_gems",
                   data / "skill_gems"):
        folder.mkdir(parents=True)
    (run / "kg" / "keywords.jsonl").write_text('{"slug": "a", "name_zh_tw": "简"}\n', encoding="utf-8")
    (data / "kg" / "keywords.jsonl").write_text('{"slug": "a", "name_zh_tw": "繁"}\n', encoding="utf-8")
    (run / "passive_tree" / "passive_edges.jsonl").write_text('{"from": 1, "to": 2}\n', encoding="utf-8")
    (data / "passive_tree" / "passive_edges.jsonl").write_text('{"from": 1, "to": 3}\n', encoding="utf-8")
    for folder in (run, data):
        (folder / "skill_gems" / "same.jsonl").write_text('{"slug": "b"}\n', encoding="utf-8")
    rows = copy_overlay(run, data)
    assert [(r["file"], r["chinese"], r["zh"]) for r in rows] == [
        ("kg/keywords.jsonl", True, {"name_zh_tw": 1}), ("passive_tree/passive_edges.jsonl", False, {})]
    assert (data / "zh_cn" / "kg" / "keywords.jsonl").read_text(encoding="utf-8").count("简") == 1
    assert not (data / "zh_cn" / "skill_gems").exists()
