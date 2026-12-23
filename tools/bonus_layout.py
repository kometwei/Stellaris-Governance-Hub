"""Keep the category scroller alive. Only native options leave the window."""
from bonus_catalog import EXTRA

P = "auto_qol_military"

CATEGORIES = {"military": (1, "舰队与军务"), "planet": (3, "星球与经济"),
              "mega": (4, "巨构与工程"), "science": (6, "科研与探索"),
              "governance": (7, "帝国治理"), "bases": (8, "舰队与基地"),
              "population": (9, "人口与民生")}
MORE = {"diplomacy": (61, "外交与情报"), "commerce": (62, "贸易与经济"),
        "training": (63, "领袖培养"), "civic": (64, "星球治理"), "costs": (65, "建设与维护"),
        "mobility": (66, "迁移与难民"), "envoy": (67, "特使与关系"),
        "nomad": (68, "游牧与方舟")}
PRIMARY = dict(CATEGORIES)
CATEGORIES.update(MORE)
PAGES = {**CATEGORIES, "active": (5, "已生效"), "presets": (10, "增益预设")}
PAGE_SIZE = 12
SLOTS = (1, 2, 3)


def stem(page):
    return P if page == "military" else P + "_" + page


def control(name, label, x, y, w, h, style, effect=True, large=False):
    binding = f'   effect = "{effect if isinstance(effect,str) else name}"\n' if effect else ""
    return f'''  effectButtonType = {{
   name = "{name}"
   buttonText = "{label}"
   buttonFont = "{'malgun_goth_24' if large else 'cg_16b'}"
   format = center
   position = {{ x = {x} y = {y} }}
   size = {{ x = {w} y = {h} }}
   quadTextureSprite = "GFX_auto_qol_moon_{style}"
{binding}  }}
'''


def option_template(name, x, y, width, height, style, stride=1):
    return f''' containerWindowType = {{
  name = "{name}"
  size = {{ width = {max(172, x+width)} height = {stride} }}
  moveable = no
  buttonType = {{
   name = "option_button"
   quadTextureSprite = "GFX_auto_qol_moon_{style}"
   position = {{ x = {x} y = {y} }}
   size = {{ x = {width} y = {height} }}
   font = "cg_16b"
   text = "OPTION_TEXT"
  }}
  overlappingElementsBoxType = {{ name = "trigger_icons" position = {{ x = -10000 y = -10000 }} size = {{ x = 0 y = 0 }} }}
  overlappingElementsBoxType = {{ name = "effect_icons" position = {{ x = -10000 y = -10000 }} size = {{ x = 0 y = 0 }} }}
 }}
'''


CATEGORY = "qol_ui_category"


def selected(page):
    return f"check_variable = {{ which = {CATEGORY} value = {CATEGORIES[page][0]} }}"


def select(page):
    return f"set_variable = {{ which = {CATEGORY} value = {CATEGORIES[page][0]} }}"


def sidebar():
    # Fixed inner height keeps the scroll range stable when the highlight changes.
    rows = ""
    for i,page in enumerate(CATEGORIES):
        for state,style in (("select","quiet"),("selected","accent")):
            rows += control(f"{P}_{state}_{page}",P+"_to_"+page,0,i*40,148,35,style)
    return f"""  containerWindowType = {{
   name = "category_scroll"
   position = {{ x = 24 y = 184 }}
   size = {{ width = 172 height = 240 }}
   verticalScrollbar = "right_vertical_slider"
   smooth_scrolling = yes
   background = {{ name = "background" quadTextureSprite = "GFX_auto_qol_moon_clear" }}
   containerWindowType = {{
    name = "category_rows"
    position = {{ x = 0 y = 0 }}
    size = {{ width = 148 height = {40*len(CATEGORIES)} }}
{rows}   }}
  }}
"""


def current_route(offset=0):
    # Resolve when clicked. Native option triggers can be cached at event open.
    branches=[]
    for page,(number,_) in CATEGORIES.items():
        keyword="else_if" if branches else "if"
        branches.append(f"{keyword} = {{ limit = {{ {selected(page)} }} country_event = {{ id = {P}.{number+offset} }} }}")
    return "\n   ".join(branches+[f"else = {{ country_event = {{ id = {P}.1 }} }}"])


def fixed_nav(page):
    # The scroll container sits above the empty middle of the native list.
    category=page in CATEGORIES
    name=P if category else stem(page)
    links=[("to_active",P+".5",0),("to_presets",P+".10",40),
           ("clear_page" if category else "resume",None,344),
           ("back","auto_qol_menu.1",388),("close",None,432)]
    gui=nav=""
    for i,(key,target,y) in enumerate(links):
        template=f"{name}_nav_{i}"
        current=key=="to_"+page
        gui+=option_template(template,0,y-i,172,36,"accent" if current else "quiet")
        label=P+("_count" if current and page=="active" else "_"+key)
        if key in ("clear_page","resume"):
            action=current_route(30 if category else 0)
            nav+=f' option = {{ name = "{label}" custom_gui = "{template}" hidden_effect = {{ {action} }} }}\n'
        else:
            nav+=option(label,template,target)
    return gui,nav,len(links)


def management_effects(items):
    """Store only bonus values. Never snapshot the empire's combined modifiers."""
    blocks = []

    def effect(name, lines):
        blocks.append(name+" = {\n "+"\n ".join(lines)+"\n}\n")

    # Old presets stored one value for both speeds. Keep their active counts accurate.
    migrations = []
    for slot in SLOTS:
        prefix = f"qol_preset_{slot}"
        old, new = prefix+"_planet_build_speed", prefix+"_terraform_speed"
        migrations.append(f"if = {{ limit = {{ is_variable_set = {prefix}_count is_variable_set = {old} NOT = {{ is_variable_set = {new} }} }} "
                          f"set_variable = {{ which = {new} value = {old} }} "
                          f"if = {{ limit = {{ check_variable = {{ which = {new} value > 0 }} }} change_variable = {{ which = {prefix}_count value = 1 }} }} }}")
    effect("auto_qol_migrate_terraform_presets", migrations)
    for page in CATEGORIES:
        lines = []
        for key, _, _, group in items:
            if group == page:
                lines += [f"set_variable = {{ which = qol_custom_{key} value = 0 }}",
                          f"auto_qol_reapply_{key} = yes"]
        effect(P+"_clear_"+page, lines)
    for slot in SLOTS:
        prefix = f"qol_preset_{slot}"
        save = [P+"_count_active = yes",
                f"set_variable = {{ which = {prefix}_count value = qol_ui_active_count }}"]
        load = []
        for key, *_ in items:
            var, saved = "qol_custom_"+key, prefix+"_"+key
            save.append(f"set_variable = {{ which = {saved} value = {var} }}")
            load += [f"set_variable = {{ which = {var} value = 0 }}",
                     f"if = {{ limit = {{ is_variable_set = {saved} }} set_variable = {{ which = {var} value = {saved} }} }}",
                     f"auto_qol_reapply_{key} = yes"]
        effect(f"{P}_save_{slot}", save)
        effect(f"{P}_load_{slot}", [f"if = {{ limit = {{ is_variable_set = {prefix}_count }}", *load, "}"])
    return "\n".join(blocks)


def option(label, template, target=None, condition="", allow="", effect=""):
    lines = [f'  name = "{label}"', f'  custom_gui = "{template}"']
    if condition:
        lines.append("  trigger = { "+condition+" }")
    if allow:
        lines.append("  allow = { "+allow+" }")
    if target:
        action = (effect+" = yes " if effect else "")+"country_event = { id = "+target+" }"
        if effect and allow:
            action = "if = { limit = { "+allow+" } "+action+" }"
        lines.append("  hidden_effect = { "+action+" }")
    else:
        lines.append("  default_hide_option = yes")
    return " option = {\n"+"\n".join(lines)+"\n }\n"


def event(number, page, body, desc=None, init=""):
    name = P if page in CATEGORIES else stem(page)
    return f'''country_event = {{
 id = {P}.{number}
 diplomatic = yes
 custom_gui = "{name}_window"
 custom_gui_option = "{name}_option"
 title = "{name}_title"
 desc = "{desc or P+'_desc'}"
 is_triggered_only = yes
 trigger = {{ is_ai = no }}
 immediate = {{ {P}_prepare = yes {P}_open_controls = yes {init} }}
{body}}}
'''


def pages(shell, text_box, loc, content, items, accepted):
    loc.update({P+"_brand": "星政中枢", P+"_back": "返回首页", P+"_close": "关闭",
                P+"_hint": "仅显示本页单项加成，不含帝国政策。点击「每次」选择幅度。标有 ± 的项目可调为负值。",
                P+"_active_hint": "仅列出单项增益。点击进入对应分类。政策加成请在「帝国政策」查看。",
                P+"_presets_hint": "载入会替换全部单项增益。帝国政策和各项调节幅度保持不变。",
                P+"_resume": "返回增益分类", P+"_empty": "尚无生效中的加成，点击前往舰队与军务",
                P+"_count": "已生效  [Root.qol_ui_active_count]",
                P+"_clear_page": "清零本分类", P+"_confirm_title": "确认操作",
                P+"_cancel_action": "取消并返回", P+"_confirm_hint": "请核对本次操作的范围。",
                P+"_save": "保存当前配置", P+"_empty_slot": "尚未保存",
                P+"_confirm_apply": "确认执行"})
    gui = "guiTypes = {\n"
    events = "# Generated by tools/build_military_gui.py\nnamespace = auto_qol_military\n"
    start = shell.index(' containerWindowType = {\n  name = "auto_qol_military_window"')
    window = shell[start:shell.rfind("}")].replace("GFX_tile_large_bg", "GFX_auto_qol_moon_base")
    window = window.replace("width = 1030 height = 720", "width = 1008 height = 596")
    window = window.replace("GFX_main_close_button", "GFX_auto_qol_moon_close")
    window = window.replace("x = -57 y = 14", "x = -56 y = 16")
    marker = '  containerWindowType = {\n   name = "EVENT_DIPLO"'
    rail = '  iconType = { name = "orbit" spriteType = "GFX_auto_qol_moon_rail" position = { x = 12 y = 12 } }\n'
    window = window.replace(marker, rail+marker)
    window = window.replace("x = 700 y = 630", "x = 24 y = 96").replace("spacing = 2", "spacing = 0")
    for page, (_, title) in PAGES.items():
        loc[P+"_to_"+page] = loc[stem(page)+"_title"] = title

    confirmations = []
    for page,(number,_) in CATEGORIES.items():
        desc = P+"_clear_"+page+"_desc"
        loc[desc] = "清零「"+PAGES[page][1]+"」？\\n\\n仅移除本分类的中枢加成。其他分类、已保存的预设和外部修正不受影响。"
        confirmations.append((30+number,desc,number,P+"_clear_"+page,""))

    for page in ("military","active","presets","confirm"):
        name = stem(page)
        shared = page not in CATEGORIES
        hint = P+("_"+page if shared else "")+"_hint"
        header = text_box("brand", P+"_brand", 70, 33, 132, 34, "malgun_goth_24")
        if shared:
            header += text_box("panel_title", name+"_title", 228, 18, 700, 34, "malgun_goth_24")
        else:
            header += sidebar()
            for category in CATEGORIES:
                header += control("title_"+category,stem(category)+"_title",228,18,710,32,"clear",
                                  P+"_heading_"+category,True).replace("format = center","format = left")
        header += text_box("hint", hint, 228, 51, 734, 26)
        layout = window.replace("x = 300 y = 70", f"x = {964 if shared else 176} y = 480")
        if page == "confirm":
            layout = layout.replace("x = -10000 y = -10000 }\n   maxWidth = 465\n   maxHeight = 220",
                                    "x = 236 y = 142 }\n   maxWidth = 710\n   maxHeight = 236")
        if page == "presets":
            for i in SLOTS:
                loc[f"{P}_slot_{i}"] = f"预设 {i}"
                header += text_box(f"slot_{i}", f"{P}_slot_{i}", 232, 120+(i-1)*120, 160, 32, "malgun_goth_24")
        gui += option_template(name+"_option", 0, 0, 168, 40, "button", 44)
        gui += layout.replace(P+"_window", name+"_window").replace("@CONTENT@", header+("" if shared else "".join(content.values())))
        if page == "confirm":
            gui += option_template(P+"_yes", 212, 318, 354, 44, "accent")
            gui += option_template(P+"_no", 582, 317, 354, 44, "button")
            gui += option_template(P+"_exit", 0, 428, 172, 40, "quiet")
            continue

        number = PAGES[page][0]
        templates,nav,cursor = fixed_nav(page)
        gui += templates
        if not shared:
            for category,(entry,_) in CATEGORIES.items():
                events += event(2 if not accepted and entry==1 else entry,category,nav,init=select(category))
        elif page == "active":
            # Rank nonzero entries before filtering. Empty categories never
            # produce blank pages. Fixed anchors precede variable-height content.
            template = P+"_summary_row"
            gui += option_template(template, 204, 0, 754, 30, "button", 33)
            gui += option_template(P+"_prev", 204, 430-cursor, 366, 38, "quiet")
            gui += option_template(P+"_next", 592, 429-cursor, 366, 38, "quiet")
            ids = [5]+list(range(11, 11+(len(items)-1)//PAGE_SIZE))
            for idx, page_id in enumerate(ids):
                lo, hi = idx*PAGE_SIZE, (idx+1)*PAGE_SIZE
                prev, nxt = f"{P}_prev_{idx}", f"{P}_next_{idx}"
                loc[prev], loc[nxt] = f"上一页    ·    当前第 {idx+1} 页", "下一页"
                body = nav+option(prev, P+"_prev", f"{P}.{ids[max(0,idx-1)]}", allow="always = yes" if idx else "always = no")
                more = f"check_variable = {{ which = qol_ui_active_count value > {hi} }}"
                body += option(nxt, P+"_next", f"{P}.{ids[min(len(ids)-1,idx+1)]}", allow=more)
                for key, title, unit, category in items:
                    label = P+"_summary_"+key
                    sign = "" if key in EXTRA and EXTRA[key].minimum < 0 else "+"
                    loc[label] = f"{title}     §W{sign}[Root.qol_custom_{key}]{unit}§!"
                    rank = "qol_ui_rank_"+key
                    condition = f"check_variable = {{ which = {rank} value > {lo} }} check_variable = {{ which = {rank} value < {hi+1} }}"
                    body += option(label, template, f"{P}.{PAGES[category][0]}", condition)
                if not idx:
                    body += option(P+"_empty", template, P+".1", "check_variable = { which = qol_ui_active_count value = 0 }")
                events += event(page_id, page, body, init=P+"_count_active = yes")
        else:
            body = nav
            for slot in SLOTS:
                y = 16+(slot-1)*120-cursor
                save, load = f"{P}_save_{slot}", f"{P}_load_{slot}"
                gui += option_template(save, 380, y, 218, 44, "button")
                gui += option_template(load, 614, y-1, 338, 44, "accent")
                count = f"qol_preset_{slot}_count"
                exists = "is_variable_set = "+count
                sid, lid = 40+slot, 50+slot
                loc[load] = f"载入预设 {slot}    ·    [Root.{count}] 项生效"
                loc[save+"_desc"] = f"保存到预设 {slot}？\\n\\n将记录全部 {len(items)} 项中枢加成，包括零值。该位置原有的配置会被覆盖。\\n\\n帝国政策、星球决议、领袖开关和其他来源的加成不在预设内。"
                loc[load+"_desc"] = f"载入预设 {slot}？\\n\\n将替换全部 {len(items)} 项中枢加成。载入后有 [Root.{count}] 项生效，其余项目归零。\\n\\n旧预设未包含的新增项目也会归零。尚未保存的调整会丢失。帝国政策、星球决议、领袖开关和外部加成不变。"
                confirmations += [(sid, save+"_desc", number, save, ""), (lid, load+"_desc", number, load, exists)]
                body += option(P+"_save", save, f"{P}.{sid}")
                body += option(load, load, f"{P}.{lid}", exists)
                body += option(P+"_empty_slot", load, f"{P}.10", "NOT = { "+exists+" }", "always = no")
                cursor += 2
            events += event(number, page, body)
    for number, desc, back, effect, guard in confirmations:
        target = f"{P}.{back}"
        body = option(P+"_confirm_apply", P+"_yes", target, allow=guard, effect=effect)
        body += option(P+"_cancel_action", P+"_no", target)+option(P+"_close", P+"_exit")
        events += event(number, "confirm", body, desc)
    alias, target = (2, P+".1") if accepted else (1, "auto_qol_fleet_menu.1")
    fallback = f'''country_event = {{
 id = {P}.{alias}
 hide_window = yes
 is_triggered_only = yes
 trigger = {{ is_ai = no }}
 immediate = {{ country_event = {{ id = {target} }} }}
}}
'''
    if accepted:
        events += fallback
    else:
        events = events.replace("country_event = {", fallback+"country_event = {", 1)
    return gui+"}\n", events
