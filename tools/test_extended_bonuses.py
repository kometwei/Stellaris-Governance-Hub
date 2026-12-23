"""Run the generated bonus actions against a small country/starbase model."""
import unittest

from bonus_catalog import EXTRA, STATIC, PULSE
from bonus_layout import CATEGORIES, PAGE_SIZE, PAGES, stem
from build_military_gui import ROWS
from test_construction_speed import Runtime, parse
from test_military_gui import field, read

P = "auto_qol_military"


def definitions(path):
    return {k:v for k, _, v in parse(read(path))}


class Country(Runtime):
    def __init__(self, scripts, static):
        super().__init__("", static)
        self.scripts = scripts
        self.bases = [True, False, True]
        self.local = [{}, {}, {}]
        self.base = None
        self.colonies = []
        self.carrier = None

    def number(self, value):
        return super().number(value.removeprefix("prev.").removeprefix("owner."))

    def condition(self, rows):
        for k, _, v in rows:
            if k == "always" and v == "no":
                return False
            if k == "has_starbase_module" and (v != "shipyard" or not self.bases[self.base]):
                return False
            if k == "OR" and not any(self.condition([r]) for r in v):
                return False
            if k in ("carrier","owner") and not self.condition(v):
                return False
            if k in ("is_scope_type","is_arkship_ship","is_planet_class","uses_district_set") and self.carrier.get(k)!=v:
                return False
            if k=="exists" and not self.carrier.get(v):
                return False
            if k == "prev" and not self.condition(v):
                return False
        return super().condition(rows)

    def run(self, rows):
        for k, op, v in rows:
            if k in self.scripts:
                self.run(self.scripts[k])
            elif k == "every_owned_colony":
                for colony in self.colonies:
                    self.carrier=colony
                    if self.condition(field(v,"limit")):
                        self.run(field(v,"carrier"))
                self.carrier=None
            elif k == "starbase":
                country=self.modifiers
                self.modifiers=self.carrier["mods"]
                self.run(v)
                self.modifiers=country
            elif k == "every_owned_starbase":
                country = self.modifiers
                for i, mods in enumerate(self.local):
                    self.base, self.modifiers = i, mods
                    self.run(v)
                self.base, self.modifiers = None, country
            else:
                super().run([(k, op, v)])


class ExtendedBonusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scripts = definitions("common/scripted_effects/auto_qol_fleet_scripted_effects.txt")
        cls.scripts.update(definitions("common/scripted_effects/auto_qol_military_gui_effects.txt"))
        cls.static = "\n".join(read(f) for f in (STATIC, "common/static_modifiers/auto_qol_static_modifiers.txt",
                                                "common/static_modifiers/auto_qol_automation_ratio_modifiers.txt"))
        cls.buttons = definitions("common/button_effects/auto_qol_military_buttons.txt")
        rows = parse(read("events/auto_qol_military_gui_events.txt"))
        cls.events = {field(v,"id"):v for k,_,v in rows if k=="country_event"}
        assert len(cls.events) == sum(k=="country_event" for k,_,_ in rows)

    def setUp(self):
        self.c = Country(self.scripts, self.static)
        self.run_script(P+"_prepare")
        self.run_script(P+"_open_controls")

    def run_script(self, name):
        self.c.run(self.scripts[name])

    def click(self, key, suffix):
        page=EXTRA[key].page
        if self.c.variables.get("qol_ui_category")!=CATEGORIES[page][0]:
            switch=self.buttons[P+"_select_"+page]
            self.c.run(field(field(field(switch,"effect"),"hidden_effect"),"from"))
        if suffix.startswith(("add_","sub_")):
            suffix,amount=suffix.split("_")
            self.assertEqual(self.c.variables["qol_ui_step_"+key],int(amount))
        action = self.buttons[f"{P}_{key}_{suffix}"]
        self.assertTrue(self.c.condition(field(field(action, "potential"), "from")))
        self.assertEqual(field(action,"potential"), field(action,"allow"))
        self.c.run(field(field(field(action,"effect"),"hidden_effect"),"from"))

    def options(self, number):
        event = self.events[f"{P}.{number}"]
        self.c.run(field(event, "immediate"))
        return [v for k,_,v in event if k=="option" and all(self.c.condition(c) for t,_,c in v if t=="trigger")]

    def test_native_routes_and_visible_hit_regions(self):
        gui = field(parse(read("interface/auto_qol_military.gui")), "guiTypes")
        types = {field(v,"name"):v for _,_,v in gui}
        self.assertEqual(len(types),len(gui))
        for key, *_ in ROWS:
            self.c.variables["qol_custom_"+key] = 1
        for slot in (1,3):
            self.run_script(P+"_save_"+str(slot))
        for event_id, event in self.events.items():
            if not any(k=="custom_gui" for k,_,_ in event):
                continue
            window = types[field(event,"custom_gui")]
            self.assertIn(field(event,"custom_gui_option"), types)
            native = next(v for k,_,v in window if k=="containerWindowType" and field(v,"name")=="EVENT_DIPLO")
            listing = field(native,"listBoxType")
            width,height = (int(v) for _,_,v in field(listing,"size"))
            boxes, cursor = [],0
            for opt in self.options(int(event_id.split(".")[1])):
                row = types[field(opt,"custom_gui")]
                button = field(row,"buttonType")
                x,y = (int(v) for _,_,v in field(button,"position"))
                y += cursor
                w,h = (int(v) for _,_,v in field(button,"size"))
                self.assertTrue(0 <= x < x+w <= width and 0 <= y < y+h <= height,event_id)
                for a,b,c,d in boxes:
                    self.assertFalse(x<a+c and a<x+w and y<b+d and b<y+h,event_id)
                boxes.append((x,y,w,h))
                cursor += int(field(field(row,"size"),"height"))
            self.assertLessEqual(cursor,height)
        for page,(number,_) in PAGES.items():
            self.assertEqual(field(self.events[f"{P}.{number}"],"custom_gui"),(P if page in CATEGORIES else stem(page))+"_window")

    def test_scroll_container_stays_alive_and_selection_is_exclusive(self):
        types=field(parse(read("interface/auto_qol_military.gui")),"guiTypes")
        def named(rows,name):
            return next(v for _,_,v in rows if isinstance(v,list) and ("name","=",name) in v)
        def pair(rows,key):
            return tuple(int(v) for _,_,v in field(rows,key))
        window=named(types,P+"_window")
        scroll=named(window,"category_scroll")
        self.assertEqual(field(scroll,"verticalScrollbar"),"right_vertical_slider")
        self.assertEqual(pair(scroll,"position"),(24,184))
        width,height=pair(scroll,"size")
        rows=named(scroll,"category_rows")
        inner_width,inner_height=pair(rows,"size")
        self.assertGreater(inner_height,height)
        self.assertGreaterEqual(width-inner_width,18)
        self.options(1)
        for index,(key,(number,_)) in enumerate(CATEGORIES.items()):
            normal=named(rows,P+"_select_"+key)
            active=named(rows,P+"_selected_"+key)
            self.assertEqual(pair(normal,"position"),pair(active,"position"))
            x,y=pair(active,"position")
            w,h=pair(active,"size")
            self.assertEqual(y,index*40)
            self.assertTrue(0<=x<x+w<=inner_width and y+h<=min(y+40,inner_height))
            if index:
                switch=self.buttons[field(normal,"effect")]
                self.assertTrue(self.c.condition(field(field(switch,"potential"),"from")))
                self.c.run(field(field(field(switch,"effect"),"hidden_effect"),"from"))
            self.assertEqual(self.c.events,[],"Changing category must not recreate the event")
            self.assertEqual(self.c.variables["qol_ui_category"],number)
            visible=[field(v,"name") for k,_,v in rows if k=="effectButtonType" and
                     self.c.condition(field(field(self.buttons[field(v,"effect")],"potential"),"from"))]
            self.assertEqual(len(visible),len(CATEGORIES))
            self.assertEqual([v for v in visible if "_selected_" in v],[P+"_selected_"+key])

    def test_clear_and_resume_route_using_current_category_at_click_time(self):
        for entry,label,offset in ((1,"clear_page",30),(5,"resume",0),(10,"resume",0)):
            nav=next(o for o in self.options(entry) if field(o,"name")==P+"_"+label)
            branches=field(nav,"hidden_effect")
            for number,_ in CATEGORIES.values():
                self.c.variables["qol_ui_category"]=number
                matches=[v for k,_,v in branches if k in ("if","else_if") and self.c.condition(field(v,"limit"))]
                self.assertEqual(len(matches),1)
                self.assertEqual(field(field(matches[0],"country_event"),"id"),f"{P}.{number+offset}")

    def test_registered_game_modifiers_when_local_documentation_is_available(self):
        from pathlib import Path
        docs = Path.home()/"Documents/Paradox Interactive/Stellaris/logs/script_documentation/modifiers.log"
        if not docs.exists():
            self.skipTest("No local Stellaris modifier documentation")
        names = {line[2:].split(",",1)[0] for line in docs.read_text(encoding="utf-8-sig",errors="replace").splitlines() if line.startswith("- ")}
        for spec in EXTRA.values():
            self.assertFalse(set(spec.modifiers.split())-names)

    def test_all_categories_and_every_step(self):
        self.assertEqual(sum(spec.page=="nomad" for spec in EXTRA.values()),8)
        for key, spec in EXTRA.items():
            for step in spec.steps:
                with self.subTest(key=key, step=step):
                    self.click(key, "step")
                    self.click(key, f"pick_{step}")
                    self.click(key, f"add_{step}")
                    self.click(key, f"add_{step}")
                    amount = min(2*step, spec.cap) if spec.cap else 2*step
                    var = "qol_custom_"+key
                    self.assertEqual(self.c.variables[var], amount)
                    mods = self.c.local[0] if key=="shipyard_slots" else self.c.modifiers
                    self.assertEqual(mods[var+"_modifier"], {m:float(spec.factor)*amount for m in spec.modifiers.split()})
                    self.click(key, f"sub_{step}")
                    self.assertEqual(self.c.variables[var], max(spec.minimum,amount-step))
                    self.click(key, "reset")
                    self.assertNotIn(var+"_modifier", mods)
        self.assertIn("unrelated", self.c.modifiers)

    def test_signed_cards_cross_zero_clamp_and_remove_both_modifiers(self):
        for key,spec in EXTRA.items():
            if spec.minimum >= 0:
                continue
            with self.subTest(key=key):
                var="qol_custom_"+key
                positive,negative=var+"_modifier",var+"_negative_modifier"
                amount=max(spec.steps)
                self.click(key,"step")
                self.click(key,f"pick_{amount}")
                for _ in range(1+abs(spec.minimum)//amount):
                    self.click(key,f"sub_{amount}")
                self.assertEqual(self.c.variables[var],spec.minimum)
                self.assertNotIn(positive,self.c.modifiers)
                self.assertEqual(self.c.modifiers[negative],
                                 {m:float(spec.factor)*spec.minimum for m in spec.modifiers.split()})
                for _ in range(1+abs(spec.minimum)//amount):
                    self.click(key,f"add_{amount}")
                self.assertIn(positive,self.c.modifiers)
                self.assertNotIn(negative,self.c.modifiers)
                self.click(key,"reset")
                self.assertNotIn(positive,self.c.modifiers)
                self.assertNotIn(negative,self.c.modifiers)

    def test_release_keeps_implicit_negative_modifier_names(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from build_release_profiles import collect_localisation_references
        with TemporaryDirectory() as folder:
            keys=collect_localisation_references(Path(folder))
        for key,spec in EXTRA.items():
            if spec.minimum < 0:
                name="qol_custom_"+key+"_negative_modifier"
                self.assertTrue({name,name+"_desc"} <= keys)

    def test_signed_preset_summary_and_category_reset(self):
        self.click("refugees","sub_10")
        self.click("relations","sub_10")
        self.run_script(P+"_save_1")
        self.assertEqual(self.c.variables["qol_preset_1_count"],2)
        self.run_script(P+"_clear_mobility")
        self.assertNotIn("qol_custom_refugees_negative_modifier",self.c.modifiers)
        self.assertIn("qol_custom_relations_negative_modifier",self.c.modifiers)
        self.run_script(P+"_load_1")
        rows=[field(v,"name") for v in self.options(5) if field(v,"custom_gui")==P+"_summary_row"]
        self.assertCountEqual(rows,[P+"_summary_refugees",P+"_summary_relations"])
        self.assertEqual(self.c.modifiers["qol_custom_refugees_negative_modifier"],{"refugee_attraction":-0.1})
        loc=read("localisation/simp_chinese/auto_qol_military_gui_l_simp_chinese.yml")
        self.assertNotIn("+[Root.qol_custom_refugees]",loc)
        self.assertNotIn("+[From.qol_custom_relations]",loc)

    def test_old_envoy_values_are_limited_on_open_and_preset_load(self):
        c=self.c
        c.variables.update(qol_custom_envoys=90,qol_custom_migration=1700)
        c.run(field(self.events[P+".99"],"immediate"))
        self.assertEqual(c.modifiers["qol_custom_envoys_modifier"],{"envoys_add":50})
        self.assertEqual(c.variables["qol_custom_migration"],1000)
        self.run_script(P+"_save_1")
        c.variables["qol_preset_1_envoys"]=80
        self.run_script(P+"_load_1")
        self.assertEqual(c.variables["qol_custom_envoys"],50)
        self.assertIn("unrelated",c.modifiers)

    def test_ark_upgrade_is_local_signed_and_tracks_new_hulls(self):
        c=self.c
        def carrier(kind="ship",pc="pc_ark",base=True):
            return dict(is_scope_type=kind,is_planet_class=pc,colony=True,starbase=base,mods={})
        ark=carrier()
        others=[carrier("planet"),carrier(pc="unknown"),carrier(base=False)]
        c.colonies=[ark,*others]
        self.click("ark_upgrade","add_1")
        self.assertEqual(ark["mods"],{"qol_ark_hull_discount":{"starbase_upgrade_cost_mult":-0.01}})
        self.assertEqual(c.modifiers["qol_custom_ark_upgrade_modifier"],{"starbase_arkship_upgrades_cost_mult":-0.01})
        self.run_script(P+"_save_1")
        self.click("ark_upgrade","sub_1")
        self.click("ark_upgrade","sub_1")
        new=carrier()
        c.colonies.append(new)
        self.assertIn(P+".100",read(PULSE))
        c.run(field(self.events[P+".100"],"immediate"))
        for item in (ark,new):
            self.assertEqual(item["mods"],{"qol_ark_hull_surcharge":{"starbase_upgrade_cost_mult":0.01}})
        self.assertFalse(any(item["mods"] for item in others))
        self.assertFalse(any(c.local))
        self.run_script(P+"_load_1")
        self.assertIn("qol_ark_hull_discount",new["mods"])
        self.run_script(P+"_clear_nomad")
        self.assertFalse(any(item["mods"] for item in c.colonies))
        self.assertNotIn("qol_custom_ark_upgrade_modifier",c.modifiers)

    def test_old_presets_and_nomad_release_names(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from build_release_profiles import collect_localisation_references
        with TemporaryDirectory() as folder:
            keys=collect_localisation_references(Path(folder))
        for key in ("qol_ark_hull_discount","qol_ark_hull_surcharge"):
            self.assertTrue({key,key+"_desc"} <= keys)
        c=self.c
        c.variables["qol_preset_2_count"]=1
        c.variables["qol_preset_2_research"]=50
        self.click("logistics_limit","add_1")
        self.click("ark_harvest","sub_10")
        self.run_script(P+"_load_2")
        self.assertEqual(c.variables["qol_custom_research"],50)
        for key,spec in EXTRA.items():
            if spec.page=="nomad":
                self.assertEqual(c.variables["qol_custom_"+key],0)
        self.assertNotIn("qol_custom_ark_harvest_negative_modifier",c.modifiers)

    def test_pre_split_presets_inherit_once_and_round_trip_independently(self):
        c = self.c
        for slot, old, count in ((1, 200, 2), (2, 0, 1), (3, 500, 2)):
            c.variables[f"qol_preset_{slot}_planet_build_speed"] = old
            c.variables[f"qol_preset_{slot}_count"] = count
        c.variables["qol_preset_3_terraform_speed"] = 0  # already split
        for _ in range(2):
            self.run_script(P+"_prepare")
        for slot, expected, count in ((1,200,3),(2,0,1),(3,0,2)):
            self.assertEqual(c.variables[f"qol_preset_{slot}_terraform_speed"],expected)
            self.assertEqual(c.variables[f"qol_preset_{slot}_count"],count)
        self.run_script(P+"_load_1")
        self.assertEqual(c.modifiers["qol_custom_terraform_speed_modifier"],{"terraform_speed_mult":2})
        c.variables["qol_custom_terraform_speed"] = 75
        self.run_script("auto_qol_reapply_terraform_speed")
        self.run_script(P+"_save_1")
        self.run_script(P+"_clear_planet")
        self.run_script(P+"_load_1")
        self.assertEqual(c.variables["qol_custom_planet_build_speed"],200)
        self.assertEqual(c.modifiers["qol_custom_terraform_speed_modifier"],{"terraform_speed_mult":.75})

    def test_shipyards_refresh_only_eligible_bases(self):
        self.assertIn(P+".90", read(PULSE))
        event = self.events[P+".90"]
        self.assertFalse(self.c.condition(field(event, "trigger")))
        self.click("shipyard_slots","add_1")
        self.assertTrue(self.c.condition(field(event, "trigger")))
        self.assertEqual(list(map(bool,self.c.local)), [True,False,True])
        self.c.bases[:] = [False,True,True]
        self.c.run(field(event,"immediate"))
        self.assertEqual(list(map(bool,self.c.local)), [False,True,True])
        self.click("shipyard_slots","reset")
        self.assertFalse(any(self.c.local))

    def test_ranked_summary_has_no_gaps_or_duplicate_rows(self):
        keys = [r[0] for r in ROWS]
        for n in (0,1,12,13,24,25,36,37,40,60,61,70,72,73,len(keys)):
            selected = set((keys[::2]+keys[1::2])[:n])
            for key in keys:
                self.c.variables["qol_custom_"+key] = int(key in selected)
            shown = []
            for i, number in enumerate((5,11,12,13,14,15,16)):
                opts = self.options(number)
                self.assertEqual(self.c.variables["qol_ui_active_count"], n)
                rows = [field(v,"name") for v in opts if field(v,"custom_gui")==P+"_summary_row"]
                if n==0 and i==0:
                    self.assertEqual(rows,[P+"_empty"])
                else:
                    shown.extend(rows)
                self.assertLessEqual(len(rows),PAGE_SIZE)
                for direction, enabled in (("prev", i>0), ("next", n>(i+1)*PAGE_SIZE)):
                    btn = next(v for v in opts if field(v,"custom_gui")==P+"_"+direction)
                    self.assertEqual(self.c.condition(field(btn,"allow")),enabled)
            self.assertEqual(shown,[P+"_summary_"+k for k in keys if k in selected])

    def test_slots_are_independent_and_category_reset_is_scoped(self):
        c = self.c
        c.variables["qol_custom_research"] = 75
        c.variables["qol_custom_navy_cap"] = 500
        c.variables["qol_custom_shipyard_slots"] = 3
        c.variables["qol_ui_step_research"] = 50
        self.run_script(P+"_save_1")
        self.assertEqual(c.variables["qol_preset_1_count"],3)
        self.run_script(P+"_clear_science")
        self.assertEqual(c.variables["qol_custom_research"],0)
        self.assertEqual(c.variables["qol_custom_navy_cap"],500)
        self.run_script(P+"_save_2")
        self.run_script(P+"_clear_military")
        self.run_script(P+"_clear_bases")
        self.run_script(P+"_save_3")
        self.assertEqual(c.variables["qol_preset_3_count"],0)
        self.run_script(P+"_load_1")
        self.assertEqual(c.modifiers["qol_custom_research_modifier"],{"all_technology_research_speed":0.75})
        self.assertTrue(c.local[0])
        self.run_script(P+"_load_2")
        self.assertNotIn("qol_custom_research_modifier",c.modifiers)
        self.assertEqual(c.variables["qol_custom_navy_cap"],500)
        self.run_script(P+"_load_3")
        self.assertFalse(any(c.local))
        self.assertEqual(c.variables["qol_custom_navy_cap"],0)
        self.assertEqual(c.variables["qol_ui_step_research"],50)
        self.assertIn("unrelated",c.modifiers)

    def test_confirm_cancel_and_empty_slots(self):
        empty = self.options(10)
        self.assertEqual(sum(field(v,"name")==P+"_empty_slot" for v in empty),3)
        self.c.variables["qol_custom_survey"] = 50
        for i in range(1,4):
            self.c.run(field(self.options(40+i)[0],"hidden_effect"))
        self.assertFalse(any(field(v,"name")==P+"_empty_slot" for v in self.options(10)))
        for number, _ in CATEGORIES.values():
            yes,no,close = self.options(30+number)
            self.assertEqual(field(close,"default_hide_option"),"yes")
            self.c.run(field(no,"hidden_effect"))
            self.assertEqual(self.c.variables["qol_custom_survey"],50)
        self.c.run(field(self.options(36)[0],"hidden_effect"))
        self.assertEqual(self.c.variables["qol_custom_survey"],0)
        self.c.run(field(self.options(51)[0],"hidden_effect"))
        self.assertEqual(self.c.variables["qol_custom_survey"],50)


if __name__ == "__main__":
    unittest.main()
