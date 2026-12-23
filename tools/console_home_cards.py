"""Fixed dashboard cards use native option templates, as the existing footer does.

Conditional psionic states occupy the same card. One-pixel entries keep the
native list nonempty; accumulated height is subtracted from card coordinates.
Every click still consumes its event.
"""
from bonus_layout import option_template
from native_dashboard_footer import blocks, top_blocks, option_name

# Keep source option order for native list flow; group their display separately.
POSITIONS = ((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3), (1, 4), (0, 4))

SIDEBAR = (("resources","资源管理",1), ("automation","自动化助手",30), ("training","领袖培养",40),
           ("diplomacy","外交管理",600))

CARDS = (
    ("auto_qol_military_open", "舰队与军务 · 星球与经济 · 巨构与工程"),
    ("auto_qol_hub_megastructures", "预览费用，批量启动巨构的下一建设阶段"),
    ("auto_qol_hub_starbase_clear", "选择基地，按模块、建筑或全部进行清理"),
    ("auto_qol_council_gui_open", "招募池治理 · 内阁专注"),
    ("auto_qol_menu.assimilation", "选择来源物种，管理人口及领袖同化"),
    ("auto_qol_menu.ascension_slots", "调整目标槽位，按需补齐缺额"),
    ("auto_qol_hub_planets", "批量飞升、清障、区划扩容和环境改造"),
    ("auto_qol_menu.psionic_bundle_ready", "满足灵能传统条件后解锁科技组合"),
    ("auto_qol_policy_open", "组合科研、工业、扩张和人口政策。每项可单独启停和调节强度。"),
    ("auto_qol_menu.tradition_menu", "打开开发版传统批量解锁工具"),
)


def decorate_events(script):
    slots = {key: i for i, (key, _) in enumerate(CARDS)}
    slots.update({"auto_qol_menu.psionic_bundle_complete": 7,
                  "auto_qol_menu.psionic_bundle_locked": 7})
    for event in list(blocks(script, "country_event")):
        updated = event
        for option in top_blocks(event, "option"):
            key = option_name(option)
            if key == "auto_qol_hub_home":
                updated = updated.replace(option, "", 1)
            if key == "auto_qol_hub_close":
                updated = updated.replace(option, option.replace('"auto_qol_hub_nav2_1"', '"auto_qol_hub_close_button"'), 1)
            for i, (suffix, _, _) in enumerate(SIDEBAR):
                if key == "auto_qol_hub_"+suffix:
                    updated = updated.replace(option, option.replace("{", '{\n custom_gui = "auto_qol_hub_side_%d"' % i, 1), 1)
            if key in slots:
                tooltip = "" if "custom_tooltip" in option else f'\n custom_tooltip = "auto_qol_hub_summary_{slots[key]}"'
                updated = updated.replace(option, option[:option.index("{") + 1]
                    + f'\n custom_gui = "auto_qol_hub_card_{slots[key]}"'
                    + tooltip
                    + option[option.index("{") + 1:], 1)
        script = script.replace(event, updated, 1)
    return "\n".join(line.rstrip() for line in script.splitlines()) + "\n"


def decorate_gui(gui):
    # Close is the first native option. Each action consumes exactly one row,
    # including the mutually exclusive variants of the psionic action.
    templates = option_template("auto_qol_hub_close_button", 0, 526-88, 172, 40, "quiet")
    for i, _ in enumerate(SIDEBAR):
        templates += option_template(f"auto_qol_hub_side_{i}", 0, 250+50*i-88-(i+1), 172, 40, "button")
    for index, (column, row) in enumerate(POSITIONS):
        x = 248 + column*384 - 24
        y = 146 + row*74 - 88 - (index+1+len(SIDEBAR))
        templates += option_template(f"auto_qol_hub_card_{index}", x, y, 328, 56, "button")
    return gui[:gui.rfind("}")] + templates + "}\n"
