"""Scope and tier boundary checks; these do not run the Stellaris engine."""
from pathlib import Path
import unittest

from test_construction_speed import parse

ROOT = Path(__file__).resolve().parents[1]
EFFECT = "common/scripted_effects/auto_qol_planet_ascension_effects.txt"


def value(rows, key):
    return next(v for k, _, v in rows if k == key)


class PlanetAscensionTests(unittest.TestCase):
    def test_player_scope_and_tier_boundaries(self):
        rows = parse((ROOT / EFFECT).read_text(encoding="utf-8"))
        action = value(value(rows, "auto_qol_ascend_owned_colonies_to_10"), "if")
        self.assertEqual(value(action, "limit"), [("is_ai", "=", "no")])
        colonies = value(action, "every_owned_colony")
        self.assertEqual(value(colonies, "limit"), [("has_planetary_ascension_tier", "<", "10")])
        target = int(value(colonies, "set_planetary_ascension_tier"))
        self.assertEqual(target, 10)
        self.assertEqual({k for k, _, _ in colonies}, {"limit", "set_planetary_ascension_tier"})
        # Apply the parsed tier predicate and assignment to mixed-level colonies.
        def apply(tiers):
            threshold = int(value(value(colonies, "limit"), "has_planetary_ascension_tier"))
            return [target if tier < threshold else tier for tier in tiers]
        self.assertEqual(apply([0, 1, 9, 10, 15]), [10, 10, 10, 10, 15])
        self.assertEqual(apply(apply([0, 9, 15])), [10, 10, 15])
        self.assertEqual(apply([]), [])

    def test_active_public_build_contains_action_and_localisation(self):
        root = ROOT / "dist/stellaris_mod_enhancer_core"
        self.assertEqual((root / EFFECT).read_bytes(), (ROOT / EFFECT).read_bytes())
        menu = (root / "events/auto_qol_hub_gui_events.txt").read_text(encoding="utf-8")
        self.assertIn('name = "auto_qol_hub_planets"', menu)
        self.assertIn("id = auto_qol_manage.20", menu)
        events = {value(v,"id"):v for k,_,v in parse(
            (root/"events/auto_qol_manage_events.txt").read_text(encoding="utf-8")) if k=="country_event"}
        loc = (root/"localisation/simp_chinese/auto_qol_manage_l_simp_chinese.yml").read_bytes()
        self.assertTrue(loc.startswith(b"\xef\xbb\xbfl_simp_chinese:"))
        # Follow the current management menu through the tier-10 confirmation.
        for page,target in ((20,26),(26,22),(22,210),(210,None)):
            options=[v for k,_,v in events[f"auto_qol_manage.{page}"] if k=="option"]
            token=f"auto_qol_manage.{target}" if target else "aqp_ascend_10_run"
            option=next(v for v in options if token in str(v))
            self.assertIn(value(option,"name")+":0",loc.decode("utf-8-sig"))
        effects=parse((root/"common/scripted_effects/auto_qol_manage_effects.txt").read_text(encoding="utf-8"))
        run=value(value(value(effects,"aqp_ascend_10_run"),"every_owned_colony"),"if")
        self.assertIn(("has_planetary_ascension_tier","<","10"),value(run,"limit"))
        self.assertEqual(value(run,"set_planetary_ascension_tier"),"10")


if __name__ == "__main__":
    unittest.main()
