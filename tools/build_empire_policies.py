"""Generate the independent, stackable empire policy cards."""
from pathlib import Path

from bonus_layout import control
from build_military_gui import text_box
from console_theme import panel
from moon_dashboard import window

ROOT = Path(__file__).resolve().parents[1]
P = "auto_qol_policy"
MAX_LEVEL = 10

# Each entry supplies the native modifier, label, display units per level and
# whether those units are percentage points. The preview uses the same data.
POLICIES = {
    "science": ("科研强国", (
        ("all_technology_research_speed", "科研速度", 10, True),
        ("science_ship_survey_speed", "科研船调查速度", 25, True),
        ("ship_anomaly_research_speed_mult", "异常现象研究速度", 25, True),
    )),
    "industry": ("工业帝国", (
        ("planet_jobs_alloys_produces_mult", "岗位合金产出", 10, True),
        ("planet_jobs_consumer_goods_produces_mult", "岗位消费品产出", 10, True),
        ("planet_building_build_speed_mult", "星球建筑建造速度", 15, True),
    )),
    "expansion": ("快速扩张", (
        ("country_base_influence_produces_add", "每月影响力", 1, False),
        ("country_starbase_capacity_add", "恒星基地数量上限", 2, False),
        ("planet_colony_development_speed_mult", "殖民地发展速度", 25, True),
    )),
    "population": ("人口繁荣", (
        ("logistic_growth_mult", "人口自然增长速度", 10, True),
        ("planet_pop_assembly_mult", "人口组装速度", 10, True),
        ("pop_environment_tolerance", "宜居度", 5, True),
    )),
}


def block(name, lines):
    return name+" = {\n "+"\n ".join(lines)+"\n}\n"


def action(name, tooltip, body, visible="", allowed=""):
    # Only the player country can be modified. No button opens another window.
    guard = "is_ai = no "+visible
    return f'''{name} = {{
 potential = {{ from = {{ {guard} }} }}
 allow = {{ from = {{ {guard} {allowed} }} }}
 effect = {{
  custom_tooltip = "{tooltip}"
  hidden_effect = {{ from = {{ {body} }} }}
 }}
}}
'''


def generate():
    loc = {
        P+"_open": "帝国政策", P+"_brand": "星政中枢",
        P+"_hint": "卡片显示所选强度的加成。多项政策可同时启用，调整已启用的政策会立即生效。",
        P+"_status": f"已启用  [From.{P}_count] / {len(POLICIES)}",
        P+"_scope": "政策独立保存。切换增益预设或清零分类，都不会改变这里的设置。",
        P+"_bonus": "帝国增益", P+"_home": "返回首页", P+"_close": "关闭",
        P+"_enable": "启用政策", P+"_disable": "已启用 · 停用",
        P+"_on_tt": "按当前强度启用。效果持续到手动停用，可与其他政策和单项增益叠加。",
        P+"_off_tt": "仅移除这项政策的加成，保留强度设置。",
        P+"_plus": "+", P+"_minus": "−",
        P+"_level_tt": f"强度范围为 1～{MAX_LEVEL}。每提高一级，增加一份基础加成。未启用时仅调整预览。",
    }
    content = text_box("brand", P+"_brand", 70, 33, 132, 34, "malgun_goth_24")
    content += text_box("policy_title", P+"_open", 228, 18, 700, 34, "malgun_goth_24")
    content += text_box("hint", P+"_hint", 228, 51, 752, 26)
    content += control("enabled_count", P+"_status", 24, 102, 172, 42, "clear", False, True)
    content += text_box("scope_note", P+"_scope", 30, 166, 160, 118)
    static, scripts, buttons, opening = [], [], [], []
    count = [f"set_variable = {{ which = {P}_count value = 0 }}"]
    for index, (key, (title, bonuses)) in enumerate(POLICIES.items()):
        base = P+"_"+key
        level, modifier = base+"_level", base+"_modifier"
        active = "has_modifier = "+modifier
        inactive = "NOT = { "+active+" }"
        loc[base] = title
        loc[modifier] = "帝国政策 · "+title
        loc[modifier+"_desc"] = "在星政中枢的帝国政策面板中调整强度或停用。"
        loc[level] = f"强度  [From.{level}] / {MAX_LEVEL}"
        x, y = 228+(index%2)*384, 88+(index//2)*252
        content += panel("card_"+key, x, y, 368, 236, "moon_card")
        content += text_box("title_"+key, base, x+18, y+16, 184, 32, "malgun_goth_24")
        content += control(base+"_on", P+"_enable", x+204, y+12, 146, 36, "button")
        content += control(base+"_off", P+"_disable", x+204, y+12, 146, 36, "accent")
        values, modifiers = [], []
        for i, (native, label, amount, percent) in enumerate(bonuses):
            field = f"{base}_value_{i}"
            loc[field+"_label"] = label
            loc[field] = f"§W+[From.{field}]{'%' if percent else ''}§!"
            content += text_box(field+"_label", field+"_label", x+18, y+64+i*33, 220, 25)
            content += control(field, field, x+238, y+58+i*33, 112, 30, "clear", False)
            modifiers.append(f"{native} = {amount/100 if percent else amount}")
            values.extend([f"set_variable = {{ which = {field} value = {level} }}",
                           f"multiply_variable = {{ which = {field} value = {amount} }}"])
        static.append(block(modifier, modifiers))
        scripts.append(block(base+"_preview", values))
        scripts.append(block(base+"_apply", [
            f"remove_modifier = {modifier}",
            f"add_modifier = {{ modifier = {modifier} days = -1 multiplier = {level} }}",
        ]))
        # The actual modifier is the only enabled state. Opening a save never
        # enables a policy, and changing a level replaces only its own effect.
        opening += [f"if = {{ limit = {{ NOT = {{ is_variable_set = {level} }} }} set_variable = {{ which = {level} value = 1 }} }}",
                    f"{base}_preview = yes"]
        count.append(f"if = {{ limit = {{ {active} }} change_variable = {{ which = {P}_count value = 1 }} }}")
        buttons.append(action(base+"_on", P+"_on_tt", f"{base}_apply = yes {P}_recount = yes", inactive))
        buttons.append(action(base+"_off", P+"_off_tt", f"remove_modifier = {modifier} {P}_recount = yes", active))
        content += control(level, level, x+94, y+176, 180, 42, "clear", False)
        for suffix, offset, command, limit in (
            ("minus", 18, "subtract_variable", "> 1"),
            ("plus", 282, "change_variable", f"< {MAX_LEVEL}"),
        ):
            name = base+"_"+suffix
            content += control(name, P+"_"+suffix, x+offset, y+176, 68, 42, "button", large=True)
            guard = f"check_variable = {{ which = {level} value {limit} }}"
            body = f"""if = {{
    limit = {{ {guard} }}
    {command} = {{ which = {level} value = 1 }}
    {base}_preview = yes
    if = {{ limit = {{ {active} }} {base}_apply = yes }}
   }}"""
            buttons.append(action(name, P+"_level_tt", body, allowed=guard))
    scripts.append(block(P+"_recount", count))
    scripts.append(block(P+"_prepare", opening+[P+"_recount = yes"]))
    events = f'''namespace = {P}
country_event = {{
 id = {P}.1
 diplomatic = yes
 custom_gui = "{P}_window"
 custom_gui_option = "{P}_option"
 title = "{P}_open"
 desc = "{P}_hint"
 is_triggered_only = yes
 trigger = {{ is_ai = no }}
 immediate = {{ {P}_prepare = yes }}
 option = {{ name = "{P}_bonus" hidden_effect = {{ country_event = {{ id = auto_qol_military.1 }} }} }}
 option = {{ name = "{P}_home" hidden_effect = {{ country_event = {{ id = auto_qol_menu.1 }} }} }}
 option = {{ name = "{P}_close" default_hide_option = yes }}
}}
'''
    return {
        f"interface/{P}.gui": window(P, policies=True).replace("@CONTENT@", content),
        f"events/{P}_events.txt": events,
        f"common/button_effects/{P}_buttons.txt": "\n".join(buttons),
        f"common/scripted_effects/{P}_effects.txt": "\n".join(scripts),
        f"common/static_modifiers/{P}_modifiers.txt": "\n".join(static),
        f"localisation/simp_chinese/{P}_l_simp_chinese.yml": "l_simp_chinese:\n"+"".join(
            f' {k}:0 "{v}"\n' for k,v in loc.items()),
    }


def build(root=ROOT):
    for relative, text in generate().items():
        path = Path(root)/relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8-sig" if path.suffix==".yml" else "utf-8")


if __name__ == "__main__":
    build()
