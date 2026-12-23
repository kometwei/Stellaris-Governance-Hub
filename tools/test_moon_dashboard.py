"""Layout contracts for the shared native panels, independent of the renderer."""
import re
import unittest
from pathlib import Path

from test_construction_speed import parse
from test_military_gui import field

ROOT = Path(__file__).resolve().parents[1]


def named(rows, name):
    return next(v for _, _, v in rows if isinstance(v, list) and ("name", "=", name) in v)


def pair(rows, key):
    return tuple(int(n) for _, _, n in field(rows, key))


class MoonDashboardTests(unittest.TestCase):
    def test_all_windows_share_assets_close_and_native_scrollbars(self):
        sprites = set()
        count = 0
        for path in (ROOT / "interface").glob("auto_qol_*.gui"):
            gui = path.read_text(encoding="utf-8-sig")
            sprites.update(re.findall(r'"(GFX_auto_qol_moon_\w+)"', gui))
            self.assertNotIn('"GFX_button_light"', gui)
            for _, _, win in field(parse(gui), "guiTypes"):
                if not field(win, "name").endswith("_window"):
                    continue
                count += 1
                with self.subTest(window=field(win, "name")):
                    self.assertEqual(pair(win, "size"), (1008, 596))
                    self.assertEqual(field(field(win, "background"), "quadTextureSprite"), "GFX_auto_qol_moon_base")
                    close = named(win, "close")
                    self.assertEqual(field(close, "quadTextureSprite"), "GFX_auto_qol_moon_close")
                    self.assertEqual(field(close, "shortcut"), "ESCAPE")
                    self.assertEqual(pair(close, "position"), (-56, 16))
                    native = named(win, "EVENT_DIPLO")
                    listing = named(native, "option_list")
                    self.assertEqual(field(listing, "scrollbarType"), "standardlistbox_slider")
                    self.assertEqual(field(named(win, "alien_message"), "scrollbarType"), "standardtext_slider")
                    x, y = pair(listing, "position")
                    w, h = pair(listing, "size")
                    self.assertTrue(0 <= x < x+w <= 1008 and 0 <= y < y+h <= 596)
                    for i, (_, _, element) in enumerate(win):
                        if isinstance(element, list) and any(("name", "=", k) in element for k in
                                ("orbit", "emblem", "construction", "governance", "console_context", "console_workspace")):
                            self.assertLess(i, next(j for j, (_, _, v) in enumerate(win) if v is native))
        self.assertEqual(count, 18)
        gfx = (ROOT / "interface/auto_qol_moon.gfx").read_text(encoding="utf-8")
        self.assertEqual(sprites, set(re.findall(r'name = "(GFX_auto_qol_moon_\w+)"', gfx)))

    def test_longest_lists_leave_room_for_navigation_and_maintenance(self):
        for module in ("ascension_gui", "assimilation_gui", "megastructure", "starbase_clear", "council_manager"):
            with self.subTest(module=module):
                path = ROOT / f"interface/auto_qol_{module}.gui"
                types = field(parse(path.read_text(encoding="utf-8-sig")), "guiTypes")
                win = next(v for _, _, v in types if field(v, "name").endswith("_window"))
                row = next(v for _, _, v in types if field(v, "name").endswith("_option"))
                listing = named(named(win, "EVENT_DIPLO"), "option_list")
                x, y = pair(listing, "position")
                button = field(row, "buttonType")
                dx, dy = pair(button, "position")
                width, height = pair(button, "size")
                stride = pair(row, "size")[1]
                self.assertTrue(352 <= x+dx < x+dx+width <= 992)
                self.assertLessEqual(height, stride)
                rows = {"council_manager": 3}.get(module, 12)
                limit = 322 if module == "council_manager" else 514
                self.assertLessEqual(y + 4 + dy + (rows-1)*stride + height, limit)

