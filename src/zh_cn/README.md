# Simplified Chinese (POBG_ZH=cn)

POBG has one Chinese language slot: `lang` "zh-tw", record fields `*_zh_tw`, poe2db's `/tw/` pages.
With the environment variable `POBG_ZH=cn` that slot holds Simplified Chinese from poe2db's `/cn/`
pages (the Tencent client's terms) instead. Nothing else in POBG knows about it; without the variable
POBG behaves exactly as upstream.

| Piece | Where |
|---|---|
| Catalog: `/cn/` for the slot, Simplified tab ids and fixed words | `catalog.json`, merged over `src/catalog/poe2db_sources.json` by `load_spec` |
| Data: `data/zh_cn/<path>` is read in place of `data/<path>` when it exists | `data_path()`, called by `read_jsonl` and the JSON data loads |
| Knowledge graph: its own file (`indexes/graph/knowledge_graph.zh_cn.json`) | `graph_name()` in `src/kg/build_graph.py` |
| Fixed wording (notes, PoB notes, search words, tool descriptions) | `text.py`, put in place by `install()` from `src/tools/mcp_server.py` |
| Answers: `*_zh_tw` → `*_zh_cn`, "zh-tw" → "zh-cn", `lang` accepts zh-cn | `present()` / `lang()`, in the server's tool wrapper and `lookup._lang` |
| `refresh_gem` and `update_data` refuse: they would write Simplified text into `data/` | `refuse()` |
| Shared PoE2DB cache: with `POBG_POE2DB_CACHE=<folder>` every poe2db.tw request goes through the PoE2 Build Assistant's cache (manifest, 404s kept, 4 s between requests of every process) | `shared_cache.py` + `poe2db_fetch.py` (a copy of the assistant's `scripts/poe2db_fetch.py`), one hook each in `common.fetch_html` / `cached_fetch` |
| Glossary gaps (no English hovers; terms with no /cn/ hover): filled from the Keywords pages | `keywords_page.py`, used by `overlay.glossary` |

The collectors also accept the few `/cn/` words they parse (前缀/后缀, 使命, 奖励, 城镇, 等级, "1 阶").

## Collecting the data

Run the collectors in a second checkout of this repository, so its `data/` and `output/` can be
overwritten, then copy the result here. Keep poe2db's load low: `POBG_POLITE_DELAY` sets the pause
between requests (4 s was used).

```bash
git clone <this repository> ../pobg-cnrun && cd ../pobg-cnrun
export POBG_ZH=cn POBG_POLITE_DELAY=4
export POBG_POE2DB_CACHE=~/.local/state/poe2-assistant/poe2db-cache   # optional: the assistant's shared cache
python -m src.scrapers.collect_passives
python -m src.scrapers.collect_items
python -m src.scrapers.collect_campaign
python -m src.scrapers.collect_currency
python -m src.scrapers.collect_atlas
python -m src.scrapers.collect_glossary            # crawls the /cn/ hovers; refuses to write (no English)
python -m src.zh_cn.overlay glossary .             # Simplified glossary: those hovers + data/'s English,
                                                   # gaps from the us/cn Keywords pages
python -m src.catalog.entity_index build
python -m src.kg.stats
cd - && python -m src.zh_cn.overlay copy ../pobg-cnrun
POBG_ZH=cn python -m pytest tests/unit/test_zh_cn.py
```

`overlay copy` takes every data file that differs from `data/`: the Chinese files and those collected
with them (passive edges with the nodes, campaign rules with the areas), so each data set in
`data/zh_cn` is one fetch. Gem records, the ladder snapshot and `data/pob` stay shared.

Game terms in `text.py` must be the ones in `data/zh_cn` (the test checks `GAME_TERMS`); Path of
Building labels are the Chinese PoB's.

## Snapshot in data/zh_cn

Collected 2026-11-21 from poe2db.tw `/cn/` (site: Release (腾讯服) 1.0) and `/us/`, with the
PathOfBuilding-PoE2 `dev` tree `0_5`, which is byte-identical to the tree and quest rewards of PoB
0.23.1 (601768bd). The Traditional Chinese `data/` is the upstream snapshot (2026-11-10 to 11-17).
