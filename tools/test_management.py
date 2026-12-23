"""Exercise the generated scripts independently of an installed game."""
import unittest
from build_management import generate, ROOT
from manage_resources import RESOURCES, SETTINGS
from test_construction_speed import Runtime, parse
from test_hub_gui import value, definitions


class Economy(Runtime):
    """Extend the existing script harness with resource exports and pulse guards."""
    def __init__(self, effects, static):
        super().__init__(effects, static)
        self.stock, self.cap = {}, {}

    def condition(self, rows):
        for k,op,v in rows:
            if k == "OR":
                if not any(self.condition([r]) for r in v):
                    return False
            elif k == "AND":
                if not self.condition(v):
                    return False
            elif k == "check_variable" and v[1][1] == ">=":
                if self.number(value(v,"which")) < self.number(value(v,"value")):
                    return False
            elif not super().condition([(k,op,v)]):
                return False
        return True

    def run(self, rows):
        for k,op,v in rows:
            if k.startswith("export_resource_"):
                table = self.cap if "maximum" in k else self.stock
                self.variables[value(v,"variable")] = table.get(value(v,"resource"),0)
            elif k == "add_resource":
                r = v[0][0]
                self.stock[r] = self.stock.get(r,0)+self.number(value(v,"mult"))*self.number(value(v,r))
            elif k == "remove_country_flag":
                self.flags.discard(v)
            elif k in self.effects:
                self.run(self.effects[k])
            else:
                super().run([(k,op,v)])


class ManagementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = generate()
        cls.script = cls.files["events/auto_qol_manage_events.txt"]
        cls.events = definitions(cls.script)
        cls.effects = {k:v for k,_,v in parse(cls.files["common/scripted_effects/auto_qol_manage_effects.txt"])}
        cls.static = cls.files["common/static_modifiers/auto_qol_manage_modifiers.txt"]

    def setUp(self):
        self.game = Economy(self.effects,self.static)

    def test_generated_files_current(self):
        for path,data in self.files.items():
            self.assertTrue((ROOT/path).read_text(encoding="utf-8-sig")==data,path)
            if path.endswith(".yml"):
                self.assertTrue((ROOT/path).read_bytes().startswith(b"\xef\xbb\xbf"))

    def test_all_pages_reachable_from_home_and_human_only(self):
        hub=(ROOT/"events/auto_qol_hub_gui_events.txt").read_text()
        def targets(rows):
            found=set()
            for key,_,val in rows:
                if isinstance(val,list):
                    found.update(targets(val))
                elif key=="id" and val.startswith("auto_qol_manage."):
                    found.add(val)
            return found
        pending=targets(parse(hub))
        self.assertEqual(pending,{f"auto_qol_manage.{i}" for i in (1,20,30,40,600)})
        visited={"auto_qol_manage.900","auto_qol_manage.901"}
        for old in ("auto_qol_manage.2","auto_qol_manage.3"):
            self.assertEqual(value(self.events[old],"hide_window"),"yes")
            self.assertEqual(targets(self.events[old])- {old},{"auto_qol_manage.1"})
            visited.add(old)
        while pending:
            key=pending.pop()
            visited.add(key)
            page=self.events[key]
            self.assertEqual(value(value(page,"trigger"),"is_ai"),"no")
            self.assertIn("auto_qol_manage_close",str(page))
            pending |= targets(page)-visited
        self.assertEqual(visited,set(self.events))

    def test_stock_floors_never_subtract_or_exceed_capacity(self):
        g=self.game
        g.run(self.effects["aqr_prepare"])
        for r in RESOURCES:
            g.variables["aqr_"+r+"_floor"]=100
        g.stock.update(energy=75,minerals=120,food=15,unity=32)
        g.cap.update(energy=90,minerals=150,food=10,unity=-1)
        g.run(self.effects["aqr_supply"])
        self.assertEqual([g.stock[k] for k in ("energy","minerals","food","unity","alloys")],[90,120,15,100,100])
        before=g.stock.copy()
        g.run(self.effects["aqr_supply"])
        self.assertEqual(g.stock,before)

    def test_presets_restore_zero_and_income_without_granting_stock(self):
        g=self.game
        g.run(self.effects["aqr_prepare"])
        self.assertTrue(set(SETTINGS)<=g.variables.keys())
        g.variables.update(aqr_energy_income=45,aqr_alloys_floor=300)
        g.run(self.effects["aqr_slot_1_save"])
        g.variables.update(aqr_energy_income=0,aqr_food_income=99,aqr_alloys_floor=0)
        g.run(self.effects["aqr_apply_all"])
        self.assertNotIn("aqr_has_floor",g.flags)
        g.run(self.effects["aqr_slot_1_load"])
        self.assertIn("aqr_has_floor",g.flags)
        self.assertEqual(g.modifiers["aqr_energy_monthly_modifier"],{"country_base_energy_produces_add":45})
        self.assertNotIn("aqr_food_monthly_modifier",g.modifiers)
        self.assertEqual(g.stock,{})

    def test_idle_paused_and_quarterly_pulses(self):
        g=self.game
        pulse=self.events["auto_qol_manage.900"]
        enabled=lambda: g.condition(value(pulse,"trigger"))
        self.assertFalse(enabled())
        g.run(self.effects["aqr_prepare"])
        g.variables.update(aqa_interval=3,aqr_energy_floor=125)
        g.run(self.effects["aqr_check_floors"])
        self.assertTrue(enabled())
        g.flags.add("aqa_paused")
        self.assertFalse(enabled())
        g.flags.remove("aqa_paused")
        for expected in (0,0,125):
            g.run(value(pulse,"immediate"))
            self.assertEqual(g.stock.get("energy",0),expected)
        self.assertEqual(g.variables["aqa_ticks"],0)

    def test_megastructure_automation_restores_office_selection_and_totals(self):
        g=self.game
        g.effects=dict(g.effects,auto_qol_mega_scan=parse("set_variable = { which = aqm_ready value = 3 } set_variable = { which = aqm_total_alloys value = 99 } remove_country_flag = aqm_execute"))
        g.variables.update(aqm_family=4,aqm_ready=1,aqm_total_alloys=17)
        g.run(g.effects["aqa_upgrade"])
        self.assertEqual([g.variables[k] for k in ("aqm_family","aqm_ready","aqm_total_alloys","aqa_last_mega")],[4,1,17,3])
        self.assertNotIn("aqm_execute",g.flags)

    def test_planet_preview_and_commit_share_filters(self):
        for key,rows in self.effects.items():
            if not key.endswith("_preview"):
                continue
            run=self.effects[key.replace("_preview","_run")]
            def limits(tree):
                for k,_,v in tree:
                    if k=="limit" and "is_variable_set" not in str(v):
                        yield v
                    elif isinstance(v,list):
                        yield from limits(v)
            self.assertEqual(list(limits(rows)),list(limits(run)))
            for guard in ("aqp_excluded","is_owned_by","is_occupied_flag"):
                self.assertIn(guard,str(rows))
        self.assertIn("auto_qol_district_expansion_total",str(self.effects["aqp_district_1_run"]))
        self.assertIn("is_capital",str(self.effects["aqp_terraform_ocean_run"]))

    def test_ark_expansion_is_separate_from_planet_batches(self):
        def carrier_guard(effect):
            carrier=value(value(effect,"every_owned_colony"),"carrier")
            return value(value(carrier,"if"),"limit")
        for n in (1,3,5,10,30):
            for suffix in ("preview","run"):
                ark=self.effects[f"aqp_ark_district_{n}_{suffix}"]
                planet=self.effects[f"aqp_district_{n}_{suffix}"]
                self.assertEqual(value(carrier_guard(planet),"is_scope_type"),"planet")
                self.assertEqual(value(carrier_guard(ark),"is_scope_type"),"ship")
                self.assertEqual(value(carrier_guard(ark),"exists"),"colony")
                kinds=value(carrier_guard(ark),"OR")
                self.assertEqual(value(kinds,"is_arkship_ship"),"yes")
                self.assertEqual(value(kinds,"is_planet_class"),"pc_ark")
                self.assertEqual(value(kinds,"uses_district_set"),"nomad")
                self.assertNotIn("ark_bonus",str(planet))
                self.assertNotIn("district_expansion_bonus",str(ark))
                self.assertEqual("district_expansion_ark_bonus" in str(ark),suffix=="run")
        for page in (20,701):
            event=str(self.events[f"auto_qol_manage.{page}"])
            self.assertIn("auto_qol_district_expansion.1",event)
            self.assertIn("auto_qol_district_expansion.3",event)
        for key in ("aqp_blockers_run","aqp_terraform_ocean_run"):
            self.assertEqual(value(carrier_guard(self.effects[key]),"is_scope_type"),"planet")

    def test_nomad_queue_shortcut_and_automatic_ascension(self):
        # The queue is shared. The shortcut must open the existing empire
        # control without applying a second modifier when selecting an Ark.
        self.assertIn("auto_qol_military.3",str(self.events["auto_qol_manage.20"]))
        self.assertNotIn("planet_building_capacity_add",str(self.effects["aqp_refresh_rows"]))
        for tier in range(1,11):
            key=f"aqp_ascend_{tier}_run"
            self.assertIn(key,str(self.effects["aqa_run"]))
            action=value(value(self.effects[key],"every_owned_colony"),"if")
            guard=value(action,"limit")
            self.assertNotIn("is_scope_type",str(guard))
            self.assertNotIn("is_colony",str(guard))
            self.assertIn("aqp_excluded",str(guard))
            self.assertEqual(value(guard,"is_occupied_flag"),"no")
            self.assertEqual(value(action,"set_planetary_ascension_tier"),str(tier))

    def test_leader_changes_recheck_ownership_and_require_confirmation(self):
        touched=0
        for page in self.events.values():
            for k,_,opt in page:
                if k!="option":
                    continue
                effect=str(opt)
                if not any("'"+name+"'" in effect for name in ("set_skill","set_age","set_immortal","add_trait","remove_trait")):
                    continue
                touched+=1
                self.assertIn("confirm_",value(opt,"name"))
                body=str(value(opt,"hidden_effect"))
                self.assertIn("is_owned_by",body)
                self.assertIn("is_pool_leader",body)
                self.assertIn("auto_qol_manage_cancel",str(page))
        self.assertEqual(touched,60)


if __name__=="__main__":
    unittest.main()

