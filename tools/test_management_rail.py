"""Layout, target safety and click routing for the four management selectors."""
import unittest
from build_management import generate
from test_construction_speed import parse
from test_hub_gui import definitions,value

P="auto_qol_manage"
PAGES={1:("aqr",17),20:("aqp",128),40:("aql",128),600:("aqd",128)}


def named(rows,name):
    return next(v for _,_,v in rows if isinstance(v,list) and ("name","=",name) in v)


def pair(rows,key):
    return tuple(int(v) for _,_,v in value(rows,key))


class RailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files=generate()
        cls.loc=files["localisation/simp_chinese/auto_qol_manage_l_simp_chinese.yml"]
        cls.gui=value(parse(files["interface/auto_qol_manage.gui"]),"guiTypes")
        cls.events=definitions(files["events/auto_qol_manage_events.txt"])
        cls.buttons={k:v for k,_,v in parse(files["common/button_effects/auto_qol_manage_buttons.txt"])}
        cls.effects={k:v for k,_,v in parse(files["common/scripted_effects/auto_qol_manage_effects.txt"])}

    def test_names_use_localisation_tags_and_display_only_aliases(self):
        self.assertNotIn("[event_target:",self.loc)
        lines=set(self.loc.splitlines())
        for key,selected in (("aqd","aqd_partner"),("aql","aql_selected"),("aqp","aqp_selected")):
            self.assertIn("["+selected+".GetName]",self.loc)
            self.assertNotIn("auto_qol_display_",str(self.effects[key+"_resolve"]))
            refresh=self.effects[key+"_refresh_rows"]
            cleared=set()
            published=set()
            for k,_,branch in refresh:
                if k!="if":
                    continue
                for op,_,body in branch:
                    if op=="clear_global_event_target":
                        cleared.add(body)
                    if not op.startswith("event_target:"+key+"_slot_"):
                        continue
                    if not any(t=="else" for t,_,_ in body):
                        continue
                    alias="auto_qol_display_"+op.split(":")[1]
                    self.assertIn(alias,cleared)
                    single=value(body,"if")
                    self.assertEqual(value(value(single,"limit"),"is_multiplayer"),"no")
                    self.assertEqual(value(single,"save_global_event_target_as"),alias)
                    self.assertEqual(value(value(body,"else"),"save_event_target_as"),alias)
                    published.add(alias)
            self.assertEqual(len(published),128)
            for i in range(128):
                slot=f"{key}_slot_{i}"
                alias="auto_qol_display_"+slot
                prefix=f" {P}_{key}"
                self.assertIn(alias,published)
                self.assertIn(f' {P}_{slot}:0 "{i+1:02}    [{slot}.GetName]"',lines)
                self.assertIn(f'{prefix}_row_{i+1}:0 "{i+1:02}    [{alias}.GetName]"',lines)
                self.assertIn(f'{prefix}_detail_{i+1}:0 "[{alias}.GetName]"',lines)

    def test_fixed_anchors_never_overlap_scroll_or_each_other(self):
        for page,(key,count) in PAGES.items():
            event=self.events[f"{P}.{page}"]
            win=named(self.gui,value(event,"custom_gui"))
            listing=named(named(win,"EVENT_DIPLO"),"option_list")
            self.assertEqual(pair(listing,"position"),(24,88))
            width,height=pair(listing,"size")
            scroll=named(win,"selection_scroll")
            self.assertEqual(value(scroll,"verticalScrollbar"),"right_vertical_slider")
            self.assertEqual(pair(scroll,"position"),(24,184))
            self.assertEqual(pair(scroll,"size"),(240,240))
            if page==1:
                self.assertEqual(pair(named(scroll,"selection_rows"),"size"),(216,count*40))
            for paged in (False,True):
                self.check_boxes(event,width,height,paged)

    def check_boxes(self,event,width,height,paged):
        boxes=[(0,96,240,240)]
        cursor=0
        for k,_,opt in event:
            if k!="option":
                continue
            conditions=[v for k,_,v in opt if k=="trigger"]
            if conditions and (("NOT" not in str(conditions)) != paged):
                continue
            row=named(self.gui,value(opt,"custom_gui"))
            btn=value(row,"buttonType")
            x,y=pair(btn,"position")
            y+=cursor
            w,h=pair(btn,"size")
            self.assertTrue(0<=x<x+w<=width and 0<=y<y+h<=height)
            for a,b,c,d in boxes:
                self.assertFalse(x<a+c and x+w>a and y<b+d and y+h>b)
            boxes.append((x,y,w,h))
            cursor+=pair(row,"size")[1]
        self.assertLess(cursor,height)

    def test_in_place_selection_never_launches_an_event(self):
        for page,(key,count) in PAGES.items():
            win=named(self.gui,value(self.events[f"{P}.{page}"],"custom_gui"))
            rows=named(win,"selection_scroll")
            if page==1:
                rows=named(rows,"selection_rows")
            for i in range(1,count+1):
                for style in ("quiet","accent"):
                    row=named(rows,f"{P}_{key}_row_{i}_{style}")
                    self.assertEqual(pair(row,"position"),(0,(i-1)*40))
                    action=self.buttons[value(row,"effect")]
                    self.assertEqual(value(action,"potential"),value(action,"allow"))
                    body=value(value(value(action,"effect"),"hidden_effect"),"from")
                    self.assertEqual(value(value(body,"set_variable"),"which"),key+"_choice")
                    self.assertEqual(value(value(body,"set_variable"),"value"),str(i))
                    self.assertNotIn("country_event",str(body))
                    self.assertNotIn("planet_event",str(body))

    def test_every_dynamic_route_rechecks_identity_and_eligibility(self):
        for page,key,guard in ((20,"aqp","is_owned_by"),(40,"aql","is_pool_leader"),(600,"aqd","has_communications")):
            event=self.events[f"{P}.{page}"]
            clear=self.effects[key+"_clear_slots"]
            resolve=str(self.effects[key+"_resolve"])
            for i in range(128):
                slot=f"{key}_slot_{i}"
                self.assertIn(("remove_country_flag","=",slot),clear)
                self.assertIn(repr(("exists","=","event_target:"+slot)),resolve)
                self.assertIn(repr(("has_country_flag","=",slot)),resolve)
            self.assertEqual(resolve.count("'"+guard+"'"),128)
            actions=0
            for k,_,opt in event:
                if k!="option" or key+"_resolve" not in str(opt):
                    continue
                actions+=1
                branches=value(opt,"hidden_effect")
                self.assertEqual(branches[0],(key+"_resolve","=","yes"))
                self.assertIn(key+"_resolved",str(value(branches[1][2],"limit")))
                self.assertEqual(value(value(branches[-1][2],"country_event"),"id"),f"{P}.{page}")
            self.assertGreaterEqual(actions,3)

    def test_single_planet_commits_are_scoped_and_expansion_uses_decision_event(self):
        self.assertIn("auto_qol_district_expansion.1",str(self.events[P+".20"]))
        for num in (705,*range(711,721),*range(730,739)):
            event=self.events[f"{P}.{num}"]
            commit=next(v for k,_,v in event if k=="option" and "_confirm_" in value(v,"name"))
            body=str(value(commit,"hidden_effect"))
            for token in ("event_target:aqp_selected","is_owned_by","is_occupied_flag"):
                self.assertIn(token,body)
            self.assertNotIn("every_owned_colony",body)
            self.assertIn("auto_qol_manage_cancel",str(event))


if __name__=="__main__":
    unittest.main()

