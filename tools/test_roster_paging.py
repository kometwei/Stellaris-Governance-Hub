"""Exercise generated paging scripts on already eligible, reorderable objects."""
import operator
import unittest

from build_management import generate
from test_construction_speed import parse
from test_hub_gui import definitions, value


class RosterModel:
    def __init__(self,effects,key,count):
        self.effects,self.key=effects,key
        self.player={}
        self.members=[{} for _ in range(count)]
        self.targets={}
        self.flags=set()
        self.scans=0

    def number(self,obj,v):
        if v.startswith("root."):
            return self.player[v[5:]]
        return int(v) if v.lstrip("-").isdigit() else obj[v]

    def matches(self,obj,rows):
        for k,_,v in rows:
            if k=="NOT":
                if self.matches(obj,v):
                    return False
            elif k=="root":
                if not self.matches(self.player,v):
                    return False
            elif k=="is_variable_set":
                if v not in obj:
                    return False
            elif k=="check_variable":
                name=value(v,"which")
                _,op,rhs=next(r for r in v if r[0]=="value")
                compare={"=":operator.eq,">":operator.gt,"<=":operator.le,"<":operator.lt,">=":operator.ge}[op]
                if not compare(obj[name],self.number(obj,rhs)):
                    return False
            else:
                raise AssertionError(k)
        return True

    def run(self,obj,rows):
        taken=False
        for k,_,v in rows:
            if k in self.effects:
                self.run(obj,self.effects[k])
            elif k.startswith("every_"):
                self.scans+=1
                # Eligibility is covered separately. Evaluate the additional
                # membership filter on later turns, including previously unseen objects.
                limits=value(v,"limit")
                membership=[r for r in limits if r[0] in ("is_variable_set","check_variable")]
                for item in self.members:
                    if self.matches(item,membership):
                        self.run(item,v)
            elif k=="if":
                taken=self.matches(obj,value(v,"limit"))
                if taken:
                    self.run(obj,v)
            elif k=="else":
                if not taken:
                    self.run(obj,v)
            elif k=="root":
                self.run(self.player,v)
            elif k=="carrier":
                self.run(obj,v)
            elif k=="save_event_target_as":
                self.targets[v]=id(obj)
            elif k=="set_country_flag":
                self.flags.add(v)
            elif k=="remove_country_flag":
                self.flags.discard(v)
            elif k in ("set_variable","change_variable","subtract_variable"):
                name=value(v,"which")
                amount=self.number(obj,value(v,"value"))
                if k=="set_variable":
                    obj[name]=amount
                else:
                    obj[name]+=amount if k=="change_variable" else -amount
            elif k not in ("limit","country_event"):
                raise AssertionError(k)

    def visible(self):
        return [self.targets[f"{self.key}_slot_{i}"] for i in range(128)
                if f"{self.key}_slot_{i}" in self.flags]


class PagingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files=generate()
        cls.effects={k:v for k,_,v in parse(files["common/scripted_effects/auto_qol_manage_effects.txt"])}
        cls.events=definitions(files["events/auto_qol_manage_events.txt"])

    def test_boundaries_and_round_trip(self):
        for key,page in (("aqp",20),("aql",40),("aqd",600)):
            event=self.events[f"auto_qol_manage.{page}"]
            options=[v for k,_,v in event if k=="option" and any(t=="trigger" for t,_,_ in v)]
            single,previous,refresh,following=options
            for count in (0,1,12,127,128,129,256,257):
                with self.subTest(module=key,count=count):
                    model=RosterModel(self.effects,key,count)
                    player=model.player
                    model.run(player,self.effects[key+"_draw"])
                    self.assertEqual(model.matches(player,value(single,"trigger")),count<=128)
                    for opt in (previous,refresh,following):
                        self.assertEqual(model.matches(player,value(opt,"trigger")),count>128)
                    self.assertEqual(len(model.visible()),min(count,128))
                    if count<=128:
                        self.assertEqual(model.scans,1)
                        self.assertTrue(all(not obj for obj in model.members))
                        continue
                    self.assertFalse(model.matches(player,value(previous,"allow")))
                    original=set(map(id,model.members))
                    first=set(model.visible())
                    seen=list(first)
                    model.members.reverse()
                    model.members.append({})
                    for _ in range((count-1)//128):
                        self.assertTrue(model.matches(player,value(following,"allow")))
                        model.run(player,value(following,"hidden_effect"))
                        seen.extend(model.visible())
                    self.assertFalse(model.matches(player,value(following,"allow")))
                    self.assertEqual(len(seen),count)
                    self.assertEqual(set(seen),original)
                    while model.matches(player,value(previous,"allow")):
                        model.run(player,value(previous,"hidden_effect"))
                    self.assertEqual(set(model.visible()),first)
                    model.members=model.members[:3]
                    model.run(player,value(refresh,"hidden_effect"))
                    self.assertEqual(len(model.visible()),3)
                    self.assertTrue(model.matches(player,value(single,"trigger")))

    def test_directory_uses_native_scrolling_for_all_bound_names(self):
        for page in (41,604,700):
            event=self.events[f"auto_qol_manage.{page}"]
            self.assertEqual(value(event,"custom_gui"),"auto_qol_manage_directory_window")
            rows=[v for k,_,v in event if k=="option"]
            self.assertEqual(sum("_slot_" in value(v,"name") for v in rows),128)
            self.assertFalse(any(k=="custom_gui" for row in rows for k,_,_ in row))


if __name__=="__main__":
    unittest.main()

