"""Diplomatic opinion towards the player. Keep each counterpart's history separate."""
from management_rail import Roster
from build_military_gui import text_box
from management_ui import target_name, setv, change, check, init, show, when

FLAT, RATE, CAP = "aqd_flat", "aqd_rate", "aqd_cap"
EARNED, PERSONAL = "aqd_earned@root", "aqd_personal@root"
TARGET = "event_target:aqd_partner"
FALLEN = "OR = { is_country_type = fallen_empire is_country_type = awakened_fallen_empire }"
INCLUDE = "has_country_flag = aqd_include_fallen"
CONNECTED = "has_communications = root NOT = { is_same_value = root }"


def eligible(player, *, personal=False):
    # Monthly events use ROOT for the player. Opinion triggers use FROM.
    special = FALLEN if personal else f"AND = {{ {FALLEN} {player} = {{ {INCLUDE} }} }}"
    return "OR = { is_country_type = default "+special+" }"


CONTACT = eligible("root",personal=True)+" "+CONNECTED
GLOBAL_CONTACT = eligible("root")+" "+CONNECTED
FILTER = "OR = { root = { NOT = { has_country_flag = aqd_fallen_only } } "+FALLEN+" }"
SETUP = " ".join((init(FLAT),init(RATE),init(CAP,200)))
TOTAL = "固定评价    "+show(FLAT)+"\n每月变化    "+show(RATE)+"\n累计范围    ±"+show(CAP)


def valid(target=TARGET):
    return f"exists = {target} {target} = {{ {CONTACT} }}"


def clamp(key,lo,hi):
    return when(check(key,"< "+str(lo)),setv(key,lo))+" "+when(check(key,"> "+str(hi)),setv(key,hi))


def scoped(body):
    return TARGET+" = { "+body+" }"


def opinion_files(b):
    # Vanilla triggered opinions evaluate on the country forming the opinion.
    # FROM is the country being evaluated. Pair variables are keyed by FROM.
    opinions=[]
    values=[]
    for key,title in (("flat","中枢外交 · 固定评价"),("earned","中枢外交 · 累计评价"),("personal","中枢外交 · 单国调整")):
        name="triggered_opinion_aqd_"+key
        b.loc[name]=title
        var="aqd_"+key+("" if key=="flat" else "@from")
        score="aqd_"+key+"_value"
        active="is_variable_set = "+var+" NOT = { "+check(var,"= 0")+" }"
        source=""
        if key=="flat":
            active="from = { "+active+" }"
            source="from."
        values.append(f"{score} = {{ base = 0 modifier = {{ is_variable_set = {var} add = {var} }} }}\n")
        opinions.append(f"""{name} = {{
 trigger = {{
  {eligible("from",personal=key=="personal")}
  from = {{ is_ai = no }}
  {active}
  NOT = {{ is_same_value = from }}
  has_communications = from
 }}
 opinion = {{
  base = 0
  modifier = {{ always = yes add = {source}value:{score} }}
 }}
}}
""")
    return {"common/opinion_modifiers/auto_qol_diplomacy.txt":"\n".join(opinions),
            "common/script_values/auto_qol_diplomacy.txt":"\n".join(values)}


def build(b):
    o=b.opt
    # The limit is symmetric. Lowering it also trims saved scores for former contacts.
    bounds=setv("aqd_low",0)+" "+change("aqd_low",CAP,"subtract")
    limit=clamp(EARNED,"root.aqd_low","root."+CAP)
    b.effects["aqd_trim"]=bounds+" every_country = { limit = { is_variable_set = "+EARNED+" } "+limit+" }"
    b.effects["aqd_month"]=bounds+" every_relation = { limit = { "+GLOBAL_CONTACT+" } "+init(EARNED)+" "+change(EARNED,"root."+RATE)+" "+limit+" }"
    b.pulse(901,"is_variable_set = "+RATE+" NOT = { "+check(RATE,"= 0")+" } "+check(CAP,"> 0"),"aqd_month = yes")
    clear="every_country = { limit = { is_variable_set = "+EARNED+" } clear_variable = "+EARNED+" }"
    b.effects["aqd_reset"]=" ".join((setv(FLAT,0),setv(RATE,0),setv(CAP,200),"remove_country_flag = aqd_include_fallen",clear,
        "every_country = { limit = { is_variable_set = "+PERSONAL+" } clear_variable = "+PERSONAL+" }"))
    b.confirm(608,"清空累计评价","清除所有国家对你的中枢累计评价。固定评价、单国调整和月变化保持不变，下月可重新累计。",611,clear)
    b.confirm(609,"关闭并清空独立评价","清除中枢固定、累计和单国评价。每月变化归零，累计范围恢复为 ±200，关闭失落与觉醒帝国的全局开关。保留原版外交、特使任务和其他模组的评价。",611,"aqd_reset = yes")

    # Read the two scores through a temporary variable on the selected country.
    # Copying via prev avoids a cross-scope lookup with two different suffixes.
    snapshot=[]
    for var,display in ((EARNED,"aqd_view_earned"),(PERSONAL,"aqd_view_personal")):
        snapshot += [setv(display,0),when(valid(),scoped(when("is_variable_set = "+var,
            setv("aqd_read",var)+" root = { "+setv(display,"prev.aqd_read")+" } clear_variable = aqd_read")))]
    b.effects["aqd_read_partner"]="\n".join(snapshot)
    detail=target_name(TARGET)+" 对我国的中枢评价\n\n全局设置\n"+TOTAL+"\n该国累计    "+show("aqd_view_earned")+"\n单国调整    "+show("aqd_view_personal")
    b.page(607,"单国评价",detail+"\n\n失落与觉醒帝国的全局开关关闭时，仅单国调整生效，累计值保留。评价不会解除原版外交限制。",[
        o("individual","调整该国对我国的评价",605,setv("aqd_draft_personal","aqd_view_personal"),valid()),
        o("clear_one","清空该国累计评价",610,allow=valid())],600,"aqd_read_partner = yes")
    b.confirm(610,"清空该国累计评价","仅清除 "+target_name(TARGET)+" 对我国的中枢累计评价。若该国参与全局调整，下月会继续累计。",607,
              scoped(setv(EARNED,0)),allow=valid())

    rail=Roster(b,600,"aqd","外交管理","国家","relation",CONTACT+" "+FILTER,valid,"aqd_partner",607,604)
    rail.link("全局评价设置",611,24,134,240)
    rail.action("查看单国评价",607,310,231,308,body="aqd_read_partner = yes")
    rail.action("调整单国评价",605,640,231,308,body="aqd_read_partner = yes "+setv("aqd_draft_personal","aqd_view_personal"))
    rail.action("清空该国累计评价",610,310,293,308)
    rail.link("特使与关系","auto_qol_military.67",640,293,308)
    rail.link("只列失落与觉醒帝国",600,310,369,308,"set_country_flag = aqd_fallen_only "+rail.restart,
              "any_relation = { "+FALLEN+" "+CONNECTED+" }")
    rail.link("列出全部外交对象",600,640,369,308,"remove_country_flag = aqd_fallen_only "+rail.restart)
    rail.link("固定评价、每月变化与累计范围",611,310,448,638,style="button")
    note=b.label("dip_note","筛选名单只影响显示。失落与觉醒帝国是否参与全局调整，可在全局评价设置中切换。")
    rail.stats((("已存累计评价",EARNED),("单国调整",PERSONAL)))
    rail.open(SETUP,"remove_country_flag = aqd_fallen_only",text_box("dip_note",note,310,503,640,56))

    opts=[]
    settings=[
        (601,"flat","固定评价",FLAT,-500,500,"所有符合条件的国家立即获得相同调整。",setv(FLAT,"aqd_draft_flat")),
        (602,"rate","每月评价变化",RATE,-20,20,"每个国家从建立通讯后独立累计。正数改善，负数恶化。设为零暂停，保留已累计的评价。",setv(RATE,"aqd_draft_rate")),
        (603,"cap","累计范围",CAP,0,500,"同时限制累计评价的正负幅度。降低范围会立即截断已有累计值，调高不会恢复。设为零清空累计值。",setv(CAP,"aqd_draft_cap")+" aqd_trim = yes"),
        (605,"personal","单国调整","aqd_view_personal",-500,500,"只改变所选国家对我国的评价，与固定和累计评价叠加。设为零移除单国调整。",scoped(setv(PERSONAL,"root.aqd_draft_personal"))),
    ]
    for page,key,title,current,lo,hi,note,commit in settings:
        individual=key=="personal"
        draft="aqd_draft_"+key
        if not individual:
            opts.append(o("edit_"+key,title+"    "+show(current),page,setv(draft,current)))
        actions=[]
        for n in ((1,2,5,10) if key=="rate" else (1,5,25,100)):
            for sign,op in (("−","subtract"),("+","change")):
                actions.append(o(f"dip_{op}_{n}",sign+str(n),page,change(draft,n,op)+" "+clamp(draft,lo,hi)))
        back=607 if individual else 611
        actions += [o("dip_zero","计划归零",page,setv(draft,0)),
                    o("dip_commit_"+key,"确认设置    "+show(draft),back,commit,valid() if individual else "")]
        heading=(target_name(TARGET)+"\n\n" if individual else "")
        b.page(page,title,heading+f"当前    {show(current)}\n计划    {show(draft)}\n范围    {lo} 至 {hi}\n\n"+note,actions,back)
    opts += [o("fallen_on","失落与觉醒帝国 · 全局调整已关闭，点击开启",611,"set_country_flag = aqd_include_fallen",
               trigger="NOT = { "+INCLUDE+" }",tip="启用固定评价和每月变化，并恢复已保存的累计评价。单国调整始终独立生效。"),
             o("fallen_off","失落与觉醒帝国 · 全局调整已开启，点击关闭",611,"remove_country_flag = aqd_include_fallen",
               trigger=INCLUDE,tip="暂停累计，停用固定和累计评价。保留累计值与单国调整。"),
             o("clear_earned","清空所有累计评价",608),o("dip_reset","关闭并清空独立评价",609),
             o("envoy_tools","特使名额、改善、损害与信任", "auto_qol_military.67"),
             o("dip_bonuses","外交权重与情报","auto_qol_military.61")]
    b.page(611,"全局评价设置",TOTAL+"\n\n无需特使。固定和累计评价默认仅影响已建立通讯的普通帝国。可另行纳入失落与觉醒帝国。\n\n单国调整始终独立生效。关闭全局开关会保留这两类帝国的累计值，重新开启后恢复。原版外交限制仍然有效。",opts,600,immediate=SETUP)

