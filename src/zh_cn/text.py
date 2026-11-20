"""
text.py — POBG's fixed Chinese wording in Simplified Chinese, used when POBG_ZH=cn.

Game terms are the ones on poe2db.tw/cn (the data in data/zh_cn holds every one of them; the test
tests/unit/test_zh_cn.py checks the list in GAME_TERMS against it). Path of Building labels are the
Chinese PoB's (导入／导出 BD, 装备, 配置, 备注, 天赋).

install() puts these tables in place of the Traditional Chinese ones and renames the Chinese slot
in the MCP server's descriptions. It changes nothing unless POBG_ZH=cn.
"""

from __future__ import annotations

import re

from src import zh_cn

# Game terms used in the wording below, each found in the Simplified Chinese data (see the test), and the
# ones read from a poe2db /cn/ page's text instead (not in the collected fields).
PAGE_TERMS = {"舆图": "https://poe2db.tw/cn/Waystones (舆图天赋树, 2026-11-21)"}
GAME_TERMS = (
    "天赋", "升华", "技能宝石", "辅助宝石", "精魂", "未切割的辅助宝石", "工匠石", "权杖", "项链", "胸甲", "护符", "药剂",
    "腰带", "珠宝", "符文", "灵魂核心", "插槽", "品质", "引路石", "石板", "亵渎", "精华", "催化剂", "预兆", "通货",
    "区域等级", "抗性", "生命", "魔力", "属性", "暴击球", "狂怒球", "耐力球", "感电", "点燃", "冰缓", "冰冻", "流血",
    "中毒", "致盲", "丝克玛试炼", "力量", "敏捷", "智慧",
)

BUILD_TOOLS = {
    "header": "## 资料来源",
    "fetched": "{label}，抓取于 {date}",
    "no_page": "没有 poe2db 页面的天赋",
    "zh_text": "这些天赋的简体中文名称与属性文字",
    "path_note": ("这是近似路线：从职业起点连到每个目标，但不保证点数最少。points_alone 是单独点该目标的成本，"
                  "added_points 是只有该目标才需要的点数。武器组天赋点与珠宝不在计算内。"),
    "removed": "本地资料查无（已移除）：{names}",
    "replaced": "{name}（改用 {other}）",
    "reference": "参考流派：[{label}]({url})，天梯快照 {date}",
    "matched": "，符合 {total} 个角色",
    "ninja": "poe.ninja PoE2 流派",
    "pob_title": "{name}（POBG）",
    "level_word": "等级",
    "after_stage": "要到 {stage} 之后才点得到：该阶段的天赋点已用完",
    "pob_stage": ("阶段 {name}：角色等级 {level}，天赋点 {passive_points} 点（其中使命 {quest_passive_points} 点），"
                  "升华点 {ascendancy_points} 点，技能宝石最高 {skill_gem_level} 级，辅助宝石最高第 {support_gem_tier} 阶，"
                  "辅助插槽 {support_sockets} 个，使命精魂 {quest_spirit}。导入码含 {trees} 个天赋树，每个阶段一个"
                  "（PoB：天赋页上方的天赋树列表）；技能与装备是本阶段的，较早阶段天赋树的属性点也按这些技能与装备的需求分配。"),
    "pob_stage_gear": "装备词缀按 {level} 级物品能出的最高阶上限写入：这是该阶段的目标，不是实际会出现的数值（词缀是随机的）。",
    "pob_notes": ("由 POBG 根据 poe2db 与 PathOfBuilding-PoE2 资料生成（天赋树 {tree}），{date}。\n"
                  "{gear}\n"
                  "角色等级 {level}；技能宝石为该等级可用的最高级（上限 {max}）、品质 {quality}。"),
    "pob_notes_no_gear": "不含装备：PoB 显示的数字只反映天赋与宝石；攻击技能需在“装备”页加入武器。",
    "pob_notes_gear": "装备词缀为最高阶的上限，是理想值，实际装备通常较低，可在“装备”页修改。",
    "pob_facts": [
        "角色等级 {level}。每颗技能宝石按其等级表设为 {level} 级角色用得了的最高级（上限 {max}）、品质 {quality}；"
        "辅助宝石没有等级。",
        "导入码不含装备，PoB 显示的伤害与防御只反映天赋与宝石。",
        "需要武器的攻击技能，在 PoB 的“装备”页加入武器之前会显示为停用。",
        "天赋树版本 {tree}。请先把 Path of Building 更新到最新版：较旧的版本会略过它不认识的天赋与宝石，"
        "也可能拒绝它没有的天赋树版本或升华。",
    ],
    "pob_over": "这条路线用了 {used} 点天赋，超过可用的 {limit} 点。",
    "pob_over_asc": "这条路线用了 {used} 点升华天赋，超过可用的 {limit} 点。",
    "pob_attribute": "路线上的 {count} 个属性天赋点优先补足宝石的属性需求：{parts}。可在 PoB 的天赋树上逐个更改。",
    "pob_attribute_asked": "路线上的 {count} 个属性天赋点按指定设为：{parts}。",
    "pob_gear": ("装备词缀按最高阶的上限写入：这是理想值，不是实际会出现的数值（词缀是随机的），可在 PoB 的“装备”页修改。"
                 "不含品质、符文与灵魂核心、插槽与珠宝；PoB 不认识的基底或词缀，会在 PoB 中被略过或标为不支持。"
                 "药剂与护符已设为启用；护符 2、3 需要腰带有足够的护符栏位。"),
    "pob_item_level": "{item} 需要 {needed} 级，高于角色等级 {level}。",
    "pob_short": ("{attribute}：宝石与装备需要 {need}，目前 {have}；还差 {gap}，要靠装备或更多天赋补足。"
                  "只计入固定属性，不含百分比提高与需求降低。"),
    "pob_spirit": "精魂：常驻技能与其辅助宝石共保留 {need}，角色只有 {have}，还差 {gap}。请拿掉一个常驻技能或会保留精魂的"
                  "辅助宝石，或从装备取得精魂。计入使命奖励、权杖的精魂与固定精魂，不含百分比提高。",
    "pob_config_on": "PoB 配置已开启（每一项都依据本流派自己的宝石、天赋或装备）：{names}。PoB 的伤害按这些状态计算。",
    "pob_config_none": "本流派没有任何 PoB 配置项的依据：伤害按无任何状态计算。",
    "pob_config_off": "按指定不写入 PoB 配置：伤害按无任何状态计算。",
    "pob_config_charges": "球类按最大颗数计算，可在 PoB“配置”页改成较少的颗数。",
    "pob_config_ladder": "poe.ninja 的天梯导出对每个角色都开启这些项，但本流派没有来源，所以这里没开：{names}。"
                         "和天梯伤害比较时请考虑这一点。",
    "config_labels": {
        "usePowerCharges": "暴击球", "useFrenzyCharges": "狂怒球", "useEnduranceCharges": "耐力球",
        "conditionCritRecently": "近期暴击", "conditionEnemyShocked": "敌人感电", "conditionEnemyIgnited": "敌人点燃",
        "conditionEnemyChilled": "敌人冰缓", "conditionEnemyFrozen": "敌人冰冻", "conditionEnemyBleeding": "敌人流血",
        "conditionEnemyPoisoned": "敌人中毒", "conditionEnemyBlinded": "敌人致盲", "conditionEnemyDazed": "敌人眩晕",
        "conditionEnemyLightningExposure": "闪电曝露", "conditionEnemyColdExposure": "冰霜曝露",
        "conditionEnemyFireExposure": "火焰曝露"},
    "pob_spirit_unknown": "{names} 保留的精魂未计入：资料中是随宝石等级变化的范围（召唤物技能）或没有记载。请在 PoB 确认精魂。",
    "pob_spirit_quests": "精魂已计入所有精魂使命奖励（与 PoB 默认相同）；游戏中它们分别在区域等级 {levels} 取得。",
    "pob_level_low": "这条路线用了 {points} 点天赋，需要 {needed} 级；导入码按指定设为 {level} 级。",
    "pob_no_attribute": "路线上的 {count} 个属性天赋点在 PoB 中选定属性前不提供任何属性（技能宝石没有指出属性；"
                        "可传入 `attribute`）。",
    "pob_unchecked": "{names} 的辅助宝石兼容性未检查：知识图谱没有它的资料，请在 PoB 中确认。",
    "attribute_names": {"str": "力量", "dex": "敏捷", "int": "智慧"},
    "pob_level_unknown": ("本机资料没有 PoB 的章节表（请更新天赋资料），所以导入码写的是 1 级。PoB 会按点数改成正确等级，"
                          "但在重新计算前显示的是 1 级的数字：请手动改一次等级。"),
    "pob_how": "在 Path of Building（PoE2）：导入／导出 BD → 把导入码粘贴到“输入链接或分享码以导入 BD”栏 → 导入。",
}

CAMPAIGN = {
    "INTERLUDE_WORDS": ("interlude", "interludes", "插曲", "間歇", "间歇"),
    "REWARD_WORDS": {"天賦點": "天赋点", "護符": "护符", "屬性": "属性", "防禦": "防御"},
    "PENALTY_NOT_IN_DATA": "各章节后的元素抗性惩罚：本机资料没有（update_data 范围 atlas 会加上）。",
    "NOT_IN_DATA": [
        "头目的机制与打法（区域攻略以外）：本机资料没有。",
        "掉落几率：未切割的宝石与工匠石从其掉落等级起随机掉落；上限表示到此时可能掉落的，不代表角色一定已取得。",
        "装备上的精魂（权杖、项链、胸甲）不计入阶段总数，只计使命奖励的精魂。",
        "玩家实际到达的角色等级取决于玩法；`level` 是该阶段最高的区域等级。",
    ],
    "LIMIT_NOTES": ("天赋点：等级点数（等级 − 1）加上到此为止的使命点数；PoB 把使命点数同时算作天赋点与武器切换点，"
                    "PoB 没有放进任何章节的奖励（尾声）计入最后一章。"
                    "宝石等级：该等级可用的最高等级；技能与精魂宝石的阶级，以该宝石等级所需的角色等级起算。"
                    "辅助宝石阶级：到此区域等级会掉落的最高未切割的辅助宝石等级。"
                    "插槽：到此时会掉落的工匠石能设定的数量。"),
    "MAP_NOTES": ("地图阶段：等级是该引路石阶级的区域等级；升华点加上该等级可进行的后期试炼（poe2db 升华职业页）。"
                  "resistance_penalty：从该等级起的元素抗性惩罚（poe2db 引路石页）。"),
}

ATLAS = {
    "NOT_IN_DATA": ["某个词缀让地图对这个流派有多难：没有计算，只有词缀写了什么。",
                    "各区域等级的怪物伤害与生命、地图头目与巅峰头目：本机资料没有。",
                    "T16 引路石怎么取得：本机资料没有。",
                    "舆图天赋、石板与亵渎引路石词缀：未收集。"],
    "TIER_NAME": "地图（阶级 {tier}）",
    "TIER_WORDS": re.compile(r"^(?:(?:t|tier|maps?\s*t?|map\s*tier|階級|阶级|地圖|地图)\s*(\d+)|第\s*(\d+)\s*[階阶])$"),
}

SEARCH_STRING = {
    "NOTES": ["字符串是正则表达式，请原样使用。它已对照这个装备类别（或引路石）在资料里的所有词缀、名称、固定词缀、属性行与需求行，"
              "以及目录列出的每件物品都有的行（稀有度、物品等级、品质；引路石的复活次数等）。没有检查：稀有物品的随机名称、"
              "同一仓库里其他类别的物品，以及资料里没有中文写法的固定行（普通稀有度、已腐化、未鉴定、大部分引路石属性行）。"
              "国服客户端的固定行写法还没在游戏里核对过。请先在游戏里试过再依赖它。",
              "字符串必须与游戏客户端的语言一致：简体中文客户端用 zh-cn 那串。"],
    "HOW_TO_USE": {"gear": "把字符串粘贴到仓库或商人窗口的搜索框：有任一个想要词缀的物品会亮起。每一串都可以单独使用。",
                   "maps": "把字符串粘贴到仓库的搜索框：有这些词缀的引路石不会亮，亮着的就是没有这些词缀的；"
                           "但 `unmatched`、`missing` 或 `left_out` 列出的词缀不在字符串里。"},
}

CURRENCY = {
    "CATEGORY_WORDS": {"通货": "currency", "可堆叠通货": "currency", "精华": "essence", "催化剂": "catalyst",
                       "预兆": "omen", "符文": "augment", "灵魂核心": "augment"},
    "NOT_IN_DATA": ["价格与兑换比例：未收集。",
                    "掉落来源与几率：本机资料没有。drop_level 是 poe2db 的 DropLevel，即可能掉落的最低区域等级；"
                    "只来自特定内容（联盟机制、头目、商人）的物品，这个值可能很低。",
                    "制作步骤与策略：本机资料没有，只有每个通货的效果。"],
    "ESSENCE_NOTE": "这个精华在各装备类别保证的词缀，用 modifiers_for 查（item：装备类别，group：{group}）。",
}

# Words in POBG's English and Chinese descriptions that name the Chinese slot.
_DESCRIBE = (("繁體中文", "简体中文"), ("Traditional Chinese", "Simplified Chinese"), ("zh-tw", "zh-cn"),
             ("zh-TW", "zh-CN"))


# Gem records, tags and effect lines are English only (as in the Traditional Chinese setup).
TERMS_RULE = (" Chinese game terms: use only the Chinese names the tools return (name_zh_cn, keyword and item "
              "names, modifier and passive lines); where the data has no Chinese name (gem tags, gem effect lines), "
              "keep the English term rather than translating it.")


def describe(text: str) -> str:
    for old, new in _DESCRIBE:
        text = text.replace(old, new)
    return text


def install(server=None) -> None:
    """Put the Simplified Chinese wording in place (POBG_ZH=cn only); with an MCP server, also its
    instructions and the tool and prompt descriptions."""
    if not zh_cn.active():
        return
    from src.tools import atlas, build_tools, build_workflow, campaign, currency, search_string

    build_tools.TEXT[zh_cn.SLOT] = BUILD_TOOLS
    campaign.INTERLUDE_WORDS = CAMPAIGN["INTERLUDE_WORDS"]
    words = CAMPAIGN["REWARD_WORDS"]
    campaign.REWARD_TAGS = tuple((pattern, (en, words.get(zh, zh))) for pattern, (en, zh) in campaign.REWARD_TAGS)
    campaign.PENALTY_NOT_IN_DATA[zh_cn.SLOT] = CAMPAIGN["PENALTY_NOT_IN_DATA"]
    campaign.NOT_IN_DATA[zh_cn.SLOT] = CAMPAIGN["NOT_IN_DATA"]
    campaign.LIMIT_NOTES[zh_cn.SLOT] = CAMPAIGN["LIMIT_NOTES"]
    campaign.MAP_NOTES[zh_cn.SLOT] = CAMPAIGN["MAP_NOTES"]
    atlas.NOT_IN_DATA[zh_cn.SLOT] = ATLAS["NOT_IN_DATA"]
    atlas.TIER_NAME[zh_cn.SLOT] = ATLAS["TIER_NAME"]
    atlas.TIER_WORDS = ATLAS["TIER_WORDS"]
    search_string.NOT_CHECKED[zh_cn.SLOT] = SEARCH_STRING["NOTES"]
    search_string.NOT_CHECKED["en"] = [describe(line) for line in search_string.NOT_CHECKED["en"]]
    for kind, line in SEARCH_STRING["HOW_TO_USE"].items():
        search_string.HOW_TO_USE[kind][zh_cn.SLOT] = line
    currency.CATEGORY_WORDS.update(CURRENCY["CATEGORY_WORDS"])
    currency.NOT_IN_DATA[zh_cn.SLOT] = CURRENCY["NOT_IN_DATA"]
    currency.ESSENCE_NOTE[zh_cn.SLOT] = CURRENCY["ESSENCE_NOTE"]
    for code in (zh_cn.SLOT, *zh_cn.LANG_ALIASES):    # build_guide looks the name up by the code as given
        build_workflow.LANGUAGE_NAMES[code] = "Simplified Chinese (简体中文)"
    for name in ("BUILD_WORKFLOW", "SERVER_INSTRUCTIONS"):
        setattr(build_workflow, name, describe(getattr(build_workflow, name)) + TERMS_RULE)
    if server is not None:
        _describe_server(server)
        server._lowlevel_server.instructions = (server._lowlevel_server.instructions or "") + TERMS_RULE


def _describe_server(server) -> None:
    low = server._lowlevel_server
    if low.instructions:
        low.instructions = describe(low.instructions)
    for tool in server._tool_manager.list_tools():
        tool.description = describe(tool.description or "")
    for prompt in server._prompt_manager.list_prompts():
        prompt.description = describe(prompt.description or "")
