"""Scrollable selectors with native event actions anchored outside the scroll area."""
from bonus_layout import control, option_template
from build_military_gui import text_box
from console_theme import panel
from moon_dashboard import window
from management_ui import target_name, P, change, check, init, setv, show, when, route

GROUP_SIZE = 128


class Rail:
    def __init__(self,b,page,key,title,hint):
        self.b,self.page,self.key=b,page,key
        self.name=P+"_"+key
        self.var=key+"_choice"
        self.title=b.label(key+"_header",title)
        self.hint=b.label(key+"_hint",hint)
        self.rows=[]
        self.details=[]
        self.buttons=[]
        self.actions=[]

    def effect(self,suffix,guard,label,body=""):
        name=self.name+"_"+suffix
        condition="from = { is_ai = no "+guard+" }"
        action="hidden_effect = { from = { "+body+" } }" if body else ""
        self.b.buttons[name]=f'potential = {{ {condition} }}\n allow = {{ {condition} }}\n effect = {{ custom_tooltip = "{label}" {action} }}'
        return name

    def row(self,label,detail,available="",on_select=""):
        i=len(self.rows)+1
        chosen=check(self.var,f"= {i}")
        label=self.b.label(f"{self.key}_row_{i}",label)
        detail=self.b.label(f"{self.key}_detail_{i}",detail)
        pair=""
        for selected,style in ((False,"quiet"),(True,"accent")):
            test=chosen if selected else "NOT = { "+chosen+" }"
            name=self.effect(f"row_{i}_{style}",available+" "+test,detail,setv(self.var,i)+" "+on_select)
            pair+=control(name,label,0,(i-1)*40,216,35,style)
        self.rows.append(pair)
        name=self.effect(f"detail_{i}",available+" "+chosen,detail)
        self.details.append(control(name,detail,286,107,678,42,"clear",True,True))

    def button(self,label,script,x,y,w,*,allow="",style="quiet",close=False,trigger="",flow=None):
        i=len(self.actions)
        offset=i if flow is None else flow
        name=self.name+"_anchor_"+str(i)
        self.buttons.append(option_template(name,x-24,y-88-offset,w,38,style))
        key=P+"_close" if close else self.b.label(f"{self.key}_action_{i}",label)
        guard="allow = { "+allow+" }" if allow else ""
        if trigger:
            guard+=" trigger = { "+trigger+" }"
        action="default_hide_option = yes" if close else "hidden_effect = { "+script+" }"
        self.actions.append(f' option = {{ name = "{key}" custom_gui = "{name}" {guard} {action} }}\n')

    def link(self,label,target,x,y,w,body="",allow="",style="quiet"):
        self.b.links.append(target)
        self.button(label,body+" "+route(target),x,y,w,allow=allow,style=style)

    def dispatch(self,label,branches,x,y,w,style="button",allow=""):
        # Evaluate the selection on click, since a native option may cache its allow.
        script=[]
        for i,(guard,body,target) in enumerate(branches,1):
            if target is not None:
                self.b.links.append(target)
            test=check(self.var,f"= {i}")+" "+guard
            destination=route(target) if target is not None else ""
            script.append(("if" if i==1 else "else_if")+" = { limit = { "+test+" } "+body+" "+destination+" }")
        script.append("else = { "+route(self.page)+" }")
        self.button(label,"\n".join(script),x,y,w,style=style,allow=allow)

    def finish(self,immediate,extra="",paging=None):
        self.link("返回首页","auto_qol_menu.1",24,484,240)
        self.button("","",24,530,240,close=True)
        if paging:
            paging()
        prefix=self.name
        # Use the same native shell and independent scroll container as empire bonuses.
        gui=window(prefix,home=True)
        start=gui.index('  iconType = { name = "orbit"')
        end=gui.index('  buttonType = {\n   name = "close"',start)
        art=panel("rail",12,12,264,572,"moon_context")+panel("workspace",278,88,708,482,"moon_card")
        gui=gui[:start]+art+gui[end:]
        header=text_box("brand",P+"_brand",28,28,226,36,"malgun_goth_24")
        header+=text_box("panel_title",self.title,290,19,660,34,"malgun_goth_24")
        header+=text_box("panel_hint",self.hint,290,54,690,28)
        # Let the engine measure visible roster rows. A fixed 128-row child
        # would leave a long empty scroll range in small empires.
        rows="".join(self.rows)
        if not paging:
            rows='   containerWindowType = { name = "selection_rows" size = { width = 216 height = '+str(len(self.rows)*40)+' }\n'+rows+'   }\n'
        scroll=f"""  containerWindowType = {{
   name = "selection_scroll"
   position = {{ x = 24 y = 184 }}
   size = {{ width = 240 height = 240 }}
   verticalScrollbar = "right_vertical_slider"
   smooth_scrolling = yes
   background = {{ name = "background" quadTextureSprite = "GFX_auto_qol_moon_clear" }}
{rows}  }}
"""
        gui=gui.replace("@CONTENT@",header+scroll+"".join(self.details)+extra)
        self.b.windows.append(gui[gui.index("{")+1:gui.rfind("}")]+"".join(self.buttons))
        if self.page in self.b.events:
            raise ValueError(self.page)
        self.b.loc[P+"_brand"]="星政中枢"
        self.b.events[self.page]=f"""country_event = {{
 id = {P}.{self.page}
 diplomatic = yes
 custom_gui = "{prefix}_window"
 custom_gui_option = "{prefix}_option"
 title = "{self.title}"
 desc = "{self.hint}"
 is_triggered_only = yes
 trigger = {{ is_ai = no }}
 immediate = {{ {immediate} }}
{"".join(self.actions)}}}
"""


def indexed_branch(variable, leaves, *, in_root=False):
    """Dispatch a known 1-based index in at most seven comparisons for 128 rows."""
    def split(first,last):
        if first==last:
            return leaves[first-1]
        middle=(first+last)//2
        test=check(variable,f"<= {middle}")
        if in_root:
            test="root = { "+test+" }"
        return when(test,split(first,middle))+" else = { "+split(middle+1,last)+" }"
    return split(1,len(leaves))


def directory(b,page,title,back,picks):
    """Native name list with real row heights. Its scrollbar follows visible entries."""
    prefix=P+"_directory"
    if prefix+"_title" not in b.loc:
        header=text_box("directory_header",prefix+"_title",72,22,860,30,"malgun_goth_24")
        b.loc[prefix+"_title"]="星政中枢 · 完整名单"
        gui=window(prefix,district=True).replace("@CONTENT@",header)
        gui=gui.replace("x = 608 y = 382","x = 608 y = 442")
        start=gui.index(' containerWindowType = {\n  name = "' + prefix+'_window"')
        b.windows.append(option_template(prefix+"_option",0,0,578,36,"button",40)+gui[start:gui.rfind("}")])
    label=b.label(f"directory_{page}",title+" · 本页名单")
    note=b.label("directory_note","滚动查看完整名称，点击进入详情。返回管理页可刷新名单，超过 128 项时可翻页。")
    b.links.append(back)
    back_option=f' option = {{ name = "{P}_back" hidden_effect = {{ {route(back)} }} }}\n'
    if page in b.events:
        raise ValueError(page)
    b.events[page]=f"""country_event = {{
 id = {P}.{page}
 diplomatic = yes
 custom_gui = "{prefix}_window"
 custom_gui_option = "{prefix}_option"
 title = "{label}"
 desc = "{note}"
 is_triggered_only = yes
 trigger = {{ is_ai = no }}
{back_option}{"".join(picks)}{back_option} option = {{ name = "{P}_close" default_hide_option = yes }}
}}
"""


class Roster(Rail):
    """Bind only the current slice. Clicking a row never scans the empire."""
    def __init__(self,b,page,key,title,kind,iterator,eligible,valid,target,detail,list_page,carrier=False):
        super().__init__(b,page,key,title,"从左侧选择"+kind+"。「完整名单」可核对长名称。超过 128 项才需翻页，刷新会回到第一页。")
        self.total=key+"_total_rows"
        self.offset=key+"_offset"
        self.number=key+"_page_number"
        self.count=key+"_visible_rows"
        self.available=check(self.count,"> 0")
        self.restart=key+"_draw = yes"
        self.refresh=[setv(self.count,0),"remove_country_flag = "+key+"_selected_valid"]
        self.slots=[]
        bindings=[]
        resolve=[]
        picks=[]
        clear=[]
        for i in range(GROUP_SIZE):
            slot=f"{key}_slot_{i}"
            obj="event_target:"+slot
            present="has_country_flag = "+slot
            save=f"save_event_target_as = {slot} root = {{ set_country_flag = {slot} }}"
            bindings.append("carrier = { "+save+" }" if carrier else save)
            clear.append("remove_country_flag = "+slot)
            guard=present+" "+valid(obj)
            select=obj+" = { save_event_target_as = "+target+" }"
            resolve.append(when(guard,select+" set_country_flag = "+key+"_resolved"))
            self.slots.append((slot,obj,present))
            self.refresh.append(when(present+" NOT = { "+valid(obj)+" }","remove_country_flag = "+slot))
            chosen=check(self.var,f"= {i+1}")
            self.refresh.append(when(present,change(self.count,1)+" "+when(chosen,"set_country_flag = "+key+"_selected_valid")))
            label=f"{i+1:02}    {target_name(slot)}"
            picks.append(b.opt(slot,label,detail,setv(self.var,i+1)+" "+select,guard,guard))
        # Small lists take one pass and leave no data on the listed objects.
        # On overflow only, assign each group a unique per-player number. This
        # keeps membership stable even if the engine changes iteration order.
        cursor=key+"_cursor"
        serial=key+"_serial"
        first=key+"_first_group"
        current=key+"_current_group"
        group=key+"_group@root"
        self.end=key+"_page_end"
        bind=indexed_branch(cursor,bindings,in_root=True)
        b.effects[key+"_clear_slots"]="\n".join(clear+[setv(self.var,1),setv(cursor,0)])
        b.effects[key+"_bind"]=bind
        advance="root = { "+change(cursor,1)+" }"
        take=advance+" "+when("root = { "+check(cursor,f"<= {GROUP_SIZE}")+" }",key+"_bind = yes")
        scan=f"every_{iterator} = {{ limit = {{ {eligible} }} {take} }}"
        # Only a refresh creates new group identities. Pagination reuses them.
        next_group=when(check(cursor,f"= {GROUP_SIZE}"),change(serial,1)+" "+setv(cursor,0))
        assign="root = { "+next_group+" "+change(cursor,1)+" } "+setv(group,"root."+serial)
        assign+=" "+when("root = { "+check(serial,"= "+first)+" }",key+"_bind = yes")
        index=" ".join((init(serial),change(serial,1),setv(first,serial),key+"_clear_slots = yes",
                       f"every_{iterator} = {{ limit = {{ {eligible} }} {assign} }}"))
        b.effects[key+"_draw"]="\n".join((f"save_event_target_as = {key}_session",
            setv(self.offset,0),setv(self.number,1),setv(self.end,GROUP_SIZE),key+"_clear_slots = yes",
            scan,setv(self.total,cursor),when(check(self.total,f"> {GROUP_SIZE}"),index)))
        member=f"{eligible} is_variable_set = {group} "+check(group,"= root."+current)
        b.effects[key+"_turn"]="\n".join((key+"_clear_slots = yes",setv(current,first),
            change(current,self.number),change(current,1,"subtract"),setv(self.end,self.offset),
            change(self.end,GROUP_SIZE),f"every_{iterator} = {{ limit = {{ {member} }} {take} }}"))
        b.effects[key+"_resolve"]="remove_country_flag = "+key+"_resolved\n"+when(
            check(self.var,"> 0")+" "+check(self.var,f"<= {GROUP_SIZE}"),indexed_branch(self.var,resolve))
        fallback=" ".join(when(present,setv(self.var,i)) for i,(_,_,present) in reversed(list(enumerate(self.slots,1))))
        self.refresh.append(when("NOT = { has_country_flag = "+key+"_selected_valid }",fallback))
        self.refresh.append("remove_country_flag = "+key+"_selected_valid")
        self.link("完整名单",list_page,24,88,240)
        directory(b,list_page,title,page,picks)
        empty=b.label(key+"_empty","暂无符合条件的"+kind+"，可刷新名单。")
        name=self.effect("empty","NOT = { "+self.available+" }",empty)
        self.details.append(control(name,empty,286,107,678,42,"clear",True,True))

    def paging(self):
        # Mutually exclusive layouts come after all fixed anchors, so hiding
        # pagination cannot shift Home, Close, or any action on the right.
        base=len(self.actions)
        many=check(self.total,f"> {GROUP_SIZE}")
        back=change(self.offset,GROUP_SIZE,"subtract")+" "+change(self.number,1,"subtract")
        forward=change(self.offset,GROUP_SIZE)+" "+change(self.number,1)
        draw=self.key+"_turn = yes "+route(self.page)
        self.button("刷新名单    ·    共 "+show(self.total)+" 项",self.restart+" "+route(self.page),
                    24,436,240,trigger="NOT = { "+many+" }",flow=base)
        self.button("上一页",back+" "+draw,24,436,60,allow=check(self.offset,"> 0"),trigger=many,flow=base)
        self.button("第 "+show(self.number)+" 页 · 刷新",self.restart+" "+route(self.page),
                    88,436,112,trigger=many,flow=base+1)
        self.button("下一页",forward+" "+draw,204,436,60,allow=check(self.total,"> "+self.end),trigger=many,flow=base+2)

    def action(self,label,target,x,y,w,body="",style="button"):
        if target is not None:
            self.b.links.append(target)
            body+=" "+route(target)
        script=self.key+"_resolve = yes "+when("has_country_flag = "+self.key+"_resolved",body)
        self.button(label,script+" else = { "+route(self.page)+" }",x,y,w,style=style,allow=self.available)

    def stats(self,fields):
        # Cache the two figures per bound object. Only two display widgets are
        # needed, regardless of roster length. Selection copies cached numbers.
        for col,(label,_) in enumerate(fields):
            display=self.key+"_display_"+str(col)
            text=self.b.label(display,label+"    [From."+display+"]")
            name=self.effect("stat_"+str(col),self.available,text)
            self.details.append(control(name,text,310+330*col,159,308,42,"quiet"))
        for i,(slot,obj,present) in enumerate(self.slots,1):
            reads=[]
            copy=[]
            for col,(_,source) in enumerate(fields):
                dest=f"{slot}_stat_{col}"
                save=setv("aq_rail_read",source)+" root = { "+setv(dest,"prev.aq_rail_read")+" } clear_variable = aq_rail_read"
                if not source.startswith("trigger:"):
                    save=when("is_variable_set = "+source,save)
                reads.extend([setv(dest,0),obj+" = { "+save+" }"])
                copy.append(setv(self.key+"_display_"+str(col),dest))
            select=" ".join(copy)
            reads.append(when(check(self.var,f"= {i}"),select))
            # Effect buttons run outside the native event chain. Give them a
            # display-only reference in single player. Never share a player's
            # roster across multiplayer clients or resolve actions via this alias.
            alias="auto_qol_display_"+slot
            self.refresh.append(when("exists = event_target:"+alias,"clear_global_event_target = "+alias))
            publish=when("is_multiplayer = no","save_global_event_target_as = "+alias)
            publish+=" else = { save_event_target_as = "+alias+" }"
            reads.append(obj+" = { "+publish+" }")
            self.refresh.append(when(present," ".join(reads)))
            name=target_name(alias)
            self.row(f"{i:02}    {name}",name,present,select)

    def open(self,setup="",initial="",extra=""):
        self.b.effects[self.key+"_refresh_rows"]="\n".join(self.refresh)
        # Older open event chains have a session marker but no offset.
        missing="OR = { NOT = { exists = event_target:"+self.key+"_session } NOT = { is_variable_set = "+self.offset+" } }"
        begin=when(missing,initial+" "+self.restart)
        self.finish(setup+" "+begin+" "+self.key+"_refresh_rows = yes",extra,self.paging)

