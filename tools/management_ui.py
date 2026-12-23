"""Shared native event pages for the four management tools."""
from pathlib import Path
from moon_dashboard import window, FOOTER_Y, LIST_Y
from build_military_gui import text_box
from bonus_layout import option_template

ROOT = Path(__file__).resolve().parents[1]
P = "auto_qol_manage"


def setv(key, value):
    return f"set_variable = {{ which = {key} value = {value} }}"


def change(key, value, op="change"):
    return f"{op}_variable = {{ which = {key} value = {value} }}"


def check(key, comparison):
    return f"check_variable = {{ which = {key} value {comparison} }}"


def when(condition, body):
    return f"if = {{ limit = {{ {condition} }} {body} }}"


def init(key, default=0):
    return when(f"NOT = {{ is_variable_set = {key} }}", setv(key,default))


def target_name(target):
    # Localisation promotes a bare target tag. Only script scopes use event_target:.
    return "["+target.removeprefix("event_target:")+".GetName]"


def show(key):
    return f"[Root.{key}]"


def route(number):
    target = f"{P}.{number}" if isinstance(number,int) else number
    return "country_event = { id = "+target+" }"


class Book:
    def __init__(self):
        self.loc = {P+"_header":"星政中枢 · 帝国管理", P+"_home":"返回首页", P+"_close":"关闭", P+"_back":"返回上页"}
        self.events = {}
        self.effects = {}
        self.modifiers = {}
        self.pulses = []
        self.links = []
        self.windows = []
        self.buttons = {}

    def label(self, key, text):
        full = P+"_"+key
        if full in self.loc and self.loc[full]!=text:
            raise ValueError(full)
        self.loc[full] = text
        return full

    def modifier(self,key,title,desc,body):
        self.loc[key],self.loc[key+"_desc"] = title,desc
        self.modifiers[key] = body

    def opt(self,key,label,target,body="",allow="",trigger="",tip=""):
        self.links.append(target)
        lines = [f'name = "{self.label(key,label)}"']
        if trigger:
            lines.append("trigger = { "+trigger+" }")
        if allow:
            lines.append("allow = { "+allow+" }")
        if tip:
            lines.append(f'custom_tooltip = "{self.label(key+"_tt",tip)}"')
        if body and allow:
            body = when(allow,body)
        lines.append("hidden_effect = { "+body+" "+route(target)+" }")
        return " option = {\n  "+"\n  ".join(lines)+"\n }\n"

    def page(self,num,title,desc,options,back=None,immediate="",guard="",max_visible=None):
        if num in self.events or (max_visible if max_visible is not None else len(options))>12:
            raise ValueError(num)
        nav = ""
        if back is not None:
            self.links.append(back)
            nav += f' option = {{ name = "{P}_back" custom_gui = "{P}_back_btn" hidden_effect = {{ {route(back)} }} }}\n'
        nav += f' option = {{ name = "{P}_home" custom_gui = "{P}_home_btn" hidden_effect = {{ {route("auto_qol_menu.1")} }} }}\n'
        nav += f' option = {{ name = "{P}_close" custom_gui = "{P}_close_btn" default_hide_option = yes }}\n'
        if back is None:
            nav = nav.replace("_home_btn", "_root_home_btn").replace("_close_btn", "_root_close_btn")
        self.events[num] = f'''country_event = {{
 id = {P}.{num}
 diplomatic = yes
 custom_gui = "{P}_window"
 custom_gui_option = "{P}_option"
 title = "{self.label(str(num)+"_title",title)}"
 desc = "{self.label(str(num)+"_desc",desc)}"
 is_triggered_only = yes
 trigger = {{ is_ai = no {guard} }}
 immediate = {{ {immediate} }}
{nav}{"".join(options)}}}
'''

    def confirm(self,num,title,desc,back,body,target=None,allow="",label="确认执行",immediate=""):
        opts = [self.opt(f"confirm_{num}",label,target or back,body,allow),
                self.opt("cancel","取消",back)]
        self.page(num,title,desc,opts,back,immediate)

    def pulse(self,num,trigger,body):
        if num in self.events:
            raise ValueError(num)
        self.pulses.append(f"{P}.{num}")
        self.events[num] = f'''country_event = {{
 id = {P}.{num}
 hide_window = yes
 is_triggered_only = yes
 trigger = {{ is_ai = no {trigger} }}
 immediate = {{ {body} }}
}}
'''

    def files(self):
        for dest in self.links:
            if isinstance(dest,int) and dest not in self.events:
                raise ValueError(f"Missing page {dest}")
        gui = window(P).replace("@CONTENT@",text_box("management_title",P+"_header",72,22,860,30,"malgun_goth_24"))
        templates = "".join(option_template(P+"_"+key+"_btn",i*326,FOOTER_Y-LIST_Y-i,312,38,
                                            "accent" if i==0 else "quiet")
                            for i,key in enumerate(("back","home","close")))
        for i,key in enumerate(("home","close")):
            templates += option_template(P+"_root_"+key+"_btn",i*490,FOOTER_Y-LIST_Y-i,474,38,"quiet")
        def blocks(data):
            return "\n".join(f"{k} = {{\n {v}\n}}\n" for k,v in data.items())
        return {
            f"interface/{P}.gui":gui[:gui.rfind("}")]+templates+"".join(self.windows)+"}\n",
            f"common/button_effects/{P}_buttons.txt":blocks(self.buttons),
            f"events/{P}_events.txt":"namespace = "+P+"\n"+"".join(self.events.values()),
            f"common/scripted_effects/{P}_effects.txt":blocks(self.effects),
            f"common/static_modifiers/{P}_modifiers.txt":blocks(self.modifiers),
            f"common/on_actions/{P}_actions.txt":"on_monthly_pulse_country = { events = { "+" ".join(self.pulses)+" } }\n",
            f"localisation/simp_chinese/{P}_l_simp_chinese.yml":"l_simp_chinese:\n"+"".join(
                f' {k}:0 "{v.replace(chr(10),chr(92)+"n")}"\n' for k,v in self.loc.items()),
        }

