"""Independent grants, monthly income and optional stockpile floors."""
from management_rail import Rail
from build_military_gui import text_box
from bonus_layout import control
from management_ui import init, setv, change, check, show, when

RESOURCES = dict(energy="能量币", minerals="矿物", food="食物", alloys="合金",
                 consumer_goods="消费品", trade="贸易", unity="凝聚力", influence="影响力",
                 volatile_motes="易爆微粒", exotic_gases="异星天然气", rare_crystals="稀有水晶",
                 minor_artifacts="小型文物", sr_dark_matter="暗物质", sr_zro="泽珞",
                 sr_living_metal="活体金属", nanites="纳米机器人", astral_threads="星界丝缕")
MODES = ("即时领取","额外月收入","库存保底")
SETTINGS = [f"aqr_{r}_{m}" for r in RESOURCES for m in ("income","floor")]


def stock(r):
    return (f"export_resource_stockpile_to_variable = {{ resource = {r} variable = aqr_stock }}\n"
            f"export_resource_maximum_to_variable = {{ resource = {r} variable = aqr_max }}")


def grant(r, amount, *, fresh=True):
    # Use the native resource limit, including storage changes since preview.
    return "\n".join([stock(r) if fresh else "",setv("aqr_room","aqr_max"),change("aqr_room","aqr_stock","subtract"),
        setv("aqr_add",amount),when(check("aqr_max","> 0")+" "+check("aqr_add","> aqr_room"),setv("aqr_add","aqr_room")),
        when(check("aqr_add","> 0"),f"add_resource = {{ {r} = 1 mult = aqr_add }}")])


def build(b):
    o=b.opt
    setup=[init(k) for k in SETTINGS]
    apply=["remove_country_flag = aqr_has_floor"]
    supply=[]
    rail=Rail(b,1,"aqr","资源管理","选择资源后可查看库存、领取或调整月收入和保底。修改计划后需确认。")
    routes=[[] for _ in range(4)]
    refresh_stock=[]
    extra=""
    rail.link("资源预设",5,24,88,240)
    rail.link("自动化助手",30,24,134,240)
    rail.link("通用储存上限","auto_qol_military.9",24,436,240)
    for i,(r,title) in enumerate(RESOURCES.items()):
        page=1000+i*10
        key="aqr_"+r
        income,floor=key+"_income",key+"_floor"
        mod=key+"_monthly_modifier"
        b.modifier(mod,"资源管理 · "+title,"资源管理中心提供的额外月收入。",f"country_base_{r}_produces_add = 1")
        refresh=key+"_apply"
        b.effects[refresh]="remove_modifier = "+mod+"\n"+when(check(income,"> 0"),f"add_modifier = {{ modifier = {mod} days = -1 multiplier = {income} }}")
        apply += [refresh+" = yes"]
        cap=check(floor,"> 0")
        # Only active floors read stock. A floor never takes resources away.
        supply.append(when(cap,"\n".join([stock(r),setv("aqr_deficit",floor),
                      change("aqr_deficit","aqr_stock","subtract"),grant(r,"aqr_deficit",fresh=False)])))
        chosen=check(rail.var,"= "+str(i+1))
        refresh_stock.append(when(chosen,stock(r)))
        rail.row(title,"£"+r+"£ "+title,on_select=stock(r))
        for line,(label,value) in enumerate((("当前库存","[From.aqr_stock] / [From.aqr_max]"),
                                             ("额外月收入","[From."+income+"]"),("库存保底","[From."+floor+"]"))):
            text=b.label(key+"_stat_"+str(line),label+"    "+value)
            name=rail.effect(key+"_stat_"+str(line),chosen,text)
            extra+=control(name,text,300+line*225,170,216,48,"quiet")
        routes[3].append(("","",page))
        info=(f"£{r}£ {title}\n\n库存    {show('aqr_stock')} / {show('aqr_max')}\n\n"
              f"中枢额外月收入    +{show(income)}\n库存保底    {show(floor)}\n\n"
              "月收入可与其他来源叠加。保底只补不足的部分，设为零即取消。实际库存受游戏上限约束。")
        opts=[]
        for j,mode in enumerate(MODES):
            edit=page+1+j
            draft=f"{key}_draft_{j}"
            current=("0",income,floor)[j]
            routes[j].append(("",setv(draft,current),edit))
            opts.append(o(f"{key}_mode{j}",mode,edit,setv(draft,current)))
            actions=[]
            for sign,verb in (("+","change"),("−","subtract")):
                for n in (1,10,100,1000,10000):
                    body=change(draft,n,verb)+" "+when(check(draft,"< 0"),setv(draft,0))
                    actions.append(o(f"{verb}_{n}",sign+str(n),edit,body))
            actions.append(o("zero","计划归零",edit,setv(draft,0)))
            effect=(grant(r,draft),setv(income,draft)+" "+refresh+" = yes",
                    setv(floor,draft)+" aqr_check_floors = yes")[j]
            verb=("领取","设置月收入为","设置保底为")[j]
            actions.append(o(f"{key}_commit_{j}",f"确认{verb}  {show(draft)}",1,effect,
                             check(draft,"> 0") if not j else ""))
            note=("一次性免费发放，超出库存上限的部分不发放。",
                  "输入新的月收入总额。设为零会移除本项额外收入。",
                  "输入最低库存。默认每月检查，可在自动化助手暂停或调整间隔。")[j]
            b.page(edit,title+" · "+mode,info+f"\n\n本次设定    {show(draft)}\n\n"+note,actions,1,stock(r))
        opts.append(o(key+"_fill","立即补至保底",page,when(cap,stock(r)+" "+setv("aqr_deficit",floor)+" "+change("aqr_deficit","aqr_stock","subtract")+" "+grant(r,"aqr_deficit",fresh=False)),cap))
        b.page(page,title,info,opts,1,stock(r))
    floors="OR = { "+" ".join(check("aqr_"+r+"_floor","> 0") for r in RESOURCES)+" }"
    b.effects["aqr_check_floors"]="remove_country_flag = aqr_has_floor\n"+when(floors,"set_country_flag = aqr_has_floor")
    b.effects["aqr_prepare"]="\n".join(setup)
    b.effects["aqr_apply_all"]="\n".join(apply+["aqr_check_floors = yes"])
    b.effects["aqr_supply"]="\n".join(supply)
    for i,label in enumerate((*MODES,"资源明细与单项补给")):
        rail.dispatch(label,routes[i],310+(i%2)*330,255+(i//2)*70,308)
    rail.link("立即补齐所有保底",1,310,425,638,"aqr_supply = yes","has_country_flag = aqr_has_floor")
    extra+=text_box("resource_note",b.label("resource_note","保底只补缺额。储存上限和其他来源的收入仍按游戏规则计算。"),310,505,650,38)
    prepare="aqr_prepare = yes "+init(rail.var,1)+" "+" ".join(refresh_stock)
    rail.finish(prepare,extra)
    # Older saves may still have a group event queued.
    for number,index in ((2,7),(3,13)):
        b.events[number]=f"""country_event = {{
 id = auto_qol_manage.{number}
 hide_window = yes
 is_triggered_only = yes
 trigger = {{ is_ai = no }}
 immediate = {{ {setv(rail.var,index)} country_event = {{ id = auto_qol_manage.1 }} }}
}}
"""
    opts=[]
    for slot in range(1,4):
        prefix=f"aqr_slot_{slot}_"
        flag=prefix+"saved"
        save,load=10+slot,15+slot
        opts += [o(prefix+"save",f"保存到预设 {slot}",save),o(prefix+"load",f"载入预设 {slot}",load,allow="has_country_flag = "+flag)]
        b.effects[prefix+"save"]="\n".join([setv(prefix+k,k) for k in SETTINGS]+["set_country_flag = "+flag])
        b.effects[prefix+"load"]="\n".join([setv(k,prefix+k) for k in SETTINGS]+["aqr_apply_all = yes"])
        b.confirm(save,"保存资源预设",f"覆盖预设 {slot} 的全部月收入和保底设置？",5,prefix+"save = yes")
        b.confirm(load,"载入资源预设",f"用预设 {slot} 替换所有月收入和保底设置，包括零值？现有库存不会被清空。",5,prefix+"load = yes",allow="has_country_flag = "+flag)
    b.page(5,"资源预设","三个位置独立保存本帝国的资源设置。预设不包含现有库存、补给间隔或帝国增益。",opts,1,"aqr_prepare = yes")

