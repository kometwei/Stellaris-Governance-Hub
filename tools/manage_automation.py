"""Opt-in monthly dispatcher. Keep manual previews independent of background runs."""
from management_ui import setv, change, check, init, when, show
from manage_planets import BLOCK_NOTE, RULES, COUNT
from build_megastructure_office import RESOURCES as MEGA_COSTS

INTERVAL = "aqa_interval"
TICKS = "aqa_ticks"
TIER = "aqa_tier"
SETUP = " ".join((init(INTERVAL,1),init(TICKS),init(TIER),init("aqa_last_mega"),
                  init("aqa_last_clear"),init("aqa_last_ascend")))


def preserve(keys, action):
    save = [init(k)+" "+setv("aqa_saved_"+k,k) for k in keys]
    restore = [setv(k,"aqa_saved_"+k) for k in keys]
    return "\n".join(save+[action]+restore)


def build(b):
    o=b.opt
    opts=[]
    runs=[]
    guards=[]
    def flag(k):
        return "has_country_flag = aqa_"+k
    def toggle(key,name,num,note,effect):
        active=flag(key)
        guards.append(active)
        runs.append(when(active,effect))
        opts.extend([o(key+"_on",name+"    关闭中 · 开启",num,trigger="NOT = { "+active+" }"),
                     o(key+"_off",name+"    已开启 · 关闭",30,"remove_country_flag = aqa_"+key,trigger=active)])
        b.confirm(num,"开启"+name+"？",note+"\n\n开启后每个周期都会执行，直到手动关闭。",30,"set_country_flag = aqa_"+key,label="确认开启")

    paused=flag("paused")
    supply="has_country_flag = aqr_has_floor NOT = { "+paused+" }"
    guards.append(supply)
    runs.append(when(supply,"aqr_supply = yes"))
    opts.extend([o("pause","库存保底    按设置执行 · 暂停",30,"set_country_flag = aqa_paused",trigger="NOT = { "+paused+" }"),
                 o("resume","库存保底    已暂停 · 恢复",30,"remove_country_flag = aqa_paused",trigger=paused)])
    toggle("clear","自动清障",32,BLOCK_NOTE+"\n\n"+RULES,
           preserve([COUNT],"aqp_blockers_run = yes "+setv("aqa_last_clear",COUNT)))
    keys=["aqm_"+k for k in ("family","found","ready","failed","used","price_skipped")]+["aqm_total_"+r for r in MEGA_COSTS]
    b.effects["aqa_upgrade"]=preserve(keys,setv("aqm_family",0)+" set_country_flag = aqm_execute auto_qol_mega_scan = yes "+setv("aqa_last_mega","aqm_ready"))
    toggle("mega","自动升级巨构",33,"对巨构工程署支持的全部系列，按工程署的资源和并行额度检查启动下一阶段。会实际消耗库存，不预留保底，也不逐项询问。施工完成后，下个周期可继续升级。关闭不会取消已启动的工程。","aqa_upgrade = yes")
    active=check(TIER,"> 0")
    guards.append("AND = { is_variable_set = "+TIER+" "+active+" }")
    opts.extend([o("tier","自动飞升    目标 "+show(TIER)+" 级 · 设置",34),
                 o("tier_stop","关闭自动飞升",30,setv(TIER,0),trigger=active)])
    tiers=[]
    actions=[]
    for n in range(1,11):
        tiers.append(o("tier_"+str(n),f"维持 {n} 级",260+n))
        b.confirm(260+n,"开启自动飞升",f"每个周期免费将低于 {n} 级的殖民地补齐至 {n} 级，包含方舟和新殖民地。关闭不会回退等级。\n\n"+RULES,34,setv(TIER,n),30)
        actions.append(when(check(TIER,"= "+str(n)),f"aqp_ascend_{n}_run = yes"))
    runs.append(when(active,preserve([COUNT],"\n".join(actions)+"\n"+setv("aqa_last_ascend",COUNT))))
    b.page(34,"自动飞升","星球和方舟共用目标等级。可单独排除，已有更高等级保持不变。",tiers,30)
    opts.extend([o("interval","执行周期    每 "+show(INTERVAL)+" 个月 · 调整",31),
                 o("stock_settings","管理资源与保底",1),o("planet_settings","星球与方舟",20),
                 o("mega_office","巨构工程署","auto_qol_mega.1"),o("training","领袖培养",40)])
    b.page(31,"执行周期","所有助手任务共用一个周期。从下一次月度检查重新计时。额外月收入始终按月生效。",
           [o(f"period_{n}",f"每 {n} 个月",30,setv(INTERVAL,n)+" "+setv(TICKS,0)) for n in (1,3,6,12)],30)
    b.page(30,"自动化助手","默认没有任务。库存保底仅对设置了正数的资源生效，零级表示自动飞升关闭。\n\n每轮依次补给、清障、升级巨构、飞升。巨构可能消耗刚补足的库存。\n\n各任务最近一次执行\n清除障碍    "+show("aqa_last_clear")+"\n启动巨构    "+show("aqa_last_mega")+"\n提升飞升    "+show("aqa_last_ascend"),opts,immediate=SETUP,max_visible=10)
    b.effects["aqa_run"]="\n".join(runs)
    b.pulse(900,"OR = { AND = { "+guards[0]+" } "+" ".join(guards[1:])+" }",
            SETUP+" "+change(TICKS,1)+" "+when(check(TICKS,">= "+INTERVAL),setv(TICKS,0)+" aqa_run = yes"))
