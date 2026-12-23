"""Generate the military/construction event GUI. No game installation required.

Uses the native diplomatic-event widget names and effectButtonType contract.
Buttons always execute in From (the player country), never the selected object.
"""
from pathlib import Path
from console_theme import chrome
from bonus_layout import control, pages, CATEGORIES, management_effects, select, selected
from bonus_catalog import EXTRA, extended

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "auto_qol_military"
# 2026-11-07: user confirmed corrected window opens in 4.5.3 with a screenshot.
# Close/reopen persistence and other UI scales still need explicit verification.
GUI_ACCEPTED = True
ROWS = (
    ("navy_cap", "舰队容量", (500, 1000, 2500, 5000, 10000, 50000), ""),
    ("cmd_limit", "舰队指挥上限", (50, 100, 200, 500, 1000, 5000), ""),
    ("starbase_module_speed", "恒星基地建设速度", (50, 100, 200, 500, 1000, 2000), "%"),
    ("defense_platform_speed", "防御平台建造速度", (50, 100, 200, 500, 1000, 2000), "%"),
    ("army_recruit_speed", "陆军招募速度", (50, 100, 200, 500, 1000, 2000), "%"),
    ("ship_build_speed", "舰船建造速度", (50, 100, 200, 500, 1000, 2000), "%"),
    ("planet_construction", "星球与方舟额外施工队列", (1, 2, 5, 10), ""),
    ("planet_build_speed", "星球建设与开发速度", (50, 100, 200, 500, 1000, 2000), "%"),
    ("terraform_speed", "环境改造速度", (50, 100, 200, 500, 1000, 2000), "%"),
    ("planet_jobs_speed", "星球岗位产出", (10, 25, 50, 100, 200, 1000), "%"),
    ("automated_ratio", "岗位自动化额外比例", (1, 5, 10, 25, 50, 100), "%"),
    ("automated_output", "自动化岗位产出（效率）", (10, 25, 50, 100, 200, 1000), "%"),
    ("mega_build_speed", "巨构建造速度", (50, 100, 200, 500, 1000, 2000), "%"),
    ("mega_construction", "巨构额外同时施工数", (1, 2, 5, 10), ""),
    ("mega_production", "巨构资源产出", (10, 25, 50, 100, 200, 1000), "%"),
    ("constructor_speed", "工程船施工速度", (50, 100, 200, 500, 1000, 2000), "%"),
)

ROWS += tuple((key, spec.title, spec.steps, spec.unit) for key, spec in EXTRA.items())

# Native diplomatic event binding requires these named controls, even when unused.
# Keep unused controls outside the window; never override a vanilla GUI definition.
SHELL = '''guiTypes = {
 containerWindowType = {
  name = "auto_qol_military_option"
  size = { width = 290 height = 30 }
  buttonType = {
   name = "option_button"
   quadTextureSprite = "GFX_button_light"
   position = { x = 0 y = 0 }
   size = { x = 290 y = 28 }
   font = "cg_16b"
   text = "OPTION_TEXT"
  }
  overlappingElementsBoxType = { name = "trigger_icons" position = { x = -10000 y = -10000 } size = { x = 0 y = 0 } }
  overlappingElementsBoxType = { name = "effect_icons" position = { x = -10000 y = -10000 } size = { x = 0 y = 0 } }
 }
 containerWindowType = {
  name = "auto_qol_military_window"
  orientation = center
  origo = center
  moveable = yes
  size = { width = 1030 height = 720 }
  background = { name = "background" quadTextureSprite = "GFX_tile_large_bg" }
  buttonType = {
   name = "close"
   quadTextureSprite = "GFX_main_close_button"
   orientation = upper_right
   position = { x = -57 y = 14 }
   shortcut = "ESCAPE"
   clicksound = "back_click"
  }
  buttonType = { name = "focus_button" spriteType = "GFX_fleetview_focus" position = { x = -10000 y = -10000 } }
  buttonType = { name = "tts_button" spriteType = "GFX_button_tts_start" position = { x = -10000 y = -10000 } }
  instantTextBoxType = { name = "heading" font = "malgun_goth_24" position = { x = -10000 y = -10000 } }
  buttonType = { name = "alien_message_background" spriteType = "GFX_tiles_dark_area_cut_8" position = { x = -10000 y = -10000 } }
  # Native event code resets this text box's scroll position on opening.
  # Its scrollbar must exist even while the text box is offscreen.
  instantTextBoxType = {
   name = "alien_message"
   font = "cg_16b"
   position = { x = -10000 y = -10000 }
   maxWidth = 465
   maxHeight = 220
   format = left
   scrollbarType = "standardtext_slider"
  }
  buttonType = { name = "confirm_button" quadTextureSprite = "GFX_standard_button_142_34_button" position = { x = -10000 y = -10000 } }
  containerWindowType = {
   name = "portrait_background"
   position = { x = -10000 y = -10000 }
   iconType = { name = "event_picture" spriteType = "GFX_diplomacy_portrait_frame" }
   iconType = { name = "portrait" spriteType = "GFX_portrait_character" }
  }
  containerWindowType = {
   name = "portrait"
   position = { x = -10000 y = -10000 }
   iconType = { name = "portrait" spriteType = "GFX_portrait_gamesetup_mask" }
   iconType = { name = "black_frame" spriteType = "GFX_diplomacy_portrait_shadow_frame" }
   iconType = { name = "stripes_1" spriteType = "GFX_diplomacy_stripes_2" }
   iconType = { name = "city_frame" spriteType = "GFX_diplomacy_portrait_frame" }
  }
  iconType = { name = "empire_info_bg" spriteType = "GFX_diplomacy_dark_fade_bg" position = { x = -10000 y = -10000 } }
  instantTextBoxType = { name = "empire_name" font = "malgun_goth_24" position = { x = -10000 y = -10000 } }
  instantTextBoxType = { name = "empire_government_type" font = "cg_16b" position = { x = -10000 y = -10000 } }
  instantTextBoxType = { name = "empire_personality_type" font = "cg_16b" position = { x = -10000 y = -10000 } }
  overlappingElementsBoxType = { name = "empire_ethics_icons" position = { x = -10000 y = -10000 } }
  buttonType = { name = "empire_flag" quadTextureSprite = "GFX_empire_flag_128" position = { x = -10000 y = -10000 } }
  containerWindowType = {
   name = "leader_details"
   position = { x = -10000 y = -10000 }
   containerWindowType = { name = "leader_traits_box" }
   instantTextBoxType = { name = "empire_traits_label" font = "cg_16b" }
   instantTextBoxType = { name = "leader_traits_label" font = "cg_16b" }
   overlappingElementsBoxType = { name = "leader_traits" }
   instantTextBoxType = { name = "leader_name" font = "cg_16b" }
   instantTextBoxType = { name = "leader_species" font = "cg_16b" }
  }
  containerWindowType = {
   name = "opinion_window"
   position = { x = -10000 y = -10000 }
   background = { name = "opinion_bg" spriteType = "GFX_tiled_window_transparent" }
   iconType = { name = "their_opinion_icon" spriteType = "GFX_diplomacy_opinion" }
   instantTextBoxType = { name = "their_opinion" font = "cg_16b" }
  }
  containerWindowType = {
   name = "EVENT_DIPLO"
   position = { x = 0 y = 0 }
   instantTextBoxType = { name = "action_title" font = "malgun_goth_24" position = { x = -10000 y = -10000 } }
   instantTextBoxType = { name = "action_desc" font = "malgun_goth_24" position = { x = -10000 y = -10000 } }
   listBoxType = {
    name = "option_list"
    position = { x = 700 y = 630 }
    size = { x = 300 y = 70 }
    spacing = 2
    scrollbarType = "standardlistbox_slider"
    backGround = ""
    borderSize = { x = 0 y = 0 }
   }
  }
@CONTENT@
 }
}
'''


NATIVE_SHELL = SHELL
SHELL = chrome(NATIVE_SHELL)


def text_box(name, key, x, y, width, height=24, font="cg_16b"):
    return f'''  instantTextBoxType = {{
   name = "{name}"
   text = "{key}"
   font = "{font}"
   position = {{ x = {x} y = {y} }}
   maxWidth = {width}
   maxHeight = {height}
   alwaysTransparent = yes
  }}\n'''


def button(name, key, x, y, width=84, effect=None):
    # effectButton text resolves From variables, as in the installed numeric-panel UI.
    binding = f'   effect = "{effect}"\n' if effect else ''
    return f'''  effectButtonType = {{
   name = "{name}"
   buttonText = "{key}"
   buttonFont = "cg_16b"
   format = center
   position = {{ x = {x} y = {y} }}
   size = {{ x = {width} y = 25 }}
   quadTextureSprite = "GFX_button_light"
{binding}  }}\n'''


def generate():
    loc = {
        PREFIX + "_desc": "查看并调整中枢提供的额外加成。",
        PREFIX + "_open": "帝国增益" if GUI_ACCEPTED else "军事与建设（旧版菜单）",
        PREFIX + "_note": "点击「每次」切换幅度。减至零为止，清零只移除本项中枢加成。",
        PREFIX + "_footer": "星球开发涵盖施工、清障和殖民地发展。环境改造速度单独调节。巨构加成保留科技及独立数量限制。\\n不占通用施工名额的巨构不受名额加成影响；重置只移除本工具本项加成。",
        PREFIX + "_military_footer": "§Y已内置上限扩展：舰队容量 1000 万；单舰队指挥上限 100000。最终以实际加载的 Mod 为准。§!\\n本页“额外”为工具加成，超过上限后实际数值可能不再增加；重置仅移除本项加成。",
        PREFIX + "_automated_ratio_tt": "为允许自动化的原版岗位增加自动化比例，按百分点累加；工具额外比例限定 0～100。保留建筑等其他来源；实际自动劳力受岗位规则、现有岗位数与自动化滑条限制。自动化仍有能源维护费，重置只移除本工具的比例加成，不影响效率。",
        PREFIX + "_automated_output_tt": "增加原版自动劳动力效率，提高已有自动化岗位的产出；不授予自动化岗位或自动化覆盖率。与已有自动化效率加成叠加，实际变化以岗位明细为准；重置只移除本工具的加成。",
        PREFIX + "_planet_construction_tt": "每个殖民地增加相同数量的并行施工名额。原版方舟造船和区划建设共用队列，调整这里即可。不会解锁舰种或绕过模块要求。",
        PREFIX + "_constructor_speed_tt": "统一提高工程船新建哨站、开采站、研究站和观测站的施工速度。不提高工程船航速或工程船自身的生产速度；巨构使用本页独立的巨构建造速度。重置只移除本项加成。",
        PREFIX + "_terraform_speed_tt": "调整本国使用原版环境改造进度的工程，包括恒星环境改造。费用、可选目标和所需科技保持不变。",
        PREFIX + "_planet_footer": "自动化比例与效率独立调节；自动化仍消耗能源，并受岗位规则及滑条限制。\\n重置只移除本工具本项加成；星球开发涵盖施工、清障和殖民地发展。环境改造速度单独调节。",
        PREFIX + "_mega_production_tt": "增加巨构经济类别的资源产出，可与奇观拓展的通用产出修正叠加；不提高舰容等非资源效果，也不改变事件直接发放的资源。重置只移除本工具的产出加成。",
        PREFIX + "_reset": "清零", PREFIX + "_cancel": "返回",
        PREFIX + "_add": "+", PREFIX + "_sub": "−",
        PREFIX + "_choose_tt": "选择每次增减的幅度。各项单独记忆，选档不会改变当前加成。",
    }
    content = dict.fromkeys(CATEGORIES, "")
    items, init, opening = [], [], []
    counting = [" set_variable = { which = qol_ui_active_count value = 0 }"]
    effects = ["# Generated by tools/build_military_gui.py; scope is always the player country.\n"]

    def add_effect(name, body, tooltip, condition, *, adjust=False):
        guard = "from = { is_ai = no " + condition + " }"
        prepare = "    auto_qol_military_prepare = yes\n" if adjust else ""
        if not body:
            effects.append(f'{name} = {{\n potential = {{ {guard} }}\n allow = {{ {guard} }}\n effect = {{ custom_tooltip = "{tooltip}" }}\n}}\n')
            return
        effects.append(f"""{name} = {{
 potential = {{ {guard} }}
 allow = {{ {guard} }}
 effect = {{
  custom_tooltip = "{tooltip}"
  hidden_effect = {{
   from = {{
{prepare}    {body}
   }}
  }}
 }}
}}
""")

    loc[PREFIX+"_blank"]=" "
    for page in CATEGORIES:
        active=selected(page)
        label=PREFIX+"_to_"+page
        add_effect(PREFIX+"_select_"+page,select(page)+" "+PREFIX+"_open_controls = yes",label,"NOT = { "+active+" }")
        add_effect(PREFIX+"_selected_"+page,"",label,active)
        add_effect(PREFIX+"_heading_"+page,"",label,active)

    for index, (key, title, steps, unit) in enumerate(ROWS):
        page = "military" if index < 6 else "mega" if key.startswith("mega_") or key == "constructor_speed" else "planet"
        spec = EXTRA.get(key)
        if spec:
            page = spec.page
        cap = spec.cap if spec else (100 if key == "automated_ratio" else 0)
        minimum = spec.minimum if spec else 0
        slot = sum(item[3] == page for item in items)
        # Four rows fit in the existing window. The step picker temporarily
        # takes the value line as well as the adjustment buttons on these cards.
        compact = page == "nomad"
        height, pitch, button_y, button_h, pick_y = (116,124,72,36,46) if compact else (156,166,96,42,77)
        if slot >= (8 if compact else 6):
            raise ValueError(f"Too many cards on {page}")
        items.append((key, title, unit, page))
        x, y = 228 + (slot % 2)*384, 88 + (slot // 2)*pitch
        base = PREFIX + "_" + key
        variable, step, picker = "qol_custom_"+key, "qol_ui_step_"+key, "qol_ui_picker_"+key
        apply = "auto_qol_reapply_" + key + " = yes"
        tooltip = base + "_tt"
        footer = "_footer" if page == "mega" else "_"+page+"_footer"
        detail = spec.tip if spec else loc[PREFIX+footer]
        limit = f"本项中枢加成最多为 {cap}{unit}。其他来源和游戏自身限制仍然生效。" if cap else ""
        note = loc[PREFIX+"_note"]
        if minimum < 0:
            note = f"点击「每次」切换幅度。可减至 {minimum}{unit}，清零移除本项中枢修正。"
            if spec.reduction:
                note += "减免为负时会增加对应费用。"
        loc[tooltip] = "\\n".join(filter(None, (title, note, detail, limit, loc.get(tooltip))))
        loc[PREFIX+"_label_"+key] = title + ("  ±" if minimum < 0 else "")
        sign = "" if minimum < 0 else "+"
        loc[PREFIX+"_value_"+key] = f"§W{sign}[From.{variable}]{unit}§!"
        loc[base+"_step"] = f"每次  [From.{step}]{unit}"
        init.append(f" if = {{ limit = {{ NOT = {{ is_variable_set = {variable} }} }} set_variable = {{ which = {variable} value = 0 }} }}")
        if key in ("migration","envoys"):
            init.append(f" if = {{ limit = {{ check_variable = {{ which = {variable} value > {cap} }} }} {apply} }}")
        opening.append(f" if = {{ limit = {{ NOT = {{ is_variable_set = {step} }} }} set_variable = {{ which = {step} value = {steps[0]} }} }}")
        opening.append(f" set_variable = {{ which = {picker} value = 0 }}")
        counting.append(f" set_variable = {{ which = qol_ui_rank_{key} value = 0 }}")
        active = f"NOT = {{ check_variable = {{ which = {variable} value = 0 }} }}" if minimum < 0 else f"check_variable = {{ which = {variable} value > 0 }}"
        counting.append(f" if = {{ limit = {{ {active} }} change_variable = {{ which = qol_ui_active_count value = 1 }} set_variable = {{ which = qol_ui_rank_{key} value = qol_ui_active_count }} }}")
        normal = selected(page)+" "+f"check_variable = {{ which = {picker} value = 0 }}"
        choosing = selected(page)+" "+f"check_variable = {{ which = {picker} value = 1 }}"
        close = f"set_variable = {{ which = {picker} value = 0 }}"
        choose_tt = PREFIX+"_choose_tt"
        display=base+"_display"
        add_effect(display,"",tooltip,selected(page))
        card = control("setting_"+key,PREFIX+"_blank",x,y,368,height,"card",display)
        card += control("label_"+key,PREFIX+"_label_"+key,x+16,y+10,252,26,"clear",display).replace("format = center","format = left")
        value_effect = display
        if compact:
            value_effect = base+"_current"
            add_effect(value_effect,"",tooltip,normal)
        card += control("value_"+key,PREFIX+"_value_"+key,x+16,y+(37 if compact else 39),336,34,"clear",value_effect,True)
        card += control(base+"_reset", PREFIX+"_reset", x+280, y+9, 72, 28, "quiet")
        add_effect(base+"_reset", f"set_variable = {{ which = {variable} value = 0 }}\n    {apply}", tooltip, normal, adjust=True)
        card += control(base+"_cancel", PREFIX+"_cancel", x+280, y+9, 72, 28, "quiet")
        add_effect(base+"_cancel", close, choose_tt, choosing)
        card += control(base+"_step", base+"_step", x+92, y+button_y, 184, button_h, "button")
        add_effect(base+"_step", f"set_variable = {{ which = {picker} value = 1 }}", choose_tt, normal)
        cols = len(steps)//2
        width = (336-8*(cols-1))//cols
        for col, amount in enumerate(steps):
            name = f"{base}_pick_{amount}"
            loc[name] = f"{amount}{unit}"
            card += control(name, name, x+16+(col%cols)*(width+8), y+pick_y+(col//cols)*34, width, 29, "button")
            add_effect(name, f"set_variable = {{ which = {step} value = {amount} }}\n    {close}", choose_tt, choosing)
        # One pair per card reads its saved step, keeping the shared window small.
        for op, offset, style in (("add", 288, "accent"), ("sub", 16, "button")):
            name = f"{base}_{op}"
            card += control(name, PREFIX+"_"+op, x+offset, y+button_y, 64, button_h, style, large=True)
            command = "change_variable" if op == "add" else "subtract_variable"
            body = f"{command} = {{ which = {variable} value = {step} }}\n"
            if op == "sub" or cap:
                comparison, bound = ("<", minimum) if op == "sub" else (">", cap)
                body += f"    if = {{ limit = {{ check_variable = {{ which = {variable} value {comparison} {bound} }} }} set_variable = {{ which = {variable} value = {bound} }} }}\n"
            add_effect(name, body+"    "+apply, tooltip, normal, adjust=True)
        content[page] += card

    prepare = "# Generated by tools/build_military_gui.py\nauto_qol_military_prepare = {\n auto_qol_prepare_terraform_speed = yes\n auto_qol_migrate_terraform_presets = yes\n" + "\n".join(init)
    prepare += "\n auto_qol_prepare_starbase_construction = yes\n auto_qol_reapply_mega_production = yes\n auto_qol_reapply_automated_output = yes\n auto_qol_reapply_automated_ratio = yes\n auto_qol_reapply_constructor_speed = yes\n auto_qol_reapply_planet_build_speed = yes\n}\n"
    prepare += "auto_qol_military_open_controls = {\n" + "\n".join(opening) + "\n}\n"
    prepare += "auto_qol_military_count_active = {\n" + "\n".join(counting) + "\n}\n"
    extra_files, reapply, monthly = extended(loc)
    prepare += reapply + management_effects(items)
    combined, events = pages(NATIVE_SHELL, text_box, loc, content, items, GUI_ACCEPTED)
    return {
        **extra_files,
        "interface/auto_qol_military.gui": combined,
        "common/button_effects/auto_qol_military_buttons.txt": "\n".join(effects),
        "common/scripted_effects/auto_qol_military_gui_effects.txt": prepare,
        "events/auto_qol_military_gui_events.txt": events + monthly,
        "localisation/simp_chinese/auto_qol_military_gui_l_simp_chinese.yml": "l_simp_chinese:\n" + "".join(f' {key}:0 "{value}"\n' for key, value in loc.items()),
    }


if __name__ == "__main__":
    for relative, content in generate().items():
        path = ROOT / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8-sig" if path.suffix == ".yml" else "utf-8")
    print(f"Generated {len(ROWS)} bonus cards, summary and presets.")
