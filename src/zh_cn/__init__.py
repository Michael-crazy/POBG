"""
zh_cn — Simplified Chinese (简体中文) for POBG, from poe2db.tw/cn.

POBG has one Chinese language slot: lang "zh-tw", record fields "*_zh_tw", poe2db's /tw/ pages.
With the environment variable POBG_ZH=cn that slot holds Simplified Chinese instead:

- the catalog points the slot at /cn/ (catalog.json here is merged over the source catalog), so the
  collectors fetch and parse poe2db's Simplified Chinese pages unchanged;
- a data file is read from data/zh_cn/<same path> when that file exists: the files the collectors
  wrote in that mode (`python -m src.zh_cn.overlay` copies them);
- fixed wording (notes, source lines, search words, tool descriptions) comes from text.py;
- answers name the slot "zh-cn": fields "*_zh_cn", lang "zh-cn", source label "poe2db (zh-CN)".

Without POBG_ZH (or with POBG_ZH=tw) nothing here changes POBG's behaviour.
"""

from __future__ import annotations

import copy
import json
import os
import re
from pathlib import Path

VARIANT = (os.environ.get("POBG_ZH") or "tw").strip().lower()
if VARIANT not in ("tw", "cn"):
    raise ValueError(f"POBG_ZH must be tw or cn, not {VARIANT!r}")

HERE = Path(__file__).resolve().parent
OVERLAY_DIR = "zh_cn"                    # data/zh_cn/<path of the file under data/>
SLOT = "zh-tw"                           # the language code the rest of POBG uses for Chinese
LANG_ALIASES = ("zh-cn", "zh-hans", "zh_cn", "cn", "zh")
_FIELD_RE = re.compile(r"_zh_tw$")
_LABELS = {"poe2db (zh-TW)": "poe2db (zh-CN)", "zh-TW": "zh-CN"}
_TW_PAGE, _CN_PAGE = "https://poe2db.tw/tw/", "https://poe2db.tw/cn/"   # records shared with the tw data (gems)


def active() -> bool:
    return VARIANT == "cn"


# ---------------------------------------------------------------------------
# CATALOG
# ---------------------------------------------------------------------------


def catalog(raw: dict) -> dict:
    """The source catalog with this variant's entries merged over it (unchanged unless active)."""
    if not active():
        return raw
    patch = json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))
    patch.pop("_note", None)
    merged = _merge(copy.deepcopy(raw), patch)
    delay = os.environ.get("POBG_POLITE_DELAY")            # collector runs: seconds between requests
    if delay:
        merged["robots"]["polite_delay_seconds"] = merged["robots"]["hover_delay_seconds"] = float(delay)
    return merged


def _merge(base, patch):
    if isinstance(base, dict) and isinstance(patch, dict):
        for key, value in patch.items():
            base[key] = _merge(base[key], value) if key in base else value
        return base
    return patch


# ---------------------------------------------------------------------------
# DATA FILES
# ---------------------------------------------------------------------------


def data_path(path) -> Path:
    """data/<rel> -> data/zh_cn/<rel> when active and that file exists; else the path unchanged."""
    path = Path(path)
    if not active():
        return path
    for parent in path.parents:
        if parent.name == "data":
            candidate = parent / OVERLAY_DIR / path.relative_to(parent)
            return candidate if candidate.exists() else path
    return path


def load_json(path) -> dict | list:
    return json.loads(data_path(path).read_text(encoding="utf-8"))


def graph_name(name: str) -> str:
    """The knowledge graph is built from the data, so each variant keeps its own file."""
    if not active():
        return name
    stem, dot, ext = name.rpartition(".")
    return f"{stem}.zh_cn{dot}{ext}"


# ---------------------------------------------------------------------------
# REQUESTS AND ANSWERS
# ---------------------------------------------------------------------------


def lang(value: str) -> str:
    """A requested language code: zh-cn and its spellings name the Chinese slot when active."""
    if active() and value in LANG_ALIASES:
        return SLOT
    return value


def present(result):
    """Rename the Chinese slot in a tool result: *_zh_tw -> *_zh_cn, "zh-tw" -> "zh-cn"."""
    if not active():
        return result
    return _rename(result)


def _rename(value):
    if isinstance(value, dict):
        return {_key(k): _rename(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_rename(v) for v in value]
    if isinstance(value, tuple):
        return tuple(_rename(v) for v in value)
    if isinstance(value, str):
        if value == SLOT:
            return "zh-cn"
        return _LABELS.get(value, value).replace(_TW_PAGE, _CN_PAGE)
    return value


def _key(key):
    if not isinstance(key, str):
        return key
    if key == SLOT:
        return "zh-cn"
    return _FIELD_RE.sub("_zh_cn", key)


# Tools that write data/: an update in this mode would put Simplified text into the shared files.
WRITING_TOOLS = ("refresh_gem", "update_data")


def refuse(tool: str) -> str | None:
    if active() and tool in WRITING_TOOLS:
        return ("简体中文模式（POBG_ZH=cn）下不在这里更新数据：数据随程序一起发布。"
                "To update, run the collectors as described in src/zh_cn/README.md.")
    return None
