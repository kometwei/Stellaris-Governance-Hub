"""Run the generated bilateral pulse against several independent country scopes."""
import unittest
from build_management import generate
from test_construction_speed import Runtime, parse
from test_hub_gui import definitions, value


class Relations(Runtime):
    def __init__(self):
        super().__init__("", "")
        self.countries={k:{} for k in ("A","B","C","D")}
        self.types={"A":"default","B":"default","C":"default","D":"enclave"}
        self.contacts={"B","C"}
        self.root="A"
        self.current="A"
        self.variables=self.countries["A"]

    def number(self,v):
        if v.startswith("root."):
            return self.countries[self.root][v[5:]]
        return super().number(v)

    def condition(self,rows):
        for k,op,v in rows:
            if k=="OR":
                if not any(self.condition([r]) for r in v):
                    return False
            elif k=="AND":
                if not self.condition(v):
                    return False
            elif k in ("root","from"):
                old=self.current,self.variables
                self.current,self.variables=self.root,self.countries[self.root]
                passed=self.condition(v)
                self.current,self.variables=old
                if not passed:
                    return False
            elif k=="is_country_type":
                if self.types[self.current]!=v:
                    return False
            elif k=="has_communications":
                if self.current not in self.contacts:
                    return False
            elif k=="is_same_value":
                if self.current!=self.root:
                    return False
            elif not super().condition([(k,op,v)]):
                return False
        return True

    def run(self,rows):
        for k,op,v in rows:
            if k in ("every_country","every_relation"):
                old=self.current
                for name,state in self.countries.items():
                    self.current,self.variables=name,state
                    if self.condition(value(v,"limit")):
                        self.run([r for r in v if r[0]!="limit"])
                self.current,self.variables=old,self.countries[old]
            elif k=="remove_country_flag":
                self.flags.discard(v)
            elif k=="clear_variable":
                self.variables.pop(v,None)
            else:
                super().run([(k,op,v)])


class DiplomacyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files=generate()
        cls.effects={k:v for k,_,v in parse(files["common/scripted_effects/auto_qol_manage_effects.txt"])}
        cls.events=definitions(files["events/auto_qol_manage_events.txt"])
        cls.opinions=files["common/opinion_modifiers/auto_qol_diplomacy.txt"]
        cls.values=files["common/script_values/auto_qol_diplomacy.txt"]

    def setUp(self):
        self.g=Relations()
        self.g.variables.update(aqd_rate=-2,aqd_cap=5,aqd_flat=-10)

    def run_effect(self,name):
        # Resolve the country suffix as the engine would for this player.
        def resolve(rows):
            return [(k,op,resolve(v) if isinstance(v,list) else v.replace("@root","@"+self.g.root)) for k,op,v in rows]
        self.g.run(resolve(self.effects["aqd_"+name]))

    def test_contacts_accumulate_separately_reverse_pause_and_trim(self):
        g=self.g
        g.contacts={"B","D"}
        for _ in range(4):
            self.run_effect("month")
        self.assertEqual(g.countries["B"]["aqd_earned@A"],-5)
        self.assertEqual(g.countries["D"],{})
        self.assertEqual(g.countries["C"],{})
        g.contacts.add("C")
        g.variables["aqd_rate"]=3
        self.run_effect("month")
        self.assertEqual(g.countries["B"]["aqd_earned@A"],-2)
        self.assertEqual(g.countries["C"]["aqd_earned@A"],3)
        self.run_effect("month")
        self.assertEqual(g.countries["C"]["aqd_earned@A"],5)
        trigger=value(self.events["auto_qol_manage.901"],"trigger")
        self.assertTrue(g.condition(trigger))
        g.variables["aqd_rate"]=0
        self.assertFalse(g.condition(trigger))
        g.contacts.clear()
        g.variables["aqd_cap"]=1
        g.countries["B"]["aqd_earned@A"]=-4
        self.run_effect("trim")
        self.assertEqual(g.countries["B"]["aqd_earned@A"],-1)
        self.assertEqual(g.countries["C"]["aqd_earned@A"],1)

    def test_reset_only_affects_own_scores_even_after_losing_contact(self):
        g=self.g
        g.countries["C"].update({"aqd_personal@A":-25,"aqd_earned@A":3,
                                 "aqd_personal@B":40,"aqd_earned@B":5,"unrelated":7})
        g.contacts.clear()
        self.run_effect("reset")
        self.assertEqual(g.countries["C"],{"aqd_personal@B":40,"aqd_earned@B":5,"unrelated":7})
        self.assertEqual([g.variables[k] for k in ("aqd_flat","aqd_rate","aqd_cap")],[0,0,200])

    def test_fallen_participation_is_opt_in_and_survives_awakening(self):
        g=self.g
        g.types["B"]="fallen_empire"
        g.contacts.add("D")
        self.run_effect("month")
        self.assertEqual(g.countries["B"],{})
        self.assertEqual(g.countries["C"]["aqd_earned@A"],-2)
        g.flags.add("aqd_include_fallen")
        self.run_effect("month")
        g.types["B"]="awakened_fallen_empire"
        self.run_effect("month")
        self.assertEqual(g.countries["B"]["aqd_earned@A"],-4)
        self.assertEqual(g.countries["D"],{})
        g.flags.clear()
        self.run_effect("month")
        self.assertEqual(g.countries["B"]["aqd_earned@A"],-4)
        g.flags.add("aqd_include_fallen")
        self.run_effect("reset")
        self.assertNotIn("aqd_include_fallen",g.flags)

    def test_individual_and_global_opinion_filters(self):
        g=self.g
        g.current="B"
        g.variables=g.countries["B"]
        g.variables.update({"aqd_personal@from":25,"aqd_earned@from":-10})
        for name,_,definition in parse(self.opinions):
            trigger=value(definition,"trigger")
            for kind in ("fallen_empire","awakened_fallen_empire"):
                g.types["B"]=kind
                g.flags.clear()
                self.assertEqual(g.condition(trigger),name.endswith("_personal"))
                g.flags.add("aqd_include_fallen")
                self.assertTrue(g.condition(trigger))
                g.contacts.remove("B")
                self.assertFalse(g.condition(trigger))
                g.contacts.add("B")
            g.types["B"]="enclave"
            self.assertFalse(g.condition(trigger))

    def test_fallen_picker_excludes_ordinary_and_uncontacted_countries(self):
        g=self.g
        draw=next(v for k,_,v in self.effects["aqd_draw"] if k=="every_relation")
        limit=value(draw,"limit")
        g.current="B"
        g.variables=g.countries["B"]
        self.assertTrue(g.condition(limit))
        g.flags.add("aqd_fallen_only")
        self.assertFalse(g.condition(limit))
        for kind in ("fallen_empire","awakened_fallen_empire"):
            g.types["B"]=kind
            self.assertTrue(g.condition(limit))
        g.contacts.clear()
        self.assertFalse(g.condition(limit))

    def test_opinion_direction_and_individual_commit_guard(self):
        self.assertIn("from.value:aqd_flat_value",self.opinions)
        self.assertEqual(self.opinions.count("has_communications = from"),3)
        for key in ("earned","personal"):
            self.assertIn("aqd_"+key+"@from",self.values)
            self.assertIn("value:aqd_"+key+"_value",self.opinions)
        page=self.events["auto_qol_manage.605"]
        commit=next(v for k,_,v in page if k=="option" and value(v,"name").endswith("dip_commit_personal"))
        body=str(value(commit,"hidden_effect"))
        for token in ("has_communications","event_target:aqd_partner","aqd_personal@root","root.aqd_draft_personal"):
            self.assertIn(token,body)


if __name__=="__main__":
    unittest.main()

