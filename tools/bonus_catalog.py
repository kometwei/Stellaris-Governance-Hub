"""Additional country bonuses. Values in saves are display units."""
from dataclasses import dataclass, replace
from ark_scope import ARK

PERCENT = (10, 25, 50, 100, 200, 1000)
SPEED = (50, 100, 200, 500, 1000, 2000)
SMALL = (1, 2, 3, 5, 10, 20)
POINTS = (1, 5, 10, 25, 50, 100)
REDUCTION = (1, 5, 10, 20, 50, 90)
STATIC = "common/static_modifiers/auto_qol_extended_bonuses.txt"
PULSE = "common/on_actions/auto_qol_shipyard_capacity.txt"


@dataclass(frozen=True)
class Bonus:
    page: str
    title: str
    modifiers: str
    steps: tuple = PERCENT
    unit: str = "%"
    cap: int = 0
    tip: str = ""
    reduction: bool = False
    minimum: int = 0

    @property
    def factor(self):
        if self.reduction:
            return "-0.01" if self.unit == "%" else "-1"
        return "0.01" if self.unit == "%" else "1"


# 1. Research and exploration.
EXTRA = {
    "research": Bonus("science", "科研速度", "all_technology_research_speed", tip="同时调整物理、社会和工程研究速度。"),
    "alternatives": Bonus("science", "科技备选数量", "num_tech_alternatives_add", SMALL, "", tip="增加抽取科技时的备选数量。可用数量仍受科技池限制。"),
    "survey": Bonus("science", "科研船调查速度", "science_ship_survey_speed", SPEED),
    "anomaly": Bonus("science", "异常现象研究速度", "ship_anomaly_research_speed_mult", SPEED),
    "archaeology": Bonus("science", "考古遗址发掘速度", "ship_archaeological_site_excavation_speed_mult", SPEED, tip="提高发掘速度，线索与难度规则不变。"),
    "rift": Bonus("science", "星界裂隙探索速度", "country_astral_rift_speed_mult", SPEED, tip="仅影响可探索的星界裂隙，不解锁相关内容。"),
}

# 2. Governance. Use the three class caps explicitly.
EXTRA.update({
    "size_relief": Bonus("governance", "帝国规模惩罚减免", "empire_size_penalty_mult", POINTS, cap=100, reduction=True, tip="降低规模带来的惩罚，帝国规模本身不变。"),
    "edict_fund": Bonus("governance", "法令经费", "country_edict_fund_add", (10, 25, 50, 100, 500, 1000), ""),
    "agenda": Bonus("governance", "内阁议程推进速度", "council_agenda_progress_speed"),
    "leader_slots": Bonus("governance", "各类领袖容量", "country_scientist_cap_add country_commander_cap_add country_official_cap_add", SMALL, "", tip="科学家、指挥官、行政官的容量各增加所示数量。不会任命领袖或改变内阁席位。"),
    "leader_xp": Bonus("governance", "领袖经验获取", "species_leader_exp_gain", tip="可与领袖管理中的内阁专注协议叠加。"),
    "influence": Bonus("governance", "每月影响力", "country_base_influence_produces_add", SMALL, ""),
})

# 3. Fleets and starbases. Only shipyard_slots is applied locally.
EXTRA.update({
    "base_slots": Bonus("bases", "恒星基地数量上限", "country_starbase_capacity_add", POINTS, ""),
    "shipyard_slots": Bonus("bases", "基地船坞并行造船数量", "starbase_shipyard_capacity_add", SMALL, "", tip="每座装有普通船坞模块的主恒星基地增加这些并行名额，每座只计算一次。调整时立即更新，新建或改造的基地按月同步。巨型船坞和轨道环除外。方舟使用共享队列，请到「星球与经济」调整「星球与方舟额外施工队列」。"),
    "sublight": Bonus("bases", "亚光速航速", "ship_speed_mult"),
    "jump_relief": Bonus("bases", "跃迁冷却缩减", "ship_jumpdrive_cooldown_mult", REDUCTION, cap=90, reduction=True),
    "upkeep_relief": Bonus("bases", "舰船维护费减免", "ships_upkeep_mult", REDUCTION, cap=90, reduction=True),
    "platform_slots": Bonus("bases", "防御平台容量", "starbase_defense_platform_capacity_add", POINTS, ""),
})

# 4. Stellaris 4.6 exposes one general assembly multiplier. Split the two
# station economies and put them in the two free engineering card slots.
EXTRA.update({
    "growth": Bonus("population", "人口自然增长速度", "logistic_growth_mult", tip="调整自然增长倍率，仍需满足人口增长条件。"),
    "assembly": Bonus("population", "人口组装速度", "planet_pop_assembly_mult", tip="统一调整已有组装能力的效率，适用于可组装的人口。不会凭空提供组装来源。"),
    "stability": Bonus("population", "星球稳定度", "planet_stability_add", POINTS, "", 100),
    "habitability": Bonus("population", "宜居度", "pop_environment_tolerance", POINTS, cap=100, tip="按百分点调整，仍受物种与星球的宜居度限制。"),
    "storage": Bonus("population", "资源储存上限", "country_resource_max_add", (1000, 5000, 10000, 50000, 100000, 500000), "", tip="增加通用库存容量。独立上限资源仍按游戏规则处理，可与其他仓储修正叠加。"),
    "mining_stations": Bonus("mega", "采矿站产出", "station_gatherers_produces_mult"),
    "research_stations": Bonus("mega", "研究站产出", "station_researchers_produces_mult"),
})


# Additional categories share the existing per-country save and preset model.
def discount(page, title, modifier):
    return Bonus(page, title, modifier, REDUCTION, cap=90, reduction=True)


EXTRA.update({
    "envoys": Bonus("envoy", "额外特使名额", "envoys_add", SMALL, "", 50, "仅限制中枢额外提供的名额。原版和其他模组提供的名额仍可叠加。"),
    "weight": Bonus("diplomacy", "外交权重", "diplo_weight_mult"),
    "relations": Bonus("envoy", "改善关系效率", "envoy_improve_relations_mult", minimum=-100, tip="需要派遣特使改善关系。负值减慢改善。要主动降低评价，请指派特使损害关系。"),
    "harm": Bonus("envoy", "损害关系效率", "envoy_harm_relations_mult", minimum=-100, tip="需要派遣特使损害关系。正值加快关系恶化，负值减慢恶化。"),
    "trust": Bonus("envoy", "信任增长", "country_trust_growth", minimum=-100, tip="调整已有信任来源的增长速度。无特使的独立评价在首页「外交管理」中设置。"),
    "contact": Bonus("diplomacy", "首次接触速度", "first_contact_speed_mult"),
    "intelligence": Bonus("diplomacy", "加密与破译", "intel_encryption_add intel_decryption_add", SMALL, "", tip="加密和破译各增加所示点数。"),
    "trade": Bonus("commerce", "岗位贸易产出", "planet_jobs_trade_produces_mult"),
    "market": Bonus("commerce", "市场交易费减免", "country_trade_fee", (1,2,5,10,20,30), cap=30, reduction=True, tip="按百分点降低手续费，实际费率受游戏下限约束。"),
    "unity_jobs": Bonus("commerce", "岗位凝聚力产出", "planet_jobs_unity_produces_mult"),
    "monthly_unity": Bonus("commerce", "每月凝聚力", "country_base_unity_produces_add", (10,50,100,500,1000,5000), ""),
    "traditions": discount("commerce", "传统花费减免", "tradition_cost_mult"),
    "edicts": discount("commerce", "法令维护费减免", "edicts_upkeep_mult"),
    "lifespan": Bonus("training", "领袖寿命（年）", "leader_lifespan_add", POINTS, ""),
    "initial_skill": Bonus("training", "领袖初始等级", "leader_initial_skill", (1,2,3,5), "", 9, tip="影响新领袖，已有领袖可从首页「领袖培养」单独调整。"),
    "choices": Bonus("training", "特质备选数量", "leader_trait_selection_options_add", SMALL, "", 20),
    "negative": Bonus("training", "负面特质上限减免", "negative_traits_country", (1,2,3,5), "", 10, "减少可获得的负面特质数量，不移除已有特质。", True),
    "recruit": discount("training", "领袖招募费减免", "leaders_cost_mult"),
    "leader_cost": discount("training", "领袖维护费减免", "leaders_upkeep_mult"),
    "housing": Bonus("civic", "住房容量", "planet_housing_mult"),
    "amenities": Bonus("civic", "舒适度", "planet_amenities_mult planet_amenities_no_happiness_mult"),
    "crime": Bonus("civic", "犯罪与反常度减免", "planet_crime_add planet_crime_no_happiness_add", POINTS, "", 100, reduction=True),
    "happiness": Bonus("civic", "人口幸福度", "pop_happiness", POINTS, cap=100),
    "migration": Bonus("mobility", "失业人口自动迁出", "planet_resettlement_unemployed_mult", cap=1000, minimum=-100, tip="调节符合条件的失业人口自动迁往其他殖民地的几率。"),
    "destination": Bonus("mobility", "境内人口迁入吸引力", "planet_resettlement_unemployed_destination_mult", cap=1000, minimum=-100, tip="调整本国殖民地作为失业人口迁移目的地的权重。各星球同时调整，实际分布仍受住房、岗位与宜居度影响。"),
    "refugees": Bonus("mobility", "难民吸引力", "refugee_attraction", cap=1000, minimum=-100, tip="调整本国在合资格接收国中的相对权重。原版倍率最低为 0.01。完全拒收请使用难民政策。"),
    "resettle": discount("civic", "强制迁移费用减免", "country_resettlement_cost_mult"),
    "building_cost": discount("costs", "建筑建造费减免", "planet_buildings_cost_mult"),
    "building_upkeep": discount("costs", "建筑维护费减免", "planet_buildings_upkeep_mult"),
    "district_cost": discount("costs", "区划建造费减免", "planet_districts_cost_mult"),
    "district_upkeep": discount("costs", "区划维护费减免", "planet_districts_upkeep_mult"),
    "station_cost": discount("costs", "空间站建造费减免", "stations_cost_mult"),
    "base_cost": discount("costs", "基地升级费减免", "starbase_upgrade_cost_mult"),
})


# Nomad entries are appended to preserve the order of existing summaries.
# Waystation construction, level upgrades and modules use distinct categories.
EXTRA.update({
    "ark_harvest": Bonus("nomad", "方舟采集产出", "arkship_harvest_resources_produces_mult",
        minimum=-90, tip="调整原版收割行动获得的资源。采矿站、岗位产出与采集用时保持不变。"),
    "nomad_contract": Bonus("nomad", "游牧合约贸易奖励", "nomadic_contract_value_mult",
        minimum=-90, tip="调整按原版合约价值计算的贸易奖励。固定奖励和其他资源按合约规则结算。"),
    "logistics_limit": Bonus("nomad", "后勤船数量上限", "nomadic_constructor_limit_add", SMALL, "",
        tip="在科技和驿道等来源之外增加普通后勤船名额。仍需满足建造条件。"),
    "logistics_cargo": Bonus("nomad", "后勤船货舱容量",
        "shipsize_nomads_constructor_stockpile_capacity_mult shipsize_nomads_engineer_vessel_stockpile_capacity_mult",
        tip="提高两种原版后勤船的资源装载容量。帝国库存上限保持不变。"),
    "ark_speed": Bonus("nomad", "方舟建造速度", " ".join(
        f"megastructure_{kind}_arkship_megastructure_build_speed_mult" for kind in ("civilian","science","military")),
        SPEED, minimum=-90, tip="影响民用、科研和军事方舟的新建工程。舰体升级、方舟内部施工和普通造船各自计算。"),
    "ark_upgrade": Bonus("nomad", "方舟升级费减免", "starbase_arkship_upgrades_cost_mult",
        REDUCTION, cap=90, reduction=True, minimum=-100,
        tip="调整方舟模块与系统费用，并在方舟基地单独调整舰体升级费用。新方舟按月同步。可与通用基地升级减免叠加，仍受最低费用限制。"),
    "waystation_cost": Bonus("nomad", "驿站建设费减免",
        "megastructures_waystations_cost_mult starbase_waystations_cost_mult starbase_waystations_modules_cost_mult",
        REDUCTION, cap=90, reduction=True, minimum=-100,
        tip="覆盖原版驿站新建、站体升级和驿站专属模块。使用普通基地费用类别的设施仍按原规则计费。"),
    "waystation_upkeep": Bonus("nomad", "驿站维护费减免",
        "starbase_waystations_upkeep_mult starbase_waystations_modules_upkeep_mult",
        REDUCTION, cap=90, reduction=True, minimum=-100,
        tip="调整驿站本体与专属模块维护费。驿道条约的外交维护费保持不变。"),
})


# Preserve existing positive ranges. Avoid negative capacities, storage, counts
# and cooldowns. Leave a margin on speed, output and upkeep multipliers.
for keys, lower in (
    ("growth assembly weight stability habitability happiness", -100),
    ("research survey anomaly archaeology rift agenda leader_xp contact sublight "
     "mining_stations research_stations trade unity_jobs housing amenities", -90),
    ("building_cost building_upkeep district_cost district_upkeep station_cost "
     "base_cost recruit leader_cost edicts traditions resettle upkeep_relief", -100),
):
    for key in keys.split():
        EXTRA[key] = replace(EXTRA[key], minimum=lower)


def ark_upgrade_effect(loc, static):
    # Vanilla charges hull tiers as starbase upgrades. Restrict that modifier
    # to each Ark's own mobile base. The module category is already Ark-only.
    for key, factor in (("qol_ark_hull_discount", "-0.01"), ("qol_ark_hull_surcharge", "0.01")):
        loc[key] = "星政中枢 · 方舟舰体升级费用"
        loc[key+"_desc"] = "仅作用于本方舟的基地升级费用。"
        static.append(f"{key} = {{\n starbase_upgrade_cost_mult = {factor}\n}}\n")
    return """auto_qol_sync_ark_hulls = {
 set_variable = { which = qol_ark_surcharge value = 0 }
 if = {
  limit = { check_variable = { which = qol_custom_ark_upgrade value < 0 } }
  subtract_variable = { which = qol_ark_surcharge value = qol_custom_ark_upgrade }
 }
 every_owned_colony = {
  limit = { carrier = { """+ARK+""" exists = starbase } }
  carrier = {
   starbase = {
    remove_modifier = qol_ark_hull_discount
    remove_modifier = qol_ark_hull_surcharge
    if = {
     limit = { owner = { check_variable = { which = qol_custom_ark_upgrade value > 0 } } }
     add_modifier = { modifier = qol_ark_hull_discount days = 40 multiplier = owner.qol_custom_ark_upgrade clear_on_owner_change = yes }
    }
    if = {
     limit = { owner = { check_variable = { which = qol_ark_surcharge value > 0 } } }
     add_modifier = { modifier = qol_ark_hull_surcharge days = 40 multiplier = owner.qol_ark_surcharge clear_on_owner_change = yes }
    }
   }
  }
 }
}
"""


def extended(loc):
    static, effects = [], []
    for key, spec in EXTRA.items():
        var = "qol_custom_"+key
        modifier = var+"_modifier"
        loc[modifier] = "星政中枢 · "+spec.title
        loc[modifier+"_desc"] = spec.tip or "由星政中枢的帝国增益面板调整。"
        lines = "\n".join(f" {m} = {spec.factor}" for m in spec.modifiers.split())
        static.append(f"{modifier} = {{\n{lines}\n}}\n")
        if key == "shipyard_slots":
            # Refresh only while enabled. Bounded duration also cleans up bases
            # that leave the owning empire between monthly pulses.
            body = f""" every_owned_starbase = {{
  remove_modifier = {modifier}
  if = {{
   limit = {{ has_starbase_module = shipyard prev = {{ check_variable = {{ which = {var} value > 0 }} }} }}
   add_modifier = {{ modifier = {modifier} days = 40 multiplier = prev.{var} clear_on_owner_change = yes }}
  }}
 }}"""
        else:
            body = f""" remove_modifier = {modifier}
 if = {{
  limit = {{ check_variable = {{ which = {var} value > 0 }} }}
  add_modifier = {{ modifier = {modifier} days = -1 multiplier = {var} }}
 }}"""
        if spec.minimum < 0:
            # Keep the displayed number signed and the native multiplier positive.
            negative = var+"_negative_modifier"
            loc[negative],loc[negative+"_desc"] = loc[modifier],loc[modifier+"_desc"]
            inverse = "\n".join(f" {m} = {-float(spec.factor):g}" for m in spec.modifiers.split())
            static.append(f"{negative} = {{\n{inverse}\n}}\n")
            body = f""" remove_modifier = {negative}
{body}
 if = {{
  limit = {{ check_variable = {{ which = {var} value < 0 }} }}
  set_variable = {{ which = qol_ui_magnitude value = 0 }}
  subtract_variable = {{ which = qol_ui_magnitude value = {var} }}
  add_modifier = {{ modifier = {negative} days = -1 multiplier = qol_ui_magnitude }}
 }}"""
        if spec.minimum < 0 or key == "envoys":
            for op,bound in (("<",spec.minimum),(">",spec.cap)):
                if op == ">" and not bound:
                    continue
                body = f" if = {{ limit = {{ check_variable = {{ which = {var} value {op} {bound} }} }} set_variable = {{ which = {var} value = {bound} }} }}\n"+body
        if key == "ark_upgrade":
            body += "\n auto_qol_sync_ark_hulls = yes"
        effects.append(f"auto_qol_reapply_{key} = {{\n{body}\n}}\n")
    effects.append(ark_upgrade_effect(loc, static))
    pulse = "on_monthly_pulse_country = { events = { auto_qol_military.90 auto_qol_military.99 auto_qol_military.100 } }\n"
    event = """country_event = {
 id = auto_qol_military.90
 hide_window = yes
 is_triggered_only = yes
 trigger = { is_ai = no is_variable_set = qol_custom_shipyard_slots check_variable = { which = qol_custom_shipyard_slots value > 0 } }
 immediate = { auto_qol_reapply_shipyard_slots = yes }
}
country_event = {
 id = auto_qol_military.100
 hide_window = yes
 is_triggered_only = yes
 trigger = {
  is_ai = no
  is_variable_set = qol_custom_ark_upgrade
  NOT = { check_variable = { which = qol_custom_ark_upgrade value = 0 } }
 }
 immediate = { auto_qol_sync_ark_hulls = yes }
}
"""
    # Migrate over-limit values even if the player never opens the panel.
    guards,repairs = [],[]
    for key in ("envoys","migration"):
        test = (f"is_variable_set = qol_custom_{key} "
                f"check_variable = {{ which = qol_custom_{key} value > {EXTRA[key].cap} }}")
        guards.append("AND = { "+test+" }")
        repairs.append("if = { limit = { "+test+" } auto_qol_reapply_"+key+" = yes }")
    event += f"""country_event = {{
 id = auto_qol_military.99
 hide_window = yes
 is_triggered_only = yes
 trigger = {{ is_ai = no OR = {{ {" ".join(guards)} }} }}
 immediate = {{ {" ".join(repairs)} }}
}}
"""
    return {STATIC: "\n".join(static), PULSE: pulse}, "\n".join(effects), event
