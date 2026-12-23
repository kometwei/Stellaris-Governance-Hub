"""Pick leaders by event target. Recheck ownership on every mutation."""
from management_rail import Roster
from build_military_gui import text_box
from management_ui import target_name, setv, change, check, show

CLASSES = {"commander":"指挥官","scientist":"科学家","official":"行政官"}
OWN = "is_owned_by = root is_pool_leader = no OR = { "+" ".join("leader_class = "+c for c in CLASSES)+" }"
SELECT = "event_target:aql_selected"
NAME = target_name(SELECT)
TRAITS = (
    ("adaptable","","stubborn stubborn_2"),
    ("bureaucrat","trait_is_crisis_faction_check = no",""),
    ("meticulous","leader_class = scientist is_ruler = no","carefree carefree_2 meticulous_2"),
    ("trickster","leader_class = commander","unyielding reckless reckless_2"),
)


def valid(target=SELECT, extra=""):
    return f"exists = {target} {target} = {{ {OWN} {extra} }}"


def build(b):
    o=b.opt
    rail=Roster(b,40,"aql","领袖培养","领袖","owned_leader",OWN,valid,"aql_selected",42,41)
    rail.link("批量培养",54,24,134,240)
    for i,(label,target) in enumerate((("个人详情与不朽",42),("提升等级",43),("调整年龄",44),
                                       ("授予特质",45),("清除负面特质",46))):
        rail.action(label,target,310+(i%2)*330,231+(i//2)*70,308)
    rail.link("按职业批量培养",54,640,371,308)
    note=b.label("training_note","仅列出本国在职领袖。修改前可核对姓名，批量操作另行确认。")
    rail.stats((("基础等级","trigger:has_base_skill"),("年龄","trigger:leader_age")))
    rail.open(extra=text_box("training_note",note,310,473,634,50))
    opts=[]
    def confirm(num,title,note,back,body,cond=""):
        b.confirm(num,title,NAME+"\n\n"+note,back,SELECT+" = { "+body+" }",allow=valid(extra=cond))
    single=[o("level","提升等级",43,allow=valid()),o("age","调整年龄",44,allow=valid()),
            o("traits","授予特质",45,allow=valid()),o("clean","移除全部负面特质",46,allow=valid()),
            o("immortal","赋予不朽",47,allow=valid(extra="is_immortal = no")),
            o("mortal","撤销中枢赋予的不朽",48,allow=valid(extra="has_leader_flag = aql_immortal"))]
    b.page(42,"个人培养",NAME+"\n\n每次只修改当前领袖。领袖离职或转属后，请返回重新选择。年龄和特质变更无法一键撤销。",single,40)
    confirm(46,"清除负面特质","移除游戏判定的所有负面特质，可能包含特殊或模组特质。无法撤销。",42,"remove_trait = all_negative")
    confirm(47,"赋予不朽","免于自然老死，仍可能因事件等原因死亡。",42,"set_immortal = yes set_leader_flag = aql_immortal","is_immortal = no")
    confirm(48,"撤销不朽","移除脚本不朽。物种固有不朽保留。其他来源后来赋予的脚本不朽也可能被移除，高龄领袖可能死亡。",42,"set_immortal = no remove_leader_flag = aql_immortal","has_leader_flag = aql_immortal")
    levels=[]
    for n in range(2,11):
        cond=f"has_base_skill < {n}"
        levels.append(o(f"level_{n}",f"提升至 {n} 级",300+n,allow=valid(extra=cond)))
        confirm(300+n,"提升等级",f"直接将基础等级设为 {n} 级。",43,f"set_skill = {n}",cond)
    b.page(43,"提升等级",NAME+"\n\n只提升基础等级，不降低已有等级。",levels,42)
    ages=[]
    for age in (20,30,40,60):
        ages.append(o(f"age_{age}",f"设为 {age} 岁",320+age,allow=valid()))
        confirm(320+age,"调整年龄",f"直接改为 {age} 岁。请留意该物种的正常寿命。",44,f"set_age = {age}")
    b.page(44,"调整年龄",NAME+"\n\n按实际岁数设置，不按物种寿命换算。",ages,42)
    traits=[]
    for i,(key,cond,exclude) in enumerate(TRAITS):
        cond+=" NOR = { "+" ".join("has_trait = leader_trait_"+t for t in [key]+exclude.split())+" }"
        label="$leader_trait_"+key+"$"
        traits.append(o("trait_"+key,label,400+i,allow=valid(extra=cond)))
        confirm(400+i,"授予特质","直接授予「"+label+"」。不消耗升级机会，可能超出正常特质数量。",45,"add_trait = leader_trait_"+key,cond)
    b.page(45,"授予特质",NAME+"\n\n提供四项常用原版特质。已拥有、职业不符或与已知原版特质冲突时不可选。请自行核对其他模组的限制。",traits,42)
    for i,(kind,title) in enumerate([("all","全部领袖")]+list(CLASSES.items())):
        page=50+i
        opts.append(o("batch_"+kind,"批量培养 · "+title,page))
        actions=[]
        for j in range(10):
            num=500+i*10+j
            cond=OWN+(" leader_class = "+kind if i else "")
            if j:
                cond+=f" has_base_skill < {j+1}"
            label=f"补齐至 {j+1} 级" if j else "移除全部负面特质"
            effect=f"set_skill = {j+1}" if j else "remove_trait = all_negative"
            scan="every_owned_leader = { limit = { "+cond+" } "
            actions.append(o(f"batch_{i}_{j}",label,num))
            note="仅提升低于目标的领袖。" if j else "按领袖计数，包括没有负面特质的领袖。特殊及模组负面特质也可能被移除。"
            b.confirm(num,title+" · "+label,"当前范围    "+show("aql_count")+" 人\n\n"+note+"确认时会重新检查范围。无法一键撤销。",page,
                      scan+effect+" }",allow=check("aql_count","> 0"),
                      immediate=setv("aql_count",0)+" "+scan+"root = { "+change("aql_count",1)+" } }")
        b.page(page,"批量培养 · "+title,"包含符合职业条件的在职统治者。选择操作后核对人数。",actions,54)
    b.page(54,"批量培养","管理本国在职指挥官、科学家和行政官，跳过招募池。可单独修改年龄、不朽和特质，也可按职业批量提级或清理负面特质。",opts,40)

