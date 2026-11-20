"""
overlay.py — copy the data files a POBG_ZH=cn collector run wrote into data/zh_cn/.

    POBG_ZH=cn python -m src.zh_cn.overlay glossary <run folder>   # after collect_glossary has crawled
    python -m src.zh_cn.overlay copy <run folder> [--data data]

<run folder> is a second checkout of this repository in which the collectors ran with POBG_ZH=cn
(src/zh_cn/README.md has the steps). Every data file there that differs from data/<same path> is
copied to data/zh_cn/<same path>: the files with Chinese text, and the ones collected with them
(passive edges with the nodes, campaign rules with the areas), so each data set stays one fetch.
A summary of the Chinese coverage per file is printed.

`glossary` writes the run's kg/keywords.jsonl from the /cn/ keyword hovers collect_glossary cached
and the English of data/kg/keywords.jsonl: poe2db's English listing pages no longer carry hover
hashes (2026-11-21), so collect_glossary finds no English terms and refuses to write.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from src.zh_cn import OVERLAY_DIR

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def holds_chinese(value) -> bool:
    if isinstance(value, dict):
        return any(k == "zh-tw" or k.endswith("_zh_tw") or holds_chinese(v) for k, v in value.items())
    if isinstance(value, list):
        return any(holds_chinese(v) for v in value)
    return False


def read_any(path: Path) -> list | dict:
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


def coverage(doc) -> dict[str, int]:
    """Records with a non-empty value per top-level Chinese field (JSONL files)."""
    if not isinstance(doc, list):
        return {}
    keys = sorted({k for row in doc for k in row if k.endswith("_zh_tw") and not k.startswith("url")})
    return {k: sum(1 for row in doc if row.get(k)) for k in keys}


def copy_overlay(run_data: Path, data: Path) -> list[dict]:
    rows = []
    for source in sorted(p for p in run_data.rglob("*") if p.suffix in (".json", ".jsonl")):
        rel = source.relative_to(run_data)
        if rel.parts[0] == OVERLAY_DIR:
            continue
        shared = data / rel
        if shared.exists() and shared.read_bytes() == source.read_bytes():
            continue
        doc = read_any(source)
        target = data / OVERLAY_DIR / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        records = len(doc) if isinstance(doc, list) else 1
        rows.append({"file": rel.as_posix(), "records": records, "chinese": holds_chinese(doc), "zh": coverage(doc),
                     "shared_records": len(read_any(shared)) if shared.exists() and isinstance(doc, list) else None})
    return rows


def glossary(run: Path, data: Path) -> dict:
    """Write <run>/data/kg/keywords.jsonl: English from data/, Chinese from the run's cached hovers."""
    from src import zh_cn
    from src.catalog.spec import load_spec
    from src.scrapers import collect_glossary as g
    from src.scrapers.common import read_jsonl, write_jsonl

    if not zh_cn.active():
        raise SystemExit("run this with POBG_ZH=cn")
    spec, cache = load_spec(), run / "output" / "cache"
    hashes = g.harvest_refs(spec, page_cache=cache / "pages", detail_cache=cache / "detail")

    def offline(url):
        raise RuntimeError(f"offline: {url}")
    g.fill_from_gem_hovers(spec, hashes, fetch=offline, data_dir=run / "data", page_cache=cache / "pages",
                           cache_dir=cache / "hover", offline=True)
    chinese = g.crawl(spec, hashes, fetch=offline, cache_dir=cache / "hover", offline=True)["zh-tw"]
    built = {e["slug"]: e for e in g.build_entries(spec, {"en": {}, "zh-tw": chinese})}
    entries = []
    for row in read_jsonl(data / "kg" / "keywords.jsonl"):
        zh = built.pop(row["slug"], None) or {}
        see_also = row["see_also"] + [s for s in zh.get("see_also", []) if s not in row["see_also"]]
        entries.append({**row, "name_zh_tw": zh.get("name_zh_tw"), "text_zh_tw": zh.get("text_zh_tw"),
                        "see_also": see_also, "url_zh_tw": spec.resolve_url(row["slug"], "zh-tw")})
    write_jsonl(run / "data" / "kg" / "keywords.jsonl", entries)
    return {"keywords": len(entries), "with_chinese": sum(1 for e in entries if e["text_zh_tw"]),
            "chinese_only_left_out": sorted(built)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Copy a POBG_ZH=cn collector run's data into data/zh_cn/.")
    parser.add_argument("command", choices=["glossary", "copy"])
    parser.add_argument("run", type=Path, help="the checkout the collectors ran in")
    parser.add_argument("--data", type=Path, default=BASE_DIR / "data")
    args = parser.parse_args(argv)
    if args.command == "glossary":
        print(json.dumps(glossary(args.run, args.data), ensure_ascii=False))
        return 0
    rows = copy_overlay(args.run / "data", args.data)
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))
    print(f"copied {len(rows)} files to {args.data / OVERLAY_DIR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
