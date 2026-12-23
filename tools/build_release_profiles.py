#!/usr/bin/env python3
"""Build clean public and playset-specific Stellaris Mod Enhancer releases.

Profiles:
  public  - vanilla/official content only, no third-party GUI override.
  local   - a standalone local mod generated from the currently enabled playset.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

from paradox_script import find_matching_brace, strip_comments
from build_council_gui import build as build_council_gui
from build_hub_gui import build as build_hub_gui
from build_empire_policies import build as build_empire_policies
from build_species_ascension_gui import build as build_species_ascension_gui
from build_megastructure_office import build as build_megastructure_office
from build_starbase_clear import build as build_starbase_clear
from build_management import build as build_management
from build_district_expansion import build as build_district_expansion
from ascension_slots import configure_slot_cap
from automated_workforce import build as build_automation_ratio
from moon_blue import ASSETS as MOON_ASSETS
from bonus_catalog import EXTRA, STATIC as BONUS_STATIC, PULSE as BONUS_PULSE
from paths import MOD_ROOT


DOCS_DIR = Path.home() / "Documents" / "Paradox Interactive" / "Stellaris"
REPO_URL = "https://github.com/kometwei/Stellaris-Governance-Hub"
SUPPORTED_VERSION = "v4.6.1"
RELEASE_VERSION = "1.3.0"
PUBLIC_NAME = "星政中枢｜内阁·舰队·领袖·灵能"
LOCAL_NAME = "[本地生成] 星政中枢"
THUMBNAIL_NAME = "thumbnail.png"
OUTPUT_MARKER = ".auto_qol_generated_output"

CORE_FILES = (
    *MOON_ASSETS, BONUS_STATIC, BONUS_PULSE,
    "interface/auto_qol_console.gfx",
    "gfx/interface/auto_qol/console.dds",
    "gfx/interface/auto_qol/panel.dds",
    "gfx/interface/auto_qol/card.dds",
    "common/static_modifiers/auto_qol_automation_ratio_modifiers.txt",
    "common/economic_categories/01_auto_qol_megastructure_categories.txt",
    "common/scripted_effects/auto_qol_planet_ascension_effects.txt",
    "interface/auto_qol_military.gui",
    "common/button_effects/auto_qol_military_buttons.txt",
    "common/scripted_effects/auto_qol_military_gui_effects.txt",
    "events/auto_qol_military_gui_events.txt",
    "events/auto_qol_assimilation_events.txt",
    "common/scripted_effects/auto_qol_assimilation_effects.txt",
    "common/scripted_triggers/auto_qol_assimilation_triggers.txt",
    "events/auto_qol_ascension_events.txt",
    "common/defines/zzz_auto_qol_fleet_defines.txt",
    "common/edicts/auto_qol_edicts.txt",
    "common/on_actions/auto_qol_on_actions.txt",
    "common/scripted_effects/auto_qol_fleet_scripted_effects.txt",
    "common/scripted_effects/auto_qol_leader_pool_scripted_effects.txt",
    "common/static_modifiers/auto_qol_static_modifiers.txt",
    "events/auto_envoy_events.txt",
    "events/auto_qol_council_events.txt",
    "events/auto_qol_delay_events.txt",
    "events/auto_qol_fleet_events.txt",
    "events/auto_qol_menu_events.txt",
    "LICENSE",
    THUMBNAIL_NAME,
)

IMPLICIT_LOCALISATION_KEYS = {
    "qol_ark_hull_discount", "qol_ark_hull_discount_desc",
    "qol_ark_hull_surcharge", "qol_ark_hull_surcharge_desc",
    "qol_custom_automated_ratio_modifier",
    "qol_custom_automated_ratio_modifier_desc",
    "qol_custom_automated_output_modifier",
    "qol_custom_automated_output_modifier_desc",
    "mod_megastructures_produces_mult",
    "qol_custom_mega_production_modifier",
    "qol_custom_mega_production_modifier_desc",
    "qol_custom_mega_build_speed_modifier",
    "qol_custom_mega_build_speed_modifier_desc",
    "qol_custom_mega_construction_modifier",
    "qol_custom_mega_construction_modifier_desc",
    "auto_qol_ascension_slots",
    "auto_qol_ascension_slots_desc",
    "qol_custom_planet_jobs_speed_modifier",
    "qol_custom_planet_jobs_speed_modifier_desc",
    "qol_custom_planet_build_speed_modifier",
    "qol_custom_planet_build_speed_modifier_desc",
    "qol_custom_terraform_speed_modifier",
    "qol_custom_terraform_speed_modifier_desc",
    "auto_qol_menu",
    "auto_qol_menu_desc",
    "edict_auto_qol_menu",
    "edict_auto_qol_menu_desc",
    "edict_auto_qol_menu_effect_desc",
    "qol_custom_navy_cap_modifier",
    "qol_custom_navy_cap_modifier_desc",
    "qol_custom_cmd_limit_modifier",
    "qol_custom_cmd_limit_modifier_desc",
    "qol_custom_starbase_module_speed_modifier",
    "qol_custom_starbase_module_speed_modifier_desc",
    "qol_custom_defense_platform_speed_modifier",
    "qol_custom_defense_platform_speed_modifier_desc",
    "qol_custom_army_recruit_speed_modifier",
    "qol_custom_army_recruit_speed_modifier_desc",
    "qol_custom_starbase_upgrade_speed_modifier",
    "qol_custom_starbase_upgrade_speed_modifier_desc",
    "qol_custom_ship_build_speed_modifier",
    "qol_custom_ship_build_speed_modifier_desc",
    "qol_custom_planet_construction_modifier",
    "qol_custom_planet_construction_modifier_desc",
    "auto_qol_council_buff",
    "auto_qol_council_buff_desc",
    "auto_qol_pool_clamp_5",
    "auto_qol_pool_clamp_5_desc",
    "auto_qol_pool_clamp_10",
    "auto_qol_pool_clamp_10_desc",
    "auto_qol_pool_clamp_20",
    "auto_qol_pool_clamp_20_desc",
}

ASCENSION_DESCRIPTION = (
    "当前已解锁 §Y[Root.auto_qol_ascension_current]§! 格，补齐目标为 §Y[Root.auto_qol_ascension_target]§! 格。\\n\\n"
    "按 1、2、4、8、16 档位增减目标（最小 1，最大 4096），再点击【补齐至目标】生效。降低目标不会收回已解锁槽位。\\n\\n"
    "§Y请按槽位模组提供的实际总格数设置；此处不自动识别槽位上限，也不扩展传统界面的槽位。§!\\n\\n"
    "不会自动选择天赋、完成传统或授予科技；天赋条件仍然生效。"
)

PUBLIC_LOC_OVERRIDES = {
    "auto_qol_ascension.desc": ASCENSION_DESCRIPTION,
    "auto_qol_menu_desc": (
        "打开星政中枢，管理舰队容量、基地建设、防御平台建造、陆军招募、舰船建造速度、星球施工数量、星球建设与岗位产出、领袖池、灵能科技与智能建交。"
    ),
    "edict_auto_qol_menu_desc": (
        "打开星政中枢，管理舰队容量、基地建设、防御平台建造、陆军招募、舰船建造速度、星球施工数量、星球建设与岗位产出、领袖池、灵能科技与智能建交。"
    ),
    "auto_qol_menu.1.desc": (
        "欢迎使用 §H星政中枢§!。\\n\\n"
        "§E【核心功能模块】§!\\n"
        "· §H特使智能建交§!：按需与常规 AI 建立通讯\\n"
        "· §H舰队容量计算器§!：调整舰容、指挥上限、基地建设、防御平台建造、陆军招募、舰船建造速度、星球施工数量、星球建设与岗位产出\\n"
        "· §H招募池智能治理§!：限制候选领袖总量\\n"
        "· §H物种持续同化§!：指定境内物种，按月转化为主体物种；领袖可独立开关\\n"
        "· §H灵能三件套§!：完成灵能传统后一键完成三项科技\\n\\n"
        "§L请选择需要操作的功能模块：§!"
    ),
    "auto_qol_pool_clamp_5": "旧版领袖池压制（已停用）",
    "auto_qol_pool_clamp_5_desc": "旧版存档兼容标记；不再减少候选名额，打开助手即可移除。",
    "auto_qol_pool_clamp_10": "旧版领袖池压制（已停用）",
    "auto_qol_pool_clamp_10_desc": "旧版存档兼容标记；不再减少候选名额，打开助手即可移除。",
    "auto_qol_pool_clamp_20": "旧版领袖池压制（已停用）",
    "auto_qol_pool_clamp_20_desc": "旧版存档兼容标记；不再减少候选名额，打开助手即可移除。",
}

LOCAL_LOC_OVERRIDES = {
    **PUBLIC_LOC_OVERRIDES,
    "auto_qol_ascension.desc": ASCENSION_DESCRIPTION,
}


def parse_descriptor(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8-sig", errors="ignore")

    def value(key: str) -> str:
        match = re.search(rf'(?m)^\s*{re.escape(key)}\s*=\s*"([^"]*)"', text)
        return match.group(1) if match else ""

    return {
        "name": value("name"),
        "path": value("path"),
        "remote_file_id": value("remote_file_id"),
        "descriptor": str(path),
    }


def get_active_mod_records() -> list[dict[str, str | Path]]:
    load_file = DOCS_DIR / "dlc_load.json"
    if not load_file.exists():
        raise FileNotFoundError(f"Playset file not found: {load_file}")
    load_data = json.loads(load_file.read_text(encoding="utf-8-sig"))
    records: list[dict[str, str | Path]] = []
    for relative in load_data.get("enabled_mods", []):
        descriptor_path = DOCS_DIR / relative
        if not descriptor_path.exists():
            continue
        record = parse_descriptor(descriptor_path)
        raw_path = record.get("path", "")
        if not raw_path:
            continue
        mod_path = Path(str(raw_path).replace("/", "\\"))
        if not mod_path.exists():
            continue
        record["mod_path"] = mod_path
        records.append(record)
    return records


def is_enhancer_record(record: dict[str, str | Path]) -> bool:
    name = str(record.get("name", "")).lower()
    if "stellaris mod enhancer" in name or "群星体验增强" in name:
        return True
    mod_path = Path(record["mod_path"]).resolve()
    known_paths = {
        MOD_ROOT.resolve(),
        (MOD_ROOT.parent / "Stellaris Mod Enhancer").resolve(),
    }
    return mod_path in known_paths


def reset_generated_dir(target: Path) -> None:
    resolved = target.resolve()
    allowed_roots = [
        (MOD_ROOT / "dist").resolve(),
        (DOCS_DIR / "mod").resolve(),
    ]
    if not any(resolved == root or root in resolved.parents for root in allowed_roots):
        raise ValueError(f"Refusing to rebuild outside approved output roots: {resolved}")
    if resolved.exists():
        marker = resolved / OUTPUT_MARKER
        if not marker.exists():
            raise ValueError(
                f"Refusing to replace an unmarked directory: {resolved}. "
                "Choose an empty/new output path."
            )
        shutil.rmtree(resolved)
    resolved.mkdir(parents=True, exist_ok=True)
    (resolved / OUTPUT_MARKER).write_text(
        "Generated by tools/build_release_profiles.py\n", encoding="utf-8"
    )


def copy_relative(relative: str, output_root: Path) -> None:
    source = MOD_ROOT / relative
    if not source.exists():
        raise FileNotFoundError(f"Required source file is missing: {source}")
    destination = output_root / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def remove_named_option(text: str, localisation_key: str) -> str:
    marker = f'name = "{localisation_key}"'
    cursor = 0
    while True:
        option_start = text.find("option = {", cursor)
        if option_start < 0:
            return text
        open_index = text.find("{", option_start)
        close_index = find_matching_brace(text, open_index)
        if close_index < 0:
            raise ValueError(f"Unbalanced option while removing {localisation_key}")
        block = text[option_start : close_index + 1]
        if marker in block:
            start = option_start
            while start > 0 and text[start - 1] in " \t":
                start -= 1
            if start > 0 and text[start - 1] == "\n":
                start -= 1
            end = close_index + 1
            while end < len(text) and text[end] in " \t":
                end += 1
            if end < len(text) and text[end] == "\n":
                end += 1
            return text[:start] + text[end:]
        cursor = close_index + 1


def write_descriptor(
    output_root: Path,
    name: str,
    dependencies: list[str],
    external_path: Path | None = None,
    remote_file_id: str | None = None,
) -> str:
    lines = [
        f'version="{RELEASE_VERSION}"',
        "tags={",
        '\t"Fixes"',
        '\t"Utilities"',
        '\t"Leaders"',
        '\t"Diplomacy"',
        '\t"Gameplay"',
        "}",
        f'name="{name.replace(chr(34), chr(39))}"',
        f'picture="{THUMBNAIL_NAME}"',
        f'supported_version="{SUPPORTED_VERSION}"',
    ]
    if dependencies:
        lines.append("dependencies={")
        for dependency in dependencies:
            lines.append(f'\t"{dependency.replace(chr(34), chr(39))}"')
        lines.append("}")
    if external_path is not None:
        lines.append(f'path="{external_path.as_posix()}"')
    if remote_file_id:
        lines.append(f'remote_file_id="{remote_file_id}"')
    return "\n".join(lines) + "\n"


def build_feature_panels(output_root: Path, active_mod_dirs: list[Path]) -> None:
    build_automation_ratio(output_root)
    build_council_gui(output_root)
    build_hub_gui(output_root)
    build_empire_policies(output_root)
    build_species_ascension_gui(output_root)
    build_megastructure_office(output_root, active_dirs=active_mod_dirs)
    build_starbase_clear(output_root, active_dirs=active_mod_dirs)
    build_district_expansion(output_root)
    build_management(output_root)


def validate_list_scrollbar_types(output_root: Path) -> None:
    """List widgets need scrollbarType, not the container-only extended type."""
    paths = list((output_root / "interface").rglob("*.gui"))
    texts = {path: path.read_text(encoding="utf-8-sig") for path in paths}
    extended = {"invisible_horizontal_slider", "bottom_horizontal_slider", "right_vertical_slider"}
    for text in texts.values():
        for match in re.finditer(r"\bextendedScrollbarType\s*=\s*\{", text, re.I):
            end = find_matching_brace(text, text.index("{", match.start()))
            name = re.search(r'\bname\s*=\s*"([^"\n]+)"', text[match.end():end])
            if name:
                extended.add(name[1])
    for path, text in texts.items():
        for match in re.finditer(r"\b(?:smooth)?listBoxType\s*=\s*\{", text, re.I):
            end = find_matching_brace(text, text.index("{", match.start()))
            block = text[match.end():end]
            if re.match(r"smooth", match.group(), re.I) and "EVENT_DIPLO" in text and re.search(r'\bname\s*=\s*"option_list"', block):
                raise ValueError(f"Native event list binding mismatch in {path}: EVENT_DIPLO.option_list must be listBoxType, not smoothListBoxType.")
            for name in re.findall(r'\bscrollbarType\s*=\s*"([^"\n]+)"', block, re.I):
                if name in extended:
                    raise ValueError(f"List scrollbar type mismatch in {path}: {name} is an extendedScrollbarType; use a complete scrollbarType.")


def validate_megastructure_production_category(output_root: Path) -> None:
    """A static modifier is invalid unless its economic category generates it."""
    static_path = output_root / "common/static_modifiers/auto_qol_static_modifiers.txt"
    if not static_path.exists() or "megastructures_produces_mult" not in static_path.read_text(encoding="utf-8-sig"):
        return
    enabled = False
    for path in sorted((output_root / "common/economic_categories").glob("*.txt")):
        text = strip_comments(path.read_text(encoding="utf-8-sig"))
        for match in re.finditer(r"(?m)^megastructures\s*=\s*\{", text):
            start = text.index("{", match.start())
            block = text[start + 1:find_matching_brace(text, start)]
            enabled = any("produces" in part.split() for part in re.findall(r"generate_mult_modifiers\s*=\s*\{([^{}]*)\}", block))
    if not enabled:
        raise ValueError("megastructures_produces_mult requires megastructures.generate_mult_modifiers = { ... produces ... }")


def validate_gui_references(output_root: Path) -> None:
    """Reject missing event windows/options before the engine falls back and crashes."""
    gui_names = set()
    for path in (output_root / "interface").glob("*.gui"):
        gui_names.update(re.findall(r'\bname\s*=\s*"([^"]+)"', path.read_text(encoding="utf-8-sig")))
    for path in (output_root / "events").glob("*.txt"):
        for name in re.findall(r'\bcustom_gui(?:_option)?\s*=\s*"([^"]+)"', path.read_text(encoding="utf-8-sig")):
            if name.startswith("auto_qol_") and name not in gui_names:
                raise ValueError(f"Missing custom GUI definition {name} referenced by {path.name}")


def validate_build(output_root: Path) -> None:
    validate_megastructure_production_category(output_root)
    validate_gui_references(output_root)
    # Resolve custom sprites as well as their textures before shipping a profile.
    names = set()
    for filename in ("auto_qol_console.gfx", "auto_qol_moon.gfx"):
        gfx = output_root / "interface" / filename
        if not gfx.is_file():
            raise ValueError(f"Build is missing sprite definitions: {filename}")
        definitions = gfx.read_text(encoding="utf-8")
        names.update(re.findall(r'name\s*=\s*"(GFX_auto_qol_\w+)"', definitions))
        for texture in re.findall(r'textureFile\s*=\s*"([^"]+)"', definitions):
            asset = output_root / texture
            if not asset.is_file() or asset.read_bytes()[:4] != b"DDS ":
                raise ValueError(f"Build is missing a valid console texture: {texture}")
    for gui in (output_root / "interface").glob("auto_qol_*.gui"):
        missing = set(re.findall(r'"(GFX_auto_qol_\w+)"', gui.read_text(encoding="utf-8-sig"))) - names
        if missing:
            raise ValueError(f"Missing sprites in {gui.name}: {sorted(missing)}")
    descriptor = output_root / "descriptor.mod"
    if not descriptor.exists():
        raise ValueError(f"Build is missing descriptor.mod: {output_root}")
    validate_list_scrollbar_types(output_root)

    event_ids: dict[str, Path] = {}
    duplicate_ids = []
    for path in (*output_root.rglob("*.txt"), *output_root.rglob("*.gui")):
        text = path.read_text(encoding="utf-8-sig", errors="strict")
        clean = strip_comments(text)
        if clean.count("{") != clean.count("}"):
            raise ValueError(f"Unbalanced braces in generated file: {path}")
        if path.parent.name != "events":
            continue
        for event_id in re.findall(
            r'(?m)^\s*id\s*=\s*([A-Za-z0-9_.-]+)\s*$', clean
        ):
            if event_id in event_ids:
                duplicate_ids.append(
                    f"{event_id} ({event_ids[event_id].name}, {path.name})"
                )
            event_ids[event_id] = path
    if duplicate_ids:
        raise ValueError("Duplicate generated event IDs: " + ", ".join(duplicate_ids))

    for path in (output_root / "common" / "edicts").glob("*.txt"):
        text = path.read_text(encoding="utf-8-sig", errors="strict")
        if re.search(r"(?m)^\s*length\s*=\s*0\s*(?:#.*)?$", text):
            raise ValueError(
                f"Unsafe zero-length edict in generated build: {path}. "
                "Stellaris 4.5 divides by the edict duration while updating its UI."
            )

    localisation_keys = set()
    for path in output_root.rglob("*.yml"):
        text = path.read_text(encoding="utf-8-sig", errors="strict")
        localisation_keys.update(
            re.findall(r'(?m)^\s*([^#\s][^:]*):\d+\s+"', text)
        )
    missing = sorted(
        key for key in collect_localisation_references(output_root)
        if key.startswith(("auto_qol", "edict_auto_qol", "qol_custom"))
        and key not in localisation_keys
    )
    if missing:
        raise ValueError("Missing generated localisation: " + ", ".join(missing))


def collect_localisation_references(output_root: Path) -> set[str]:
    references = set(IMPLICIT_LOCALISATION_KEYS)
    for key,spec in EXTRA.items():
        for variant in (("", "_negative") if spec.minimum < 0 else ("",)):
            name = f"qol_custom_{key}{variant}_modifier"
            references.update((name, name+"_desc"))
    pattern = re.compile(
        r'\b(?:name|title|desc|text|custom_tooltip)\s*=\s*"([A-Za-z0-9_.-]+)"'
    )
    for folder in ("common", "events"):
        root = output_root / folder
        if not root.exists():
            continue
        for path in root.rglob("*.txt"):
            text = path.read_text(encoding="utf-8-sig", errors="ignore")
            references.update(pattern.findall(text))
    gui_pattern = re.compile(r'\b(?:text|buttonText)\s*=\s*"([A-Za-z0-9_.-]+)"')
    for path in (output_root / "interface").glob("auto_qol_*.gui"):
        references.update(gui_pattern.findall(path.read_text(encoding="utf-8-sig")))
    references.discard("OPTION_TEXT")  # Native event-option placeholder.
    return references


def write_filtered_main_localisation(
    output_root: Path, overrides: dict[str, str]
) -> None:
    source = MOD_ROOT / "localisation" / "simp_chinese" / "auto_qol_l_simp_chinese.yml"
    gui_source = source.with_name("auto_qol_military_gui_l_simp_chinese.yml")
    lines = source.read_text(encoding="utf-8-sig").splitlines()
    lines += gui_source.read_text(encoding="utf-8-sig").splitlines()
    by_key: dict[str, str] = {}
    order: list[str] = []
    for line in lines:
        match = re.match(r'^\s*([^#\s][^:]*):\d+\s+"', line)
        if not match:
            continue
        key = match.group(1).strip()
        by_key[key] = line
        order.append(key)

    references = collect_localisation_references(output_root)
    # Additional generated GUI localisation lives in its own BOM-prefixed file.
    external_keys = set()
    for path in (output_root / "localisation").rglob("*.yml"):
        if path.name == "auto_qol_l_simp_chinese.yml":
            continue
        external_keys.update(re.findall(
            r'(?m)^\s*([^#\s][^:]*):\d+\s+"',
            path.read_text(encoding="utf-8-sig"),
        ))
    selected: list[str] = []
    for key in order:
        if key not in references:
            continue
        if key in overrides:
            value = overrides[key].replace('"', "'")
            selected.append(f' {key}:0 "{value}"')
        else:
            selected.append(by_key[key])

    for key, value in overrides.items():
        if key in references and key not in by_key:
            selected.append(f' {key}:0 "{value.replace(chr(34), chr(39))}"')

    missing = sorted(
        key for key in references
        if key not in by_key
        and key not in external_keys
        and key not in overrides
    )
    if missing:
        raise ValueError("Missing public localisation keys: " + ", ".join(missing))

    destination = (
        output_root / "localisation" / "simp_chinese" /
        "auto_qol_l_simp_chinese.yml"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        "l_simp_chinese:\n" + "\n".join(selected) + "\n",
        encoding="utf-8-sig",
    )


def build_public(
    output_root: Path, install: bool, workshop_id: str | None
) -> dict[str, object]:
    reset_generated_dir(output_root)
    for relative in CORE_FILES:
        copy_relative(relative, output_root)

    configure_slot_cap(output_root)

    menu_path = output_root / "events" / "auto_qol_menu_events.txt"
    menu_text = menu_path.read_text(encoding="utf-8-sig")
    menu_path.write_text(
        remove_named_option(menu_text, "auto_qol_menu.tradition_menu"),
        encoding="utf-8",
    )

    build_feature_panels(output_root, active_mod_dirs=[])
    write_filtered_main_localisation(output_root, PUBLIC_LOC_OVERRIDES)
    public_name = PUBLIC_NAME
    descriptor = write_descriptor(
        output_root,
        public_name,
        dependencies=[],
        remote_file_id=workshop_id,
    )
    (output_root / "descriptor.mod").write_text(descriptor, encoding="utf-8")
    (output_root / "README.md").write_text(
        f"# {PUBLIC_NAME}\n\n"
        f"适用于 Stellaris {SUPPORTED_VERSION.removeprefix('v')} 的游戏内综合管理工具。公开版仅收录游戏本体与"
        "官方 DLC 内容，无第三方 Mod 硬依赖。\n\n"
        f"源代码与播放集本地生成器：{REPO_URL}\n",
        encoding="utf-8",
    )
    validate_build(output_root)
    if install:
        launcher_descriptor = DOCS_DIR / "mod" / "stellaris_mod_enhancer_public.mod"
        launcher_descriptor.write_text(
            write_descriptor(
                output_root,
                public_name,
                dependencies=[],
                external_path=output_root.resolve(),
                remote_file_id=workshop_id,
            ),
            encoding="utf-8",
        )
    return {"dependencies": 0}


def build_local(output_root: Path, install: bool) -> dict[str, object]:
    records = [record for record in get_active_mod_records() if not is_enhancer_record(record)]
    active_dirs = [Path(record["mod_path"]) for record in records]

    reset_generated_dir(output_root)
    for relative in CORE_FILES:
        copy_relative(relative, output_root)

    configure_slot_cap(output_root, active_dirs)

    menu_path = output_root / "events" / "auto_qol_menu_events.txt"
    menu_text = menu_path.read_text(encoding="utf-8-sig")
    menu_path.write_text(
        remove_named_option(menu_text, "auto_qol_menu.tradition_menu"),
        encoding="utf-8",
    )

    build_feature_panels(output_root, active_mod_dirs=active_dirs)
    write_filtered_main_localisation(output_root, LOCAL_LOC_OVERRIDES)

    descriptor = write_descriptor(
        output_root,
        LOCAL_NAME,
        dependencies=[],
    )
    (output_root / "descriptor.mod").write_text(descriptor, encoding="utf-8")

    (output_root / "DEPENDENCIES.md").write_text(
        "# Generated playset dependencies\n\n"
        "Regenerate this local mod whenever the enabled playset changes.\n",
        encoding="utf-8",
    )
    (output_root / "generated_manifest.json").write_text(
        json.dumps({"generator": REPO_URL, "dependencies": []}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    if install:
        launcher_descriptor = DOCS_DIR / "mod" / "stellaris_mod_enhancer_generated.mod"
        launcher_descriptor.write_text(
            write_descriptor(
                output_root,
                LOCAL_NAME,
                dependencies=[],
                external_path=output_root.resolve(),
            ),
            encoding="utf-8",
        )
    validate_build(output_root)
    return {"dependencies": 0}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=("public", "local"))
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--install",
        action="store_true",
        help="Register the build in the Stellaris Documents/mod folder.",
    )
    parser.add_argument(
        "--workshop-id",
        help="Existing owned Steam Workshop item ID for a public update.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.workshop_id and args.profile != "public":
        raise SystemExit("--workshop-id is only valid for the public profile")
    if args.workshop_id and not args.workshop_id.isdigit():
        raise SystemExit("--workshop-id must contain digits only")

    if args.output:
        output_root = args.output.resolve()
    elif args.profile == "public":
        output_root = (MOD_ROOT / "dist" / "stellaris_mod_enhancer_core").resolve()
    else:
        output_root = (
            DOCS_DIR / "mod" / "stellaris_mod_enhancer_generated"
        ).resolve()

    if args.profile == "public":
        report = build_public(output_root, args.install, args.workshop_id)
    else:
        report = build_local(output_root, install=args.install)

    print(f"Built {args.profile} profile: {output_root}")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.install:
        if args.profile == "local":
            print("Launcher descriptor installed. Enable only the generated local edition.")
        else:
            print("Public build registered in the launcher for Workshop upload.")


if __name__ == "__main__":
    main()
