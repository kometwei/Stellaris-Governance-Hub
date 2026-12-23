"""Build the free, permanent planet and Arkship district expansion menu."""
from pathlib import Path
from ark_scope import ARK
from moon_dashboard import window as dashboard_shell
from bonus_layout import option_template
from build_military_gui import text_box

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'auto_qol_district_expansion'
TIERS = (1, 3, 5, 10, 30)


SUPPORTED = 'OR = { is_scope_type = planet AND = { '+ARK+' } }'
OPEN = (f'if = {{ limit = {{ is_scope_type = planet }} planet_event = {{ id = {PREFIX}.1 }} }} '
        f'else_if = {{ limit = {{ {ARK} }} ship_event = {{ id = {PREFIX}.3 }} }}')


def apply_capacity(ark):
    # The ship stores the running total. The district modifier belongs to the
    # colony, whose variable access resolves to that same carrier.
    bonus = PREFIX + ('_ark_bonus' if ark else '_bonus')
    effect = f'remove_modifier = {bonus} add_modifier = {{ modifier = {bonus} days = -1 multiplier = {PREFIX}_total }}'
    return 'colony = { '+effect+' }' if ark else effect


def build(root=ROOT):
    root = Path(root)
    files = {}
    files[f'common/decisions/{PREFIX}.txt'] = f'''{PREFIX} = {{
    owned_planets_only = yes
    enactment_time = 0
    potential = {{ exists = colony owner = {{ is_ai = no }} {SUPPORTED} is_occupied_flag = no }}
    allow = {{ exists = colony owner = {{ is_ai = no }} {SUPPORTED} is_occupied_flag = no }}
    effect = {{ {OPEN} }}
    ai_weight = {{ weight = 0 }}
}}
'''
    # Unsupported district types remain unavailable: no district definitions,
    # district sets or potential triggers are overridden.
    files[f'common/static_modifiers/{PREFIX}.txt'] = f'''{PREFIX}_bonus = {{
    planet_max_districts_add = 1
    district_mining_max_add = 1
    district_generator_max_add = 1
    district_farming_max_add = 1
}}
{PREFIX}_ark_bonus = {{
    planet_max_districts_add = 1
}}
'''
    planet, loc, templates = chain(False)
    ark, _, _ = chain(True)
    files[f'events/{PREFIX}_events.txt'] = f'namespace = {PREFIX}\n'+planet+ark

    shell = dashboard_shell(PREFIX, district=True)
    content = text_box('expansion_header', PREFIX + '_header', 72, 22, 860, 30, 'malgun_goth_24')
    for suffix, y in (('increase', 140), ('note', 244), ('warning', 308)):
        content += text_box('expansion_'+suffix, PREFIX+'_'+suffix, 370, y, 602, 36)
    content += text_box('expansion_footer', PREFIX+'_footer', 24, 548, 960, 34)
    gui = shell.replace('@CONTENT@', content)
    files[f'interface/{PREFIX}.gui'] = gui[:gui.rfind('}')] + ''.join(templates) + '}\n'
    files[f'localisation/simp_chinese/{PREFIX}_l_simp_chinese.yml'] = 'l_simp_chinese:\n' + ''.join(f' {key}:0 "{value}"\n' for key, value in loc.items())
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8-sig' if path.suffix == '.yml' else 'utf-8')
    return files


def chain(ark):
    event = 'ship_event' if ark else 'planet_event'
    start = 3 if ark else 1
    entry = (ARK if ark else 'is_colony = yes') + ' is_occupied_flag = no owner = { is_ai = no }'
    desc = PREFIX + ('.ark_desc' if ark else '.desc')
    total = PREFIX + '_total'
    draft = PREFIX + '_pending'
    preview = PREFIX + '_preview'
    actor = 'event_target:' + PREFIX + '_actor'
    guard = f'{entry} exists = {actor} is_owned_by = {actor}'
    positive = f'check_variable = {{ which = {draft} value > 0 }}'
    reset = f'set_variable = {{ which = {draft} value = 0 }}'

    # Only an external entry starts a fresh plan. Native choices consume the
    # current window and reopen on the same carrier, retaining the actor.
    events = f'''{event} = {{
    id = {PREFIX}.{start}
    hide_window = yes
    is_triggered_only = yes
    trigger = {{ {entry} }}
    immediate = {{
        owner = {{ save_event_target_as = {PREFIX}_actor }}
        if = {{
            limit = {{ NOT = {{ is_variable_set = {total} }} }}
            set_variable = {{ which = {total} value = 0 }}
        }}
        {reset}
        {event} = {{ id = {PREFIX}.{start+1} }}
    }}
}}
{event} = {{
    id = {PREFIX}.{start+1}
    diplomatic = yes
    custom_gui = "{PREFIX}_window"
    custom_gui_option = "{PREFIX}_option"
    title = "{PREFIX}.title"
    desc = "{desc}"
    picture = GFX_evt_galactic_senate
    is_triggered_only = yes
    trigger = {{ {guard} }}
    immediate = {{
        set_variable = {{ which = {preview} value = {total} }}
        change_variable = {{ which = {preview} value = {draft} }}
    }}
'''
    loc = {
        PREFIX: '区划扩容',
        PREFIX + '_desc': '预览本殖民地的区划扩容计划。确认后免费、永久生效。',
        PREFIX + '.title': '[Root.GetName]',
        PREFIX + '.desc': (
            f'§W本星球扩容记录§!\\n\\n'
            f'已生效          +[Root.{total}]\\n\\n'
            f'本次计划       §B+[Root.{draft}]§!\\n\\n'
            f'确认后累计    §W+[Root.{preview}]§!\\n\\n'
            '仅统计中枢提供的额外容量。\\n\\n'
            '§W同步提高的上限§!\\n\\n'
            '总区划容量\\n£minerals£ 采矿区划\\n£energy£ 发电区划\\n£food£ 农业区划'
        ),
        PREFIX + '.ark_desc': (
            '§W方舟扩容记录§!\\n\\n'
            f'已生效          +[Root.{total}]\\n\\n'
            f'本次计划       §B+[Root.{draft}]§!\\n\\n'
            f'确认后累计    §W+[Root.{preview}]§!\\n\\n'
            '仅统计中枢提供的额外总区划容量。方舟仍使用原有区划类型。'
        ),
        PREFIX + '_ark_bonus': '方舟区划扩容',
        PREFIX + '_ark_bonus_desc': '中枢为这艘方舟提供的额外总区划容量。',
        PREFIX + '.ark_apply': f'确认永久扩容    +[Root.{draft}]',
        PREFIX + '.ark_apply_tt': f'方舟总区划容量增加 [Root.{draft}]。确认后累计 +[Root.{preview}]，无法撤销。',
        PREFIX + '_bonus': '永久区划扩容',
        PREFIX + '_bonus_desc': '本工具提供的总区划容量与采矿、发电、农业上限加成。',
        PREFIX + '_header': '星政中枢 · 区划扩容',
        PREFIX + '_increase': '增加本次扩容量',
        PREFIX + '_note': '档位可叠加。选错时点击「清空计划」重新组合，已生效的扩容会保留。',
        PREFIX + '_warning': '确认后免费、永久生效，无法撤销。关闭会放弃未确认的计划。',
        PREFIX + '_footer': '各类区划共享总容量。扩容不会自动建造区划，也不会解锁当前禁用的区划。',
        PREFIX + '.clear': '清空计划',
        PREFIX + '.clear_tt': '本次计划归零，保留已经生效的扩容。',
        PREFIX + '.apply': f'确认永久扩容    +[Root.{draft}]',
        PREFIX + '.apply_tt': f'总容量与采矿、发电、农业上限各增加 [Root.{draft}]。确认后，中枢累计提供 +[Root.{preview}]。此操作无法撤销。',
        PREFIX + '.close': '关闭',
        PREFIX + '.close_tt': '放弃未确认的计划并关闭。已经生效的扩容会保留。',
    }
    templates = []

    def choice(suffix, x, y, width, style, body='', needs_draft=False):
        # Never hide an unavailable option. Its one-pixel native row anchors
        # the following buttons, which must stay put as the draft changes.
        key = PREFIX + ('.ark_apply' if ark and suffix == 'apply' else '.' + suffix)
        template = PREFIX + '_slot_' + suffix
        templates.append(option_template(template, x-370, y-124-len(templates),
                                         width, 44, style))
        if suffix == 'close':
            action = f'''default_hide_option = yes
        hidden_effect = {{
            if = {{
                limit = {{ {guard} }}
                clear_variable = {draft}
                clear_variable = {preview}
            }}
        }}'''
        else:
            condition = guard + (' ' + positive if needs_draft else '')
            action = f'''allow = {{ {condition} }}
        hidden_effect = {{
            if = {{
                limit = {{ {condition} }}
                {body}
                {event} = {{ id = {PREFIX}.{start+1} }}
            }}
        }}'''
        return f'''    option = {{
        name = "{key}"
        custom_gui = "{template}"
        custom_tooltip = "{key}_tt"
        {action}
    }}
'''

    for i, tier in enumerate(TIERS):
        x = 370 + i*122
        loc[f'{PREFIX}.add_{tier}'] = f'+{tier}'
        loc[f'{PREFIX}.add_{tier}_tt'] = f'本次计划增加 {tier}。确认后才会生效。'
        events += choice(f'add_{tier}', x, 174, 114, 'button',
                         f'change_variable = {{ which = {draft} value = {tier} }}')
    events += choice('clear', 370, 386, 138, 'quiet', reset, needs_draft=True)
    events += choice('apply', 520, 386, 302, 'accent', f'''change_variable = {{ which = {total} value = {draft} }}
                {apply_capacity(ark)}
                {reset}''', needs_draft=True)
    events += choice('close', 834, 386, 138, 'quiet')
    return events + '}\n', loc, templates

if __name__ == '__main__':
    build()
