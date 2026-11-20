"""The pinned PoB's gem index (src/pob_gems.py) in export_pob and verify_build."""
import json

import pytest

from src import pob_gems
from tests.integration.test_build_tools_export import gems_of, make_tools, reasons

pytestmark = pytest.mark.integration

POB = {"repository": "https://example.invalid/PathOfBuilding-PoE2.git", "commit": "601768bd" + "0" * 32,
       "version": "0.23.1"}


def gem(name, game_id, variant, support=False, main_skill=None):
    return {"name": name, "gameId": game_id, "variantId": variant, "grantedEffectId": f"{variant}Player",
            "support": support, "main_skill": (not support) if main_skill is None else main_skill,
            "reasons": ["support"] if support else ([] if main_skill is not False else ["hidden"]),
            "naturalMaxLevel": 1 if support else 20}


UNEARTH = gem("Unearth", "Metadata/Items/Gems/SkillGemUnearth", "Unearth")
HERALD = gem("Herald of Ash", "Metadata/Items/Gems/SkillGemHeraldOfAsh", "HeraldOfAsh")
ADDED_FIRE = gem("Added Fire Damage", "Metadata/Items/Gem/SupportGemAddedFire", "AddedFireSupport", support=True)


def with_index(base, gems):
    tools = make_tools(base)
    path = tools.lookup.data_dir / pob_gems.GEMS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(pob_gems.dump({"pob": POB, "gems": gems}), encoding="utf-8")
    return tools


def test_export_writes_the_ids_the_pinned_pob_saves(tmp_path):
    res = with_index(tmp_path, [UNEARTH, HERALD, ADDED_FIRE]).export_pob(
        "Witch", ["Heart of Ice"], ["Unearth: Added Fire Damage", "Herald of Ash"])
    assert gems_of(res) == [[("Unearth", "Metadata/Items/Gems/SkillGemUnearth"),
                             ("Added Fire Damage", "Metadata/Items/Gem/SupportGemAddedFire")],
                            [("Herald of Ash", "Metadata/Items/Gems/SkillGemHeraldOfAsh")]]
    assert res["not_exported"] == []


def test_a_gem_the_pinned_pob_lacks_is_left_out_with_the_reason(tmp_path):
    res = with_index(tmp_path, [UNEARTH, HERALD]).export_pob("Witch", ["Heart of Ice"], ["Unearth: Added Fire Damage"])
    assert gems_of(res) == [[("Unearth", "Metadata/Items/Gems/SkillGemUnearth")]]
    assert "not in Path of Building 0.23.1 (601768bd)" in reasons(res)["Added Fire Damage"]


def test_a_skill_pob_does_not_take_as_a_main_skill_is_not_a_group(tmp_path):
    hidden = {**HERALD, "main_skill": False, "reasons": ["hidden"]}
    res = with_index(tmp_path, [UNEARTH, hidden, ADDED_FIRE]).export_pob("Witch", ["Heart of Ice"],
                                                                          ["Herald of Ash", "Unearth"])
    assert gems_of(res) == [[("Unearth", "Metadata/Items/Gems/SkillGemUnearth")]]
    assert ("cannot be a group's skill in Path of Building (hidden from PoB's skill list)"
            in reasons(res)["Herald of Ash"])


def test_verify_build_tells_which_gems_can_be_the_main_skill(tmp_path):
    tools = with_index(tmp_path, [UNEARTH, {**HERALD, "main_skill": False, "reasons": ["hidden"]}])
    facts = {f["name"]: f.get("pob") for f in tools.verify_build(gems=["Unearth", "Herald of Ash",
                                                                        "Added Fire Damage"])["verified"]["gems"]}
    assert facts["Unearth"] == {"known": True, "main_skill": True, "why_not": None}
    assert facts["Herald of Ash"] == {"known": True, "main_skill": False, "why_not": "hidden from PoB's skill list"}
    assert facts["Added Fire Damage"]["known"] is False and facts["Added Fire Damage"]["main_skill"] is False


def test_without_the_index_nothing_changes(tmp_path):
    tools = make_tools(tmp_path)
    res = tools.export_pob("Witch", ["Heart of Ice"], ["Unearth: Added Fire Damage"])
    assert gems_of(res)[0][1] == ("Added Fire Damage", "Metadata/Items/Gems/Added_Fire_Damage")
    assert "pob" not in tools.verify_build(gems=["Unearth"])["verified"]["gems"][0]


def test_find_prefers_the_variant_then_the_kind():
    index = pob_gems.PobGemIndex({"pob": POB, "gems": [
        gem("Unleash", "Metadata/Items/Gems/SkillGemUnleash", "Unleash"),
        gem("Unleash", "Metadata/Items/Gem/SupportGemUnleash", "UnleashSupport", support=True)]})
    assert index.find("Unleash", "UnleashSupport")["support"] is True
    assert index.find("unleash", None, support=False)["variantId"] == "Unleash"
    assert index.find("Unleash") is None                       # two gems, nothing to tell them apart
    assert index.check("Nothing")["known"] is False


def test_build_from_the_assistant_index():
    index = {"schema_version": 1, "source": {"repository": POB["repository"], "commit": POB["commit"]},
             "gems": [{"name_en": "Firebolt", "gameId": "Metadata/Items/Gems/SkillGemFirebolt", "variantId": "Firebolt",
                       "grantedEffectId": "FireboltPlayer", "naturalMaxLevel": 20,
                       "primary_player_skill_eligible": True, "ineligible_reasons": []}],
             "skills": [{"id": "FireboltPlayer", "support": False}]}
    doc = pob_gems.build(index, "0.23.1")
    assert doc["pob"]["version"] == "0.23.1" and doc["gems"][0]["main_skill"] is True
    assert json.loads(pob_gems.dump(doc)) == doc
    with pytest.raises(ValueError, match="schema_version 1"):
        pob_gems.build({**index, "schema_version": 2}, "0.23.1")
