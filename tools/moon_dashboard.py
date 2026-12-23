"""Shared 1008 x 596 native windows for the home and management pages."""
from bonus_layout import option_template
from build_military_gui import NATIVE_SHELL
from console_theme import panel

LIST_Y = 124
LIST_HEIGHT = 456
FOOTER_Y = 538


def window(prefix, *, home=False, district=False, leader=False, policies=False):
    # Retain the native diplomatic bindings (including both required scrollbars).
    marker = ' containerWindowType = {\n  name = "auto_qol_military_window"'
    gui = NATIVE_SHELL[NATIVE_SHELL.index(marker):]
    gui = gui.replace("auto_qol_military_window", prefix+"_window")
    gui = gui.replace("width = 1030 height = 720", "width = 1008 height = 596")
    gui = gui.replace("GFX_tile_large_bg", "GFX_auto_qol_moon_base")
    gui = gui.replace("GFX_main_close_button", "GFX_auto_qol_moon_close")
    gui = gui.replace("x = -57 y = 14", "x = -56 y = 16")
    gui = gui.replace("spacing = 2", "spacing = 0")
    if home or policies:
        art = '  iconType = { name = "orbit" spriteType = "GFX_auto_qol_moon_rail" position = { x = 12 y = 12 } }\n'
        if policies:
            origin, extent = (24, 426), (176, 152)
            option = option_template(prefix+"_option", 0, 0, 172, 40, "quiet", 50)
        else:
            art += panel("construction", 228, 76, 368, 456, "moon_card")
            art += panel("governance", 612, 76, 368, 456, "moon_card")
            origin, extent = (24, 88), (964, 484)
            option = option_template(prefix+"_option", 204, 0, 368, 44, "button", 48)
    else:
        art = '  iconType = { name = "emblem" spriteType = "GFX_auto_qol_moon_emblem" position = { x = 16 y = 12 } }\n'
        art += panel("console_context", 16, 72, 324, 442, "moon_context")
        art += panel("console_workspace", 352, 72, 640, 442, "moon_card")
        gui = gui.replace("x = -10000 y = -10000 }\n   maxWidth = 465\n   maxHeight = 220",
                          "x = 34 y = 94 }\n   maxWidth = 282\n   maxHeight = " + ("220" if leader else "394"))
        gui = gui.replace('name = "action_title" font = "malgun_goth_24" position = { x = -10000 y = -10000 }',
                          'name = "action_title" font = "malgun_goth_24" position = { x = 370 y = 80 } maxWidth = 596 maxHeight = 28')
        if district:
            origin, extent = (370, LIST_Y), (608, 382)
            option = option_template(prefix+"_option", 0, 0, 602, 48, "button", 60)
        else:
            # The list covers the footer too. Variable-length body options flow
            # below its fixed anchors, with room for all twelve rows.
            origin, extent = (20, LIST_Y), (968, LIST_HEIGHT)
            stride = 54 if leader else 32
            option = option_template(prefix+"_option", 350, 0, 602, stride-4, "button", stride)
    gui = gui.replace("x = 700 y = 630", "x = %d y = %d" % origin)
    gui = gui.replace("x = 300 y = 70", "x = %d y = %d" % extent)
    # Insert all decorative surfaces behind the text, list and hit targets.
    close = '  buttonType = {\n   name = "close"'
    gui = gui.replace(close, art+close)
    return "guiTypes = {\n"+option+gui

