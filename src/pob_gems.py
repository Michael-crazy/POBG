"""
pob_gems.py — which gems a pinned Path of Building knows, by what ids, and which can be a main skill.

    python -m src.pob_gems build <pob-gems.json> --pob-version 0.23.1 [--out data/pob/gems.json]

data/pob/gems.json is made from the PoE2 Build Assistant's gem index (sources/pob-gems.json, built
from PoB's Gems.lua and skill modules at one commit): per gem the gameId and variantId PoB saves
in a build, its granted effect, whether it is a support, and whether PoB lets it be a player's main
skill (a gem whose own skill is neither a support nor hidden from the skill list). When the file is
missing, load() answers None and POBG behaves as before.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
GEMS_FILE = Path("pob") / "gems.json"          # under data/
REASONS = {"support": "a support gem", "hidden": "hidden from PoB's skill list",
           "no_granted_effect": "no skill of its own", "missing_granted_effect": "its skill is not in PoB's data"}
_cache: dict[Path, "PobGemIndex | None"] = {}
_lock = threading.Lock()


class PobGemIndex:
    def __init__(self, doc: dict) -> None:
        self.pob = doc["pob"]
        self.by_name: dict[str, list[dict]] = defaultdict(list)
        for gem in doc["gems"]:
            self.by_name[gem["name"].casefold()].append(gem)

    def find(self, name: str, variant: str | None = None, support: bool | None = None) -> dict | None:
        """The gem PoB has under this English name: the one with this variant id, else the one of
        the asked kind (support or not), else the only one."""
        found = self.by_name.get((name or "").casefold(), [])
        for test in (lambda g: g["variantId"] == variant, lambda g: g["support"] == support):
            matches = [g for g in found if test(g)]
            if len(matches) == 1:
                return matches[0]
        return found[0] if len(found) == 1 else None

    def check(self, name: str, variant: str | None = None, support: bool | None = None) -> dict:
        """What PoB makes of this gem: known, gem_id and variant_id it saves, main_skill, why_not."""
        gem = self.find(name, variant, support)
        if gem is None:
            return {"known": False, "main_skill": False,
                    "why_not": (f"not in Path of Building {self.pob['version']} ({self.pob['commit'][:8]}), "
                                "which would leave it out")}
        why = ", ".join(REASONS.get(r, r) for r in gem["reasons"]) or "not a main skill in PoB"
        return {"known": True, "gem_id": gem["gameId"], "variant_id": gem["variantId"],
                "main_skill": gem["main_skill"], "why_not": None if gem["main_skill"] else why}


def load(data_dir: Path) -> PobGemIndex | None:
    path = Path(data_dir) / GEMS_FILE
    with _lock:
        if path not in _cache:
            _cache[path] = PobGemIndex(json.loads(path.read_text(encoding="utf-8"))) if path.exists() else None
        return _cache[path]


# ---------------------------------------------------------------------------
# BUILD
# ---------------------------------------------------------------------------


def build(index: dict, version: str) -> dict:
    """The compact file from the assistant's index (schema 1); version: PoB's release at that commit."""
    if index.get("schema_version") != 1:
        raise ValueError(f"expected pob-gems schema_version 1, not {index.get('schema_version')!r}")
    source = index["source"]
    skills = {skill["id"]: skill for skill in index["skills"]}
    gems = []
    for gem in index["gems"]:
        effect = skills.get(gem.get("grantedEffectId") or "", {})
        gems.append({"name": gem["name_en"], "gameId": gem["gameId"], "variantId": gem["variantId"],
                     "grantedEffectId": gem["grantedEffectId"], "support": bool(effect.get("support")),
                     "main_skill": bool(gem["primary_player_skill_eligible"]),
                     "reasons": list(gem.get("ineligible_reasons") or []),
                     "naturalMaxLevel": gem.get("naturalMaxLevel")})
    gems.sort(key=lambda g: (g["name"], g["gameId"], g["variantId"]))
    return {"_note": "Made by python -m src.pob_gems build from the PoE2 Build Assistant's sources/pob-gems.json.",
            "pob": {"repository": source.get("repository"), "commit": source["commit"], "version": version},
            "gems": gems}


def dump(doc: dict) -> str:
    """One gem per line, so a new PoB commit shows up as a readable diff."""
    head = json.dumps({k: v for k, v in doc.items() if k != "gems"}, ensure_ascii=False)[:-1]
    lines = ",\n".join(json.dumps(gem, ensure_ascii=False) for gem in doc["gems"])
    return head + ', "gems": [\n' + lines + "\n]}\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Make data/pob/gems.json from the assistant's gem index.")
    parser.add_argument("command", choices=["build"])
    parser.add_argument("index", type=Path)
    parser.add_argument("--pob-version", required=True, help="PoB's release at the index's commit, e.g. 0.23.1")
    parser.add_argument("--out", type=Path, default=BASE_DIR / "data" / GEMS_FILE)
    args = parser.parse_args(argv)
    doc = build(json.loads(args.index.read_text(encoding="utf-8")), args.pob_version)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(dump(doc), encoding="utf-8", newline="\n")
    eligible = sum(g["main_skill"] for g in doc["gems"])
    print(f"wrote {args.out}: {len(doc['gems'])} gems, {eligible} can be a main skill (PoB {doc['pob']['commit'][:8]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
