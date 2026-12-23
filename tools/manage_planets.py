"""Country-scoped batch tools. Preview and execution use identical filters."""
from management_rail import Roster
from build_district_expansion import ARK, SUPPORTED, OPEN, TIERS, apply_capacity
from build_military_gui import text_box
from management_ui import target_name, setv, change, check, show, when, init, route

BLOCKERS = {
    "mountain_range":"mountain_range", "active_volcano":"volcano",
    "dangerous_wildlife_blocker":"dangerous_wildlife", "dense_jungle":"dense_jungle",
    "toxic_kelp":"toxic_kelp", "deep_sinkhole":"deep_sinkhole",
    "quicksand_basin":"quicksand_basin", "noxious_swamp":"noxious_swamp",
    "massive_glacier":"massive_glacier",
}
CLIMATES = dict(continental="大陆", tropical="热带", ocean="海洋", desert="沙漠",
                arid="干旱", savannah="草原", arctic="极地", alpine="高山", tundra="苔原")
TECH = "has_technology = tech_terrestrial_sculpting has_technology = tech_ecological_adaptation"
TOTAL = "auto_qol_district_expansion_total"
COUNT = "aqp_targets"
ELIGIBLE = "is_owned_by = root is_occupied_flag = no NOT = { has_planet_flag = aqp_excluded }"
BLOCK_NOTE = "仅清理已掌握对应科技的九种常规自然障碍。跳过有护林员小屋的星球和特殊事件障碍。立即清除，不收取清理费，会触发原版清除效果。"
RULES = "跳过被占领和已排除的殖民地。可在星球或方舟的决议中切换批量参与。"


def scan(b,key,condition,action,*,deposits=False,colonies=False,ark=False):
    for run in (False,True):
        count = "root = { "+change(COUNT,1)+" }"
        body = count+(" "+action if run else "")
        if deposits:
            body = "every_deposit = { limit = { "+condition+" } "+body+" }"
            condition_planet = "NOT = { has_building = building_ranger_lodge }"
        else:
            condition_planet = condition
        # every_owned_colony already supplies a colony for ascension. Carrier
        # operations additionally check the actual planet or ship.
        eligible = ELIGIBLE if colonies else ("exists = colony " if ark else "is_colony = yes ")+ELIGIBLE
        body = when(eligible+" "+condition_planet,body)
        if not colonies:
            body = "carrier = { "+when(ARK if ark else "is_scope_type = planet",body)+" }"
        b.effects["aqp_"+key+("_run" if run else "_preview")] = setv(COUNT,0)+"\nevery_owned_colony = { "+body+" }"


def build(b):
    o=b.opt
    b.page(26,"批量殖民地管理",RULES+"\n\n先选操作和目标，再核对数量。确认时会重新检查当前所有权和条件。也可从星球或方舟的决议单独扩容。",[
        o("blockers","清理常规地块障碍",21),
        o("ascend","批量殖民地飞升",22),
        o("districts","批量增加区划容量",23),
        o("terraform","批量启动环境改造",24),
        o("automation","自动化助手",30)],20)
    b.page(25,"本次批量操作",f"符合条件并已提交处理的目标数    {show(COUNT)}\n\n清障按障碍计数，其余按殖民地计数。环境改造的进度请在星球界面查看。",
           [o("planets","返回星球与方舟",20)],20)
    def confirm(num,key,title,detail,back,unit="个殖民地",guard=""):
        b.confirm(num,title,f"当前符合条件    {show(COUNT)} {unit}\n\n"+detail+"\n\n"+RULES,back,
                  "aqp_"+key+"_run = yes",25,check(COUNT,"> 0")+" "+guard,
                  immediate="aqp_"+key+"_preview = yes")
    cond="is_blocker = yes OR = { "+" ".join(
        f"AND = {{ is_deposit_type = d_{d} root = {{ has_technology = tech_{tech} }} }}" for d,tech in BLOCKERS.items())+" }"
    single_planets(b,cond)
    scan(b,"blockers",cond,"clear_blocker = yes",deposits=True)
    confirm(21,"blockers","确认批量清障",BLOCK_NOTE,26,"个障碍")
    opts=[]
    for n in range(1,11):
        key=f"ascend_{n}"
        scan(b,key,f"has_planetary_ascension_tier < {n}",f"set_planetary_ascension_tier = {n}",colonies=True)
        confirm(200+n,key,f"飞升至 {n} 级",f"免费将低于 {n} 级的自有殖民地补齐至 {n} 级。已有更高等级保持不变。包括方舟等船型殖民地。",22)
        opts.append(o(key,f"补齐至 {n} 级",200+n))
    b.page(22,"批量殖民地飞升","选择目标等级。仅提升未达到目标的殖民地，不消耗凝聚力。",opts,26)
    for ark in (False,True):
        page,base,unit=(27,250,"艘方舟") if ark else (23,220,"颗星球")
        opts=[]
        for i,n in enumerate(TIERS):
            key=("ark_district_" if ark else "district_")+str(n)
            body=init(TOTAL)+" "+change(TOTAL,n)+" "+apply_capacity(ark)
            scan(b,key,"",body,ark=ark)
            detail=(f"每艘方舟增加 {n} 点总区划容量，不改变区划类型。" if ark else
                    f"每颗星球增加 {n} 点总区划容量和相同数量的三类基础资源区划上限。")
            confirm(base+i,key,f"每{unit}扩容 +{n}",detail+"与单独扩容共用累计值。重复执行会叠加，无法撤销。",page,unit)
            opts.append(o(key,f"每{unit} +{n}",base+i))
        if ark:
            b.page(page,"批量方舟扩容","仅处理方舟。免费且永久增加总区划容量，不影响星球。",opts,23)
        else:
            opts.append(o("ark_districts","方舟扩容 →",27))
            b.page(page,"批量区划扩容","以下档位仅处理星球。要为方舟扩容，请选择「方舟扩容」。确认后免费、永久生效。",opts,26)
    opts=[]
    for i,(pc,name) in enumerate(CLIMATES.items()):
        key="terraform_"+pc
        condition=climate_rule(pc)
        scan(b,key,condition,"start_terraform_process = pc_"+pc)
        confirm(240+i,key,"改造为"+name+"星球","将所有符合条件的非首都普通宜居星球改造为"+name+"星球。使用脚本启动进程，中枢不另行扣费。可能改变宜居度、地块和人口表现。特殊星球和正在改造的星球会跳过。",24,guard=TECH)
        opts.append(o(key,name+"星球",240+i,allow=TECH))
    b.page(24,"批量环境改造","需要地表塑造与生态适应科技。仅在九种普通气候间转换。跳过首都、目标气候和正在改造的星球。\n\n此功能直接调用脚本启动改造，不复刻模组自定义的改造条件或费用。请先排除需要保留的星球。",opts,26)


def exclusions(b):
    text=""
    for suffix,enabled in (("exclude",False),("include",True)):
        key="aqp_"+suffix
        b.loc[key]="恢复参与批量殖民地管理" if enabled else "排除当前殖民地的批量管理"
        b.loc[key+"_desc"]="切换当前殖民地是否参加适用的批量管理和自动任务。仍可单独扩容。"
        test="has_planet_flag = aqp_excluded"
        if not enabled:
            test="NOT = { "+test+" }"
        op="remove" if enabled else "set"
        text+=f'''{key} = {{
 owned_planets_only = yes
 enactment_time = 0
 potential = {{ exists = colony {SUPPORTED} owner = {{ is_ai = no }} {test} }}
 allow = {{ exists = colony {SUPPORTED} owner = {{ is_ai = no }} }}
 effect = {{ {op}_planet_flag = aqp_excluded }}
 ai_weight = {{ weight = 0 }}
}}
'''
    return text


def climate_rule(pc):
    sources="OR = { "+" ".join("is_planet_class = pc_"+k for k in CLIMATES if k!=pc)+" }"
    return "is_capital = no is_terraforming = no root = { "+TECH+" } "+sources


def single_planets(b,blockers):
    o=b.opt
    target="event_target:aqp_selected"
    name=target_name(target)
    owned=SUPPORTED+" exists = colony is_owned_by = root is_occupied_flag = no"
    def valid(obj=target,extra=""):
        return f"exists = {obj} {obj} = {{ {owned} {extra} }}"
    def scoped(body):
        return target+" = { "+body+" }"
    eligible="carrier = { "+owned+" }"
    rail=Roster(b,20,"aqp","星球与方舟","星球或方舟","owned_colony",eligible,valid,"aqp_selected",701,700,carrier=True)
    rail.link("批量殖民地管理",26,24,134,240)
    for i,(label,page) in enumerate((("详情与批量参与",701),("区划扩容",None),("单独飞升",702),
                                     ("星球清障",705),("星球环境改造",703))):
        body=scoped(OPEN) if page is None else ""
        if page in (703,705):
            body=when(valid(extra="is_scope_type = planet"),route(page))+" else = { "+route(704)+" }"
            page=None
        rail.action(label,page,310+(i%2)*330,231+(i//2)*70,308,body=body)
    rail.link("自动化助手",30,640,371,308)
    rail.link("调整全帝国施工队列（含方舟造船）","auto_qol_military.3",310,427,638)
    note=b.label("planet_note","方舟造船和区划建设共用队列。常规清障与环境改造仅适用于星球。")
    rail.stats((("累计扩容",TOTAL),("飞升等级","trigger:has_planetary_ascension_tier")))
    rail.open(extra=text_box("planet_note",note,310,473,634,58))

    launch=when(valid(),scoped(OPEN))
    b.label("open_expansion","区划扩容")
    excluded="has_planet_flag = aqp_excluded"
    included="NOT = { "+excluded+" }"
    b.page(704,"仅适用于星球","方舟可单独扩容和飞升。特殊障碍可能关联起源或任务，请在方舟内处理。方舟无需环境改造。",[],20)
    planet=valid(extra="is_scope_type = planet")
    b.page(701,"殖民地管理",name+"\n\n中枢累计扩容    +"+show("aqp_view_total")+"\n\n批量参与设置同时影响自动清障和自动飞升。",[
        o("single_exclude","当前参与批量管理 · 点击排除",701,scoped("set_planet_flag = aqp_excluded"),valid(extra=included),valid(extra=included)),
        o("single_include","当前已排除 · 点击恢复参与",701,scoped("remove_planet_flag = aqp_excluded"),valid(extra=excluded),valid(extra=excluded)),
        ' option = { name = "auto_qol_manage_open_expansion" allow = { '+valid()+' } hidden_effect = { '+launch+' } }\n',
        o("single_ascend","殖民地飞升",702,allow=valid()),
        o("single_clear","清理常规障碍",705,allow=planet,trigger=planet),o("single_climate","环境改造",703,allow=planet,trigger=planet)],20,
        setv("aqp_view_total",0)+" "+when(valid(extra="is_variable_set = "+TOTAL),scoped("root = { "+setv("aqp_view_total","prev."+TOTAL)+" }")))
    can_clear="is_scope_type = planet NOT = { has_building = building_ranger_lodge }"
    deposits="every_deposit = { limit = { "+blockers+" } "
    preview=setv("aqp_single_count",0)+" "+when(valid(extra=can_clear),scoped(deposits+"root = { "+change("aqp_single_count",1)+" } }"))
    b.confirm(705,"确认单星清障",name+"\n符合条件的障碍    "+show("aqp_single_count")+"\n\n"+BLOCK_NOTE,20,
              scoped(deposits+"clear_blocker = yes }"),allow=valid(extra=can_clear)+" "+check("aqp_single_count","> 0"),immediate=preview)
    opts=[]
    for n in range(1,11):
        cond=valid(extra=f"has_planetary_ascension_tier < {n}")
        opts.append(o(f"single_tier_{n}",f"提升至 {n} 级",710+n,allow=cond))
        b.confirm(710+n,"确认单独飞升",name+f"\n\n免费提升至 {n} 级。",702,scoped(f"set_planetary_ascension_tier = {n}"),20,allow=cond)
    b.page(702,"单独飞升",name+"\n\n只提升当前殖民地，已有等级不会降低。",opts,20)
    opts=[]
    for i,(pc,label) in enumerate(CLIMATES.items()):
        cond=valid(extra="is_scope_type = planet "+climate_rule(pc))
        opts.append(o("single_"+pc,label+"星球",730+i,allow=cond))
        b.confirm(730+i,"确认单星环境改造",name+"\n\n启动改造为"+label+"星球。中枢不另扣费，可能改变宜居度和地块。",703,
                  scoped("start_terraform_process = pc_"+pc),20,allow=cond)
    b.page(703,"单星环境改造",name+"\n\n需要地表塑造和生态适应科技。仅支持未在改造中的非首都普通宜居星球。",opts,20)

