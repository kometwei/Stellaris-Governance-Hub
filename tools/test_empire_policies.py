"""Exercise the generated policy controls, including coexistence with presets."""
import unittest
from pathlib import Path
from build_empire_policies import generate, P, POLICIES, MAX_LEVEL, ROOT
from test_extended_bonuses import Country, definitions
from test_military_gui import field, read, parse


class PolicyCountry(Country):
    def condition(self, rows):
        if any(k=="has_modifier" and v not in self.modifiers for k,_,v in rows):
            return False
        return super().condition(rows)

    def run(self, rows):
        for k,op,v in rows:
            if k=="multiply_variable":
                self.variables[field(v,"which")] *= self.number(field(v,"value"))
            else:
                super().run([(k,op,v)])


class PolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scripts = definitions(f"common/scripted_effects/{P}_effects.txt")
        for name in ("auto_qol_fleet_scripted_effects","auto_qol_military_gui_effects"):
            cls.scripts.update(definitions("common/scripted_effects/"+name+".txt"))
        cls.static = "\n".join(read(f"common/static_modifiers/{n}.txt") for n in (
            P+"_modifiers","auto_qol_static_modifiers","auto_qol_extended_bonuses",
            "auto_qol_automation_ratio_modifiers"))
        cls.buttons = definitions(f"common/button_effects/{P}_buttons.txt")

    def setUp(self):
        self.c = PolicyCountry(self.scripts,self.static)
        self.c.run(self.scripts[P+"_prepare"])

    def click(self, key, action, allowed=True):
        btn = self.buttons[f"{P}_{key}_{action}"]
        guard = field(field(btn,"allow"),"from")
        self.assertIn(("is_ai","=","no"),guard)
        self.assertEqual(self.c.condition(guard),allowed)
        if allowed:
            self.assertTrue(self.c.condition(field(field(btn,"potential"),"from")))
        # Check that even a stale click cannot exceed the limits.
        self.c.run(field(field(field(btn,"effect"),"hidden_effect"),"from"))
        self.assertEqual(self.c.events,[])

    def test_preview_caps_and_live_replacement(self):
        for key, (_, bonuses) in POLICIES.items():
            name = P+"_"+key
            level, mod = name+"_level",name+"_modifier"
            self.assertEqual(self.c.variables[level],1)
            self.click(key,"minus",False)
            self.click(key,"plus")
            self.assertNotIn(mod,self.c.modifiers)
            self.click(key,"on")
            for n in range(2,MAX_LEVEL+1):
                if n>2:
                    self.click(key,"plus")
                self.assertEqual(self.c.variables[level],n)
                for i,(native,_,amount,percent) in enumerate(bonuses):
                    self.assertEqual(self.c.variables[f"{name}_value_{i}"],amount*n)
                    self.assertAlmostEqual(self.c.modifiers[mod][native],amount*n/(100 if percent else 1))
            self.click(key,"plus",False)
            self.assertEqual(self.c.variables[level],MAX_LEVEL)
            self.click(key,"minus")
            self.click(key,"off")
            self.assertNotIn(mod,self.c.modifiers)
            self.c.run(self.scripts[P+"_prepare"])
            self.assertEqual(self.c.variables[level],MAX_LEVEL-1)
            self.assertNotIn(mod,self.c.modifiers)
        self.assertEqual(self.c.variables[P+"_count"],0)

    def test_stack_and_preset_isolation(self):
        c=self.c
        c.run(self.scripts["auto_qol_military_prepare"])
        c.run(self.scripts["auto_qol_military_save_1"])
        c.variables["qol_custom_research"]=75
        c.run(self.scripts["auto_qol_reapply_research"])
        for key in POLICIES:
            self.click(key,"on")
        self.assertEqual(c.variables[P+"_count"],4)
        self.click("science","off")
        self.assertEqual(c.modifiers["qol_custom_research_modifier"]["all_technology_research_speed"],.75)
        self.assertEqual(c.variables[P+"_count"],3)
        self.click("science","on")
        c.run(self.scripts["auto_qol_military_clear_science"])
        c.run(self.scripts["auto_qol_military_load_1"])
        c.run(self.scripts[P+"_prepare"])
        self.assertEqual(c.variables[P+"_count"],4)
        self.assertNotIn("qol_custom_research_modifier",c.modifiers)
        for key in POLICIES:
            self.assertIn(P+"_"+key+"_modifier",c.modifiers)
        self.assertIn("unrelated",c.modifiers)

    def test_generated_files_routes_and_native_fields(self):
        for path, text in generate().items():
            self.assertEqual(read(path),text)
        self.assertTrue((ROOT/f"localisation/simp_chinese/{P}_l_simp_chinese.yml").read_bytes().startswith(b"\xef\xbb\xbf"))
        self.assertIn("id = auto_qol_policy.1",read("events/auto_qol_hub_gui_events.txt"))
        event=field(parse(read(f"events/{P}_events.txt")),"country_event")
        self.assertEqual(field(event,"trigger"),[("is_ai","=","no")])
        self.assertIn("auto_qol_menu.1",repr(event))
        self.assertIn("auto_qol_military.1",repr(event))
        self.assertEqual(sum(k=="option" for k,_,_ in event),3)
        docs=Path.home()/"Documents/Paradox Interactive/Stellaris/logs/script_documentation/modifiers.log"
        if docs.exists():
            names=docs.read_text(encoding="utf-8-sig",errors="replace")
            for _,bonuses in POLICIES.values():
                for key,*_ in bonuses:
                    self.assertIn("- "+key+", Category:",names)

    def test_visible_card_targets_fit_in_both_states(self):
        types=field(parse(read(f"interface/{P}.gui")),"guiTypes")
        win=next(v for _,_,v in types if field(v,"name")==P+"_window")
        for enabled in (False,True):
            if enabled:
                for key in POLICIES:
                    self.click(key,"on")
            boxes=[]
            for k,_,btn in win:
                if k!="effectButtonType":
                    continue
                if any(a=="effect" for a,_,_ in btn):
                    effect=self.buttons[field(btn,"effect")]
                    if not self.c.condition(field(field(effect,"potential"),"from")):
                        continue
                x,y=(int(n) for _,_,n in field(btn,"position"))
                w,h=(int(n) for _,_,n in field(btn,"size"))
                self.assertTrue(0<=x<x+w<=1008 and 0<=y<y+h<=596)
                for a,b,c,d in boxes:
                    self.assertFalse(x<a+c and a<x+w and y<b+d and b<y+h)
                boxes.append((x,y,w,h))
            self.assertEqual(len(boxes),1+7*len(POLICIES))


if __name__=="__main__":
    unittest.main()
