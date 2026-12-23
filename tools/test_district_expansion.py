"""Exercise the generated planet event chain and native option geometry."""
import re
import tempfile
import unittest

from build_district_expansion import build, PREFIX as P, TIERS, ROOT
from test_construction_speed import Runtime, parse
from test_military_gui import field

TOTAL, DRAFT, PREVIEW = (P+s for s in ('_total', '_pending', '_preview'))


class Planet(Runtime):
    """Extend the existing script model with planet ownership and event routing."""
    owner = 'player'
    actor = None
    ark = False
    recognized = True
    planet_class = "other"
    district_set = "other"
    occupied = False
    settled = True

    def condition(self, rows):
        for k, _, v in rows:
            if k == 'is_scope_type' and v != ('ship' if self.ark else 'planet'):
                return False
            if k == 'OR' and not any(self.condition([branch]) for branch in v):
                return False
            if k == 'is_planet_class' and v != self.planet_class:
                return False
            if k == 'uses_district_set' and v != self.district_set:
                return False
            if k == 'is_arkship_ship' and not self.recognized:
                return False
            if k == 'is_occupied_flag' and self.occupied:
                return False
            if k == 'exists' and v == 'colony':
                if not self.settled:
                    return False
                continue
            if k == 'exists' and (v != 'event_target:'+P+'_actor' or not self.actor):
                return False
            if k == 'is_owned_by' and (v != 'event_target:'+P+'_actor' or self.actor != self.owner):
                return False
        return super().condition(rows)

    def run(self, rows):
        for k, op, v in rows:
            if k == 'owner':
                assert field(v, 'save_event_target_as') == P+'_actor'
                self.actor = self.owner
            elif k == 'clear_variable':
                self.variables.pop(v, None)
            elif k == 'colony':
                assert self.ark and self.settled
                self.run(v)
            elif k in ('planet_event','ship_event'):
                assert (k == 'ship_event') == self.ark
                event = self.pages[field(v, 'id')]
                assert self.condition(field(event, 'trigger'))
                self.run(field(event, 'immediate'))
            else:
                super().run([(k, op, v)])

    def open(self):
        self.run(field(self.pages[P+'.1'], 'immediate'))

    def click(self, key):
        # Exercise the effect guard even for stale or disabled options.
        self.run(field(self.actions[key], 'hidden_effect'))


class DistrictTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            cls.files = build(tmp)
            assert build(tmp) == cls.files
        cls.script = cls.files[f'events/{P}_events.txt']
        cls.static = cls.files[f'common/static_modifiers/{P}.txt']
        cls.gui = cls.files[f'interface/{P}.gui']
        cls.pages = {field(v, 'id'):v for k, _, v in parse(cls.script) if k in ('planet_event','ship_event')}
        cls.actions = {field(v, 'name').split('.')[-1]:v for k, _, v in cls.pages[P+'.2'] if k == 'option'}

    def planet(self, initial=None):
        planet = Planet('', self.static, {} if initial is None else {TOTAL:initial})
        planet.pages, planet.actions = self.pages, self.actions
        planet.open()
        return planet

    def test_plan_preview_apply_and_repeat(self):
        p = self.planet(23)
        p.click('add_10')
        p.click('add_3')
        p.click('clear')
        p.click('add_10')
        p.click('add_1')
        p.click('add_1')
        self.assertEqual((p.variables[TOTAL], p.variables[DRAFT], p.variables[PREVIEW]), (23,12,35))
        self.assertNotIn(P+'_bonus', p.modifiers)
        p.click('apply')
        self.assertEqual((p.variables[TOTAL], p.variables[DRAFT], p.variables[PREVIEW]), (35,0,35))
        self.assertFalse(p.condition(field(self.actions['apply'], 'allow')))
        p.click('apply')
        p.click('add_30')
        p.click('apply')
        self.assertEqual(p.variables[TOTAL], 65)
        self.assertEqual(p.modifiers[P+'_bonus'], {key:65 for key in (
            'planet_max_districts_add', 'district_mining_max_add',
            'district_generator_max_add', 'district_farming_max_add')})
        self.assertIn('unrelated', p.modifiers)
        self.assertEqual(self.script.count('days = -1'), 2)

    def test_modded_ark_fallbacks_require_a_settled_ship(self):
        entry=field(self.pages[P+'.3'],'trigger')
        ship=Planet('',self.static)
        ship.ark=True
        for recognized,pc,districts,expected in (
            (True,'custom','custom',True),
            (False,'pc_ark','custom',True),
            (False,'custom','nomad',True),
            (False,'custom','custom',False),
        ):
            ship.recognized,ship.planet_class,ship.district_set=recognized,pc,districts
            ship.settled=True
            self.assertEqual(ship.condition(entry),expected)
            ship.settled=False
            self.assertFalse(ship.condition(entry))
        ship.ark=False
        ship.settled=ship.recognized=True
        self.assertFalse(ship.condition(entry))

    def test_ark_uses_ship_events_and_colony_capacity_only(self):
        decision=field(parse(self.files[f'common/decisions/{P}.txt']),P)
        dispatch=field(decision,'effect')
        planet=field(dispatch,'if')
        ship=field(dispatch,'else_if')
        self.assertEqual(field(field(planet,'planet_event'),'id'),P+'.1')
        self.assertEqual(field(field(ship,'ship_event'),'id'),P+'.3')
        a=Planet('',self.static,{TOTAL:3})
        a.ark=True
        a.pages=self.pages
        a.actions={field(v,'name').split('.')[-1]:v for k,_,v in self.pages[P+'.4'] if k=='option'}
        self.assertFalse(a.condition(field(planet,'limit')))
        self.assertTrue(a.condition(field(ship,'limit')))
        a.run([('ship_event','=',field(ship,'ship_event'))])
        a.click('add_10')
        a.click('clear')
        a.click('add_1')
        a.click('ark_apply')
        a.click('add_3')
        a.click('ark_apply')
        self.assertEqual((a.variables[TOTAL],a.variables[DRAFT],a.variables[PREVIEW]),(7,0,7))
        effect=field(a.actions['ark_apply'],'hidden_effect')
        self.assertIn("'colony', '=',",repr(effect))
        self.assertEqual(a.modifiers[P+'_ark_bonus'],{'planet_max_districts_add':7})
        self.assertNotIn(P+'_bonus',a.modifiers)
        a.click('add_30')
        for attr,invalid,restore in [('owner','other','player'),('settled',False,True),('occupied',True,False)]:
            setattr(a,attr,invalid)
            a.click('ark_apply')
            self.assertEqual(a.variables[TOTAL],7)
            setattr(a,attr,restore)
        a.click('close')
        self.assertNotIn(DRAFT,a.variables)

    def test_add_only_clear_close_and_reopen(self):
        p = self.planet()
        for tier in TIERS:
            p.click('add_'+str(tier))
            self.assertEqual(p.variables[DRAFT], tier)
            p.click('clear')
            self.assertEqual(p.variables[DRAFT], 0)
        self.assertNotIn('subtract_variable', self.script)
        self.assertFalse(any(k.startswith('sub_') for k in self.actions))
        self.assertEqual(p.variables[DRAFT], 0)
        p.click('add_5')
        p.click('apply')
        p.click('add_30')
        p.click('clear')
        self.assertEqual(p.variables[PREVIEW], 5)
        p.click('add_10')
        p.click('close')
        self.assertNotIn(DRAFT, p.variables)
        self.assertNotIn(PREVIEW, p.variables)
        p.open()
        p.click('add_1')
        p.open()  # Even an interrupted window cannot carry a draft into a new entry.
        self.assertEqual((p.variables[TOTAL], p.variables[DRAFT], p.variables[PREVIEW]), (5,0,5))

    def test_ownership_and_planet_isolation(self):
        a, b = self.planet(), self.planet(9)
        a.click('add_30')
        b.click('add_1')
        a.owner = 'another empire'
        for key, action in self.actions.items():
            if key != 'close':
                self.assertFalse(a.condition(field(action, 'allow')))
            a.click(key)
        self.assertEqual(a.variables[TOTAL], 0)
        self.assertNotIn(P+'_bonus', a.modifiers)
        b.click('apply')
        self.assertEqual(b.variables[TOTAL], 10)

    def test_native_controls_and_layout(self):
        self.assertNotIn('effectButtonType', self.gui)
        self.assertIn('shortcut = "ESCAPE"', self.gui)
        self.assertIn('standardtext_slider', self.gui)
        self.assertIn('standardlistbox_slider', self.gui)
        self.assertEqual([k for k,v in self.actions.items() if any(a == 'default_hide_option' for a,_,_ in v)], ['close'])
        self.assertNotIn('planet_event', repr(self.actions['close']))
        types = {field(v, 'name'):v for _,_,v in field(parse(self.gui), 'guiTypes')}
        self.assertIn(field(self.pages[P+'.2'], 'custom_gui'), types)
        self.assertIn(field(self.pages[P+'.2'], 'custom_gui_option'), types)
        boxes, cursor = [], 0
        for action in self.actions.values():
            self.assertNotIn('trigger', [k for k,_,_ in action])
            row = types[field(action,'custom_gui')]
            button = field(row,'buttonType')
            x,y = (int(v) for _,_,v in field(button,'position'))
            y += cursor
            w,h = (int(v) for _,_,v in field(button,'size'))
            self.assertTrue(0 <= x < x+w <= 608 and 0 <= y < y+h <= 382)
            for a,b,c,d in boxes:
                self.assertFalse(x < a+c and a < x+w and y < b+d and b < y+h)
            boxes.append((x,y,w,h))
            cursor += int(field(field(row,'size'),'height'))
        self.assertEqual(len(boxes), len(TIERS)+3)

    def test_generated_files_and_release(self):
        for relative, text in self.files.items():
            self.assertEqual((ROOT/relative).read_text(encoding='utf-8-sig'), text)
            if relative.endswith('.yml'):
                self.assertTrue((ROOT/relative).read_bytes().startswith(bytes.fromhex('efbbbf')))
        decisions = self.files[f'common/decisions/{P}.txt']
        self.assertIn('owned_planets_only = yes', decisions)
        self.assertIn('enactment_time = 0', decisions)
        self.assertNotIn('resources =', decisions+self.script)
        self.assertNotIn('add_resource', self.script)
        self.assertNotIn('planet_jobs_produces_mult', self.static)
        loc = self.files[f'localisation/simp_chinese/{P}_l_simp_chinese.yml']
        for key in re.findall(r'(?:name|title|desc|custom_tooltip) = "([\w.]+)"', self.script):
            self.assertIn(f' {key}:0 ', loc)
        self.assertIn('build_district_expansion(output_root)', (ROOT/'tools/build_release_profiles.py').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
