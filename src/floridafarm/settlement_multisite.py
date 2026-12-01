"""Synthetic settlement-002 7-site farm contribution and opt-in caloric sensitivity.

AI-assisted personal hobby and learning prototype spanning all 7 modeled sites
in ``examples/settlement-002/scenario.json`` (``earth-subsurface``,
``earth-underwater``, ``mars-subsurface``, ``moon-subsurface``,
``orbital-station``, ``satellite-platform``, ``sky-island``) while keeping
``deep-space-ship`` deferred and ``examples/settlement-001/*`` untouched.

All physical resource quantities are computed deterministically from existing
farm simulation pipelines (campus model, humid/storm indoor interval simulator,
multi-day machinery dispatch, and dry-yard cross-check) without double-counting
overlapping schedules or imputing unmodeled physical/staffing ledgers. Caloric
``food_kcal_per_day`` supply is computed strictly as ``declared_assumption``
from an explicit, illustrative USDA-FoodData-Central-style placeholder
low/reference/high sensitivity table (never ``derived`` or agronomically
calibrated).

``BG-001..015`` remain UNRESOLVED and ``sustainability`` remains
``not_assessed``. No agronomic, food-safety, yield, nutritional,
nutrient-dosing, storm-certification, site-suitability, physical, construction,
or habitation readiness is claimed.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from .config import load_scenario
from .machinery import simulate_machinery_dispatch
from .model import crop_rows
from .settlement import (
    CANONICAL_RESOURCES,
    DEFAULT_CAMPUS_CONFIG_PATH,
    DEFAULT_EQUIPMENT_MANIFEST_PATH,
    DEFAULT_INDOOR_CONFIG_PATH,
    DEFAULT_MACHINERY_SCHEDULE_PATH,
    DEFAULT_YARD_TASKS_PATH,
    EXTENSION_SERVICE_RE,
    PINNED_EQUIPMENT_MANIFEST_SHA256,
    REPO_NAME,
    REPO_ROOT,
    REQUIRED_DEPENDENCY_KEYS,
    REQUIRED_RESOURCE_KEYS,
    REQUIRED_SERVICE_KEYS,
    SHA256_RE,
    SettlementError,
    VALID_DIRECTIONS,
    VALID_RESOURCE_STATUSES,
    VALID_SERVICE_DIRECTIONS,
    VALID_SERVICE_STATUSES,
    ZONE_ID,
    _display_ref,
    _fmt,
    _is_non_empty_str,
    _is_valid_number,
    _round6,
    _to_decimal,
    canonical_json_bytes,
    check_safe_output_path,
    compute_daily_settlement_rollup,
    load_strict_json,
    sha256_bytes,
)

SCENARIO_V2_SCHEMA = "settlement-scenario/2"
CONTRIBUTION_V2_SCHEMA = "settlement-contribution/2"
CALORIC_SENSITIVITY_SCHEMA = "synthetic-farm-caloric-sensitivity/1"

PINNED_SCENARIO_V2_ID = "settlement-002"
PINNED_SCENARIO_V2_BYTES = 9129
PINNED_SCENARIO_V2_SHA256 = (
    "6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea"
)

VALID_SITE_TIERS = frozenset({"priority_integrated", "comparative_exploration"})
VALID_APPLICABILITIES = frozenset(
    {"applicable", "limited_envelope", "not_applicable"}
)

EXPECTED_SITE_IDS = (
    "earth-subsurface",
    "earth-underwater",
    "mars-subsurface",
    "moon-subsurface",
    "orbital-station",
    "satellite-platform",
    "sky-island",
)

REQUIRED_SCENARIO_V2_KEYS = frozenset(
    {
        "schema",
        "scenario_id",
        "synthetic",
        "disclaimer",
        "horizon_days",
        "population",
        "resources",
        "sites",
        "deferred_sites",
        "zones",
        "services",
    }
)
REQUIRED_SITE_META_KEYS = frozenset(
    {
        "site_id",
        "title",
        "tier",
        "gravity_g",
        "atmosphere_mode",
        "resupply_mode",
        "source_fixture",
    }
)
REQUIRED_CONTRIBUTION_V2_KEYS = frozenset(
    {
        "schema",
        "scenario_id",
        "scenario_sha256",
        "repo",
        "zone_id",
        "synthetic",
        "site_profiles",
        "services",
        "dependencies",
        "gates",
        "generated_by",
    }
)
REQUIRED_SITE_PROFILE_KEYS = frozenset(
    {"site_id", "applicability", "applicability_note", "resources"}
)

DEFAULT_SCENARIO_V2_PATH = REPO_ROOT / "examples" / "settlement-002" / "scenario.json"
DEFAULT_CONTRIBUTION_V2_PATH = (
    REPO_ROOT / "examples" / "settlement-002" / "contribution.json"
)
DEFAULT_CALORIC_SENSITIVITY_PATH = (
    REPO_ROOT / "examples" / "settlement-002" / "caloric-sensitivity.json"
)

REFERENCE_DIETARY_KCAL_PER_RESIDENT_DAY = Decimal("2200")

GENERATED_BY_V2_DEFAULT = (
    "PYTHONPATH=src python3 -B -m floridafarm emit-settlement-002 "
    "--out examples/settlement-002/contribution.json "
    "--caloric-out examples/settlement-002/caloric-sensitivity.json"
)

# Illustrative USDA-FoodData-Central-style placeholder kcal/kg edible bands and
# refuse/edible fractions for sensitivity bookkeeping only. Never derived from
# controlled-environment harvest assays or agronomic calibration.
CALORIC_BAND_REFERENCE_TABLE: dict[str, dict[str, Any]] = {
    "pea shoots": {
        "edible_fraction": Decimal("0.90"),
        "edible_fraction_note": (
            "Excludes trimmed rootlets and lower stems (~10% refuse placeholder)."
        ),
        "low": Decimal("220"),
        "reference": Decimal("270"),
        "high": Decimal("330"),
        "reference_category_note": (
            "Illustrative USDA-FoodData-Central-style range for raw leafy pea "
            "shoots/greens (~22-33 kcal/100 g edible); placeholder band only, "
            "not measured harvest calorimetry."
        ),
    },
    "basil and specialty herbs": {
        "edible_fraction": Decimal("0.85"),
        "edible_fraction_note": (
            "Excludes trimmed woody herb stems (~15% refuse placeholder)."
        ),
        "low": Decimal("200"),
        "reference": Decimal("250"),
        "high": Decimal("340"),
        "reference_category_note": (
            "Illustrative USDA-FoodData-Central-style range spanning fresh basil "
            "(~23 kcal/100 g) and mixed culinary herbs (~20-34 kcal/100 g edible); "
            "placeholder band only."
        ),
    },
    "strawberries": {
        "edible_fraction": Decimal("0.92"),
        "edible_fraction_note": (
            "Excludes calyx/hulls (~8% refuse placeholder near USDA raw strawberry category)."
        ),
        "low": Decimal("280"),
        "reference": Decimal("320"),
        "high": Decimal("370"),
        "reference_category_note": (
            "Illustrative USDA-FoodData-Central-style range for raw strawberries "
            "(~28-37 kcal/100 g edible, ~32 kcal/100 g reference); placeholder band only."
        ),
    },
    "tomatoes": {
        "edible_fraction": Decimal("0.91"),
        "edible_fraction_note": (
            "Excludes stem/core trim (~9% refuse placeholder matching USDA raw tomato category)."
        ),
        "low": Decimal("160"),
        "reference": Decimal("180"),
        "high": Decimal("220"),
        "reference_category_note": (
            "Illustrative USDA-FoodData-Central-style range for raw red ripe "
            "tomatoes (~16-22 kcal/100 g edible, ~18 kcal/100 g reference); "
            "placeholder band only."
        ),
    },
    "sweet peppers": {
        "edible_fraction": Decimal("0.82"),
        "edible_fraction_note": (
            "Excludes stem, core, and seeds (~18% refuse placeholder matching USDA sweet pepper category)."
        ),
        "low": Decimal("200"),
        "reference": Decimal("260"),
        "high": Decimal("310"),
        "reference_category_note": (
            "Illustrative USDA-FoodData-Central-style range spanning raw green "
            "(~20 kcal/100 g) to red sweet bell peppers (~26-31 kcal/100 g edible); "
            "placeholder band only."
        ),
    },
    "oranges (citrus)": {
        "edible_fraction": Decimal("0.73"),
        "edible_fraction_note": (
            "Excludes peel, pith, and seeds (~27% refuse placeholder matching USDA raw orange category)."
        ),
        "low": Decimal("420"),
        "reference": Decimal("470"),
        "high": Decimal("530"),
        "reference_category_note": (
            "Illustrative USDA-FoodData-Central-style range for raw sweet oranges "
            "(~42-53 kcal/100 g edible, ~47 kcal/100 g reference); outdoor screenhouse "
            "crop excluded on pressurized non-Earth and compact limited-envelope sites."
        ),
    },
}

# Explicit per-site farm adaptation parameters for the 7 sites in settlement-002.
SITE_FARM_PROFILES: dict[str, dict[str, Any]] = {
    "earth-subsurface": {
        "applicability": "applicable",
        "mode": "earth_full_campus",
        "crop_scope": "full_campus_6_crops",
        "deployed_indoor_zones": None,  # Full configured campus.zone_count + packhouse + screenhouse
        "crewed": True,
        "applicability_note": (
            "Applicable full rural-Florida pilot farm rollup (620 m2 campus including "
            "indoor grow zones, packhouse, and citrus screenhouse; 811.933333 kWh/day "
            "gross electricity, 167.85 L/day net external water, 0.5 h/day humanoid "
            "robot labor) plus declared_assumption caloric reference band across all 6 "
            "crops. Site framing mismatch remains explicit: fixtures model an elevated "
            "above-ground campus (1.2 m raised floor, no below-grade rooms), so "
            "above-ground solar PV and rainwater harvest are not credited as subsurface "
            "utility supply."
        ),
    },
    "moon-subsurface": {
        "applicability": "applicable",
        "mode": "subsurface_enclosed_indoor",
        "crop_scope": "enclosed_indoor_5_crops",
        "deployed_indoor_zones": None,  # Full configured campus.zone_count + packhouse (320 m2); no screenhouse
        "crewed": True,
        "applicability_note": (
            "Applicable pressurized enclosed indoor grow-zone + packhouse adaptation "
            "(320 m2 controlled footprint excluding the 300 m2 above-ground citrus "
            "screenhouse and excluding outdoor dry-yard heavy machinery). Indoor "
            "electricity, water, and humanoid tending are grounded in the enclosed "
            "Florida humid-storm and machinery fixtures as a pressurized subsurface "
            "proxy, paired with the 5-crop indoor declared_assumption caloric band; "
            "lunar 0.165 g gravity, vacuum thermal rejection, regolith shielding, and "
            "pressure-vessel structural sizing are not modeled here."
        ),
    },
    "mars-subsurface": {
        "applicability": "applicable",
        "mode": "subsurface_enclosed_indoor",
        "crop_scope": "enclosed_indoor_5_crops",
        "deployed_indoor_zones": None,  # Full configured campus.zone_count + packhouse (320 m2); no screenhouse
        "crewed": True,
        "applicability_note": (
            "Applicable pressurized enclosed indoor grow-zone + packhouse adaptation "
            "(320 m2 controlled footprint excluding the 300 m2 above-ground citrus "
            "screenhouse and excluding outdoor dry-yard heavy machinery). Indoor "
            "electricity, water, and humanoid tending are grounded in the enclosed "
            "Florida humid-storm and machinery fixtures as a pressurized subsurface "
            "proxy, paired with the 5-crop indoor declared_assumption caloric band; "
            "Martian 0.38 g gravity, thin-CO2 thermal rejection, dust/perchlorate "
            "isolation, and pressure-vessel sizing are not modeled here."
        ),
    },
    "earth-underwater": {
        "applicability": "limited_envelope",
        "mode": "compact_hydroponics_module",
        "crop_scope": "enclosed_indoor_5_crops",
        "deployed_indoor_zones": 2,  # 2 of 4 indoor grow zones = 0.5x (120 m2)
        "crewed": True,
        "applicability_note": (
            "Limited-envelope compact 2-zone indoor hydroponics module (0.5x of the "
            "240 m2 4-zone indoor grow area = 120 m2; excludes separate 80 m2 packhouse "
            "and 300 m2 outdoor screenhouse) sized as a declared_assumption for a 1.0 g "
            "pressurized subsea hull with interruptible surface-umbilical utilities. "
            "Hull pressure rating, seawater heat rejection, and umbilical blackout "
            "controls are not modeled here."
        ),
    },
    "orbital-station": {
        "applicability": "limited_envelope",
        "mode": "compact_hydroponics_module",
        "crop_scope": "enclosed_indoor_5_crops",
        "deployed_indoor_zones": 1,  # 1 of 4 indoor grow zones = 0.25x (60 m2)
        "crewed": True,
        "applicability_note": (
            "Limited-envelope compact 1-zone supplemental fresh-produce hydroponics rack "
            "bay (0.25x of the 240 m2 4-zone indoor grow area = 60 m2; excludes separate "
            "packhouse and outdoor screenhouse) sized as a declared_assumption under "
            "0.0 g microgravity and orbital launch-mass/volume constraints. Microgravity "
            "root-zone fluid containment and spacecraft cabin condensate loops are not "
            "modeled in the terrestrial 1.0 g fixtures."
        ),
    },
    "sky-island": {
        "applicability": "limited_envelope",
        "mode": "compact_hydroponics_module",
        "crop_scope": "enclosed_indoor_5_crops",
        "deployed_indoor_zones": 1,  # 1 of 4 indoor grow zones = 0.25x (60 m2)
        "crewed": True,
        "applicability_note": (
            "Limited-envelope compact 1-zone enclosed hydroponics bay (0.25x of the "
            "240 m2 4-zone indoor grow area = 60 m2; excludes separate packhouse and "
            "outdoor screenhouse) sized conservatively as a declared_assumption for a "
            "1.0 g high-altitude platform with structural mass limits and intermittent "
            "wind/condensation utilities. Altitude pressure, aerodynamic loads, and "
            "condensation harvesting physics are not modeled here."
        ),
    },
    "satellite-platform": {
        "applicability": "not_applicable",
        "mode": "uncrewed_none",
        "crop_scope": "none",
        "deployed_indoor_zones": 0,
        "crewed": False,
        "applicability_note": (
            "Not applicable: uncrewed or periodically tended microgravity satellite "
            "platform hosts no food-production farm module. Active farm power, water, "
            "floor area, robot tending, and caloric food supply are declared as 0.0 "
            "(declared_assumption), while unmodeled crew, drone, O2, and consumables "
            "ledgers remain not_assessed (null)."
        ),
    },
}


def validate_settlement_scenario_v2(obj: Any) -> list[str]:
    """Validate a settlement-scenario/2 document and return a list of errors."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["scenario root must be a JSON object"]

    missing = sorted(REQUIRED_SCENARIO_V2_KEYS - set(obj.keys()))
    extra = sorted(set(obj.keys()) - REQUIRED_SCENARIO_V2_KEYS)
    if missing:
        errors.append(f"scenario missing required keys: {', '.join(missing)}")
    if extra:
        errors.append(f"scenario unexpected keys: {', '.join(extra)}")
    if obj.get("schema") != SCENARIO_V2_SCHEMA:
        errors.append(f"scenario.schema must be {SCENARIO_V2_SCHEMA!r}")
    if not _is_non_empty_str(obj.get("scenario_id")):
        errors.append("scenario.scenario_id must be a non-empty string")
    if obj.get("synthetic") is not True:
        errors.append("scenario.synthetic must be true")
    if not _is_non_empty_str(obj.get("disclaimer")):
        errors.append("scenario.disclaimer must be a non-empty string")

    horizon = obj.get("horizon_days")
    if not isinstance(horizon, int) or isinstance(horizon, bool) or horizon <= 0:
        errors.append("scenario.horizon_days must be a positive integer")

    pop = obj.get("population")
    if (
        not isinstance(pop, dict)
        or not isinstance(pop.get("residents"), int)
        or isinstance(pop.get("residents"), bool)
        or pop["residents"] <= 0
    ):
        errors.append("scenario.population.residents must be a positive integer")

    resources = obj.get("resources")
    if not isinstance(resources, list) or list(resources) != list(CANONICAL_RESOURCES):
        errors.append(
            "scenario.resources must match the 9 canonical settlement resources"
        )

    sites = obj.get("sites")
    site_ids: set[str] = set()
    if not isinstance(sites, list) or not sites:
        errors.append("scenario.sites must be a non-empty list")
    else:
        for idx, site in enumerate(sites):
            if not isinstance(site, dict):
                errors.append(f"scenario.sites[{idx}] must be an object")
                continue
            if set(site.keys()) != REQUIRED_SITE_META_KEYS:
                errors.append(
                    f"scenario.sites[{idx}] must have exact keys {sorted(REQUIRED_SITE_META_KEYS)}"
                )
            sid = site.get("site_id")
            if not _is_non_empty_str(sid):
                errors.append(f"scenario.sites[{idx}].site_id must be a non-empty string")
            elif sid in site_ids:
                errors.append(f"duplicate scenario site_id: {sid!r}")
            else:
                site_ids.add(sid)
            if site.get("tier") not in VALID_SITE_TIERS:
                errors.append(
                    f"scenario.sites[{idx}].tier must be one of {sorted(VALID_SITE_TIERS)}"
                )
            if not _is_valid_number(site.get("gravity_g")):
                errors.append(
                    f"scenario.sites[{idx}].gravity_g must be a finite non-negative number"
                )
            for key in ("title", "atmosphere_mode", "resupply_mode", "source_fixture"):
                if not _is_non_empty_str(site.get(key)):
                    errors.append(
                        f"scenario.sites[{idx}].{key} must be a non-empty string"
                    )

    deferred = obj.get("deferred_sites")
    if not isinstance(deferred, list):
        errors.append("scenario.deferred_sites must be a list")
    else:
        for idx, item in enumerate(deferred):
            if not isinstance(item, dict):
                errors.append(f"scenario.deferred_sites[{idx}] must be an object")
                continue
            for key in ("site_id", "status", "boundary_ref", "reason"):
                if not _is_non_empty_str(item.get(key)):
                    errors.append(
                        f"scenario.deferred_sites[{idx}].{key} must be a non-empty string"
                    )

    zones = obj.get("zones")
    zone_ids: set[str] = set()
    farm_zone = None
    if not isinstance(zones, list) or not zones:
        errors.append("scenario.zones must be a non-empty list")
    else:
        for idx, zone in enumerate(zones):
            if not isinstance(zone, dict):
                errors.append(f"scenario.zones[{idx}] must be an object")
                continue
            zid = zone.get("zone_id")
            if not _is_non_empty_str(zid):
                errors.append(f"scenario.zones[{idx}].zone_id must be a non-empty string")
            elif zid in zone_ids:
                errors.append(f"duplicate scenario zone_id: {zid!r}")
            else:
                zone_ids.add(zid)
                if zid == ZONE_ID:
                    farm_zone = zone
            if not _is_non_empty_str(zone.get("title")):
                errors.append(f"scenario.zones[{idx}].title must be a non-empty string")
            repos = zone.get("repos")
            if (
                not isinstance(repos, list)
                or not repos
                or not all(_is_non_empty_str(r) for r in repos)
            ):
                errors.append(
                    f"scenario.zones[{idx}].repos must be a non-empty list of strings"
                )
        if farm_zone is None or REPO_NAME not in (farm_zone.get("repos") or []):
            errors.append(
                f"scenario.zones must declare repo {REPO_NAME!r} under zone {ZONE_ID!r}"
            )

    services = obj.get("services")
    if not isinstance(services, list) or not services:
        errors.append("scenario.services must be a non-empty list")
    else:
        seen_sids: set[str] = set()
        for idx, svc in enumerate(services):
            if not isinstance(svc, dict):
                errors.append(f"scenario.services[{idx}] must be an object")
                continue
            sid = svc.get("service_id")
            if not _is_non_empty_str(sid):
                errors.append(
                    f"scenario.services[{idx}].service_id must be a non-empty string"
                )
            elif sid in seen_sids:
                errors.append(f"duplicate scenario service_id: {sid!r}")
            else:
                seen_sids.add(sid)
            if svc.get("provider_zone") not in zone_ids:
                errors.append(
                    f"scenario.services[{idx}].provider_zone {svc.get('provider_zone')!r} "
                    "is not a declared zone_id"
                )
            if not _is_non_empty_str(svc.get("description")):
                errors.append(
                    f"scenario.services[{idx}].description must be a non-empty string"
                )

    return errors


def load_settlement_scenario_v2(
    scenario_path: Path | str = DEFAULT_SCENARIO_V2_PATH,
    *,
    expected_sha256: str | None = None,
) -> tuple[dict[str, Any], str]:
    """Load and validate a settlement-scenario/2 file and return (scenario, sha256)."""
    obj, raw = load_strict_json(scenario_path)
    digest = sha256_bytes(raw)
    if expected_sha256 is not None and digest != expected_sha256:
        raise SettlementError(
            f"scenario SHA-256 mismatch: expected {expected_sha256}, got {digest}"
        )
    errors = validate_settlement_scenario_v2(obj)
    if errors:
        raise SettlementError("invalid settlement-scenario/2:\n- " + "\n- ".join(errors))
    return obj, digest


def _validate_resource_list(
    resources: Any,
    canonical_resources: list[str],
    prefix: str,
) -> list[str]:
    errors: list[str] = []
    canonical_set = set(canonical_resources)
    seen_resources: set[str] = set()
    seen_pairs: set[tuple[str, str]] = set()
    if not isinstance(resources, list):
        return [f"{prefix} must be a list"]

    for idx, entry in enumerate(resources):
        ep = f"{prefix}[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{ep} must be an object")
            continue
        ekeys = set(entry.keys())
        emissing = sorted(REQUIRED_RESOURCE_KEYS - ekeys)
        eextra = sorted(ekeys - REQUIRED_RESOURCE_KEYS)
        if emissing:
            errors.append(f"{ep} missing keys: {', '.join(emissing)}")
        if eextra:
            errors.append(f"{ep} unexpected keys: {', '.join(eextra)}")

        res = entry.get("resource")
        if res not in canonical_set:
            errors.append(f"{ep}.resource {res!r} is not in scenario.resources")
        else:
            seen_resources.add(res)

        direction = entry.get("direction")
        if direction not in VALID_DIRECTIONS:
            errors.append(f"{ep}.direction must be 'demand' or 'supply'")
        elif res in canonical_set:
            pair = (res, direction)
            if pair in seen_pairs:
                errors.append(f"{ep} duplicates resource+direction {pair}")
            seen_pairs.add(pair)

        status = entry.get("status")
        value = entry.get("value")
        if status not in VALID_RESOURCE_STATUSES:
            errors.append(f"{ep}.status invalid: {status!r}")
        elif status == "not_assessed":
            if value is not None:
                errors.append(f"{ep}.value must be null when status is 'not_assessed'")
        else:
            if value is None or not _is_valid_number(value):
                errors.append(
                    f"{ep}.value must be a finite non-negative number when status is {status!r}"
                )

        if not _is_non_empty_str(entry.get("basis")):
            errors.append(f"{ep}.basis must be a non-empty string")
        if not _is_non_empty_str(entry.get("source_ref")):
            errors.append(f"{ep}.source_ref must be a non-empty string")

    missing = [r for r in canonical_resources if r not in seen_resources]
    if missing:
        errors.append(
            f"{prefix} must cover all {len(canonical_resources)} canonical resources; "
            f"missing: {', '.join(missing)}"
        )
    return errors


def validate_settlement_contribution_v2(
    obj: Any,
    scenario: dict[str, Any],
    expected_scenario_sha256: str,
) -> list[str]:
    """Validate a settlement-contribution/2 object against a loaded v2 scenario."""
    errors: list[str] = []
    if not isinstance(obj, dict):
        return ["contribution root must be a JSON object"]

    keys = set(obj.keys())
    missing = sorted(REQUIRED_CONTRIBUTION_V2_KEYS - keys)
    extra = sorted(keys - REQUIRED_CONTRIBUTION_V2_KEYS)
    if missing:
        errors.append(f"missing required top-level keys: {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected top-level keys: {', '.join(extra)}")

    if obj.get("schema") != CONTRIBUTION_V2_SCHEMA:
        errors.append(
            f"schema must be {CONTRIBUTION_V2_SCHEMA!r}, got {obj.get('schema')!r}"
        )
    if obj.get("scenario_id") != scenario["scenario_id"]:
        errors.append(
            f"scenario_id must be {scenario['scenario_id']!r}, got {obj.get('scenario_id')!r}"
        )

    sha = obj.get("scenario_sha256")
    if not isinstance(sha, str) or not SHA256_RE.match(sha):
        errors.append("scenario_sha256 must be a 64-character lowercase hex string")
    elif sha != expected_scenario_sha256:
        errors.append(
            f"scenario_sha256 mismatch: expected {expected_scenario_sha256}, got {sha}"
        )

    if obj.get("synthetic") is not True:
        errors.append("synthetic must be boolean true")

    zone_map = {z["zone_id"]: set(z["repos"]) for z in scenario["zones"]}
    zone_id = obj.get("zone_id")
    repo = obj.get("repo")
    if not _is_non_empty_str(zone_id) or zone_id not in zone_map:
        errors.append(f"zone_id {zone_id!r} is not declared in scenario.zones")
    if not _is_non_empty_str(repo):
        errors.append("repo must be a non-empty string")
    elif zone_id in zone_map and repo not in zone_map[zone_id]:
        errors.append(f"repo {repo!r} is not listed under zone {zone_id!r}")

    if not _is_non_empty_str(obj.get("generated_by")):
        errors.append("generated_by must be a non-empty string")

    expected_site_ids = [s["site_id"] for s in scenario["sites"]]
    expected_site_set = set(expected_site_ids)
    canonical_resources = list(scenario["resources"])
    site_profiles = obj.get("site_profiles")
    seen_sites: set[str] = set()
    if not isinstance(site_profiles, list):
        errors.append("site_profiles must be a list")
    else:
        for idx, sp in enumerate(site_profiles):
            sp_prefix = f"site_profiles[{idx}]"
            if not isinstance(sp, dict):
                errors.append(f"{sp_prefix} must be an object")
                continue
            sp_keys = set(sp.keys())
            smissing = sorted(REQUIRED_SITE_PROFILE_KEYS - sp_keys)
            sextra = sorted(sp_keys - REQUIRED_SITE_PROFILE_KEYS)
            if smissing:
                errors.append(f"{sp_prefix} missing keys: {', '.join(smissing)}")
            if sextra:
                errors.append(f"{sp_prefix} unexpected keys: {', '.join(sextra)}")
            sid = sp.get("site_id")
            if sid not in expected_site_set:
                errors.append(
                    f"{sp_prefix}.site_id {sid!r} is not declared in scenario.sites"
                )
            elif sid in seen_sites:
                errors.append(f"{sp_prefix} duplicates site_id {sid!r}")
            else:
                seen_sites.add(sid)
            app = sp.get("applicability")
            if app not in VALID_APPLICABILITIES:
                errors.append(
                    f"{sp_prefix}.applicability must be one of {sorted(VALID_APPLICABILITIES)}"
                )
            if not _is_non_empty_str(sp.get("applicability_note")):
                errors.append(f"{sp_prefix}.applicability_note must be a non-empty string")
            errors.extend(
                _validate_resource_list(
                    sp.get("resources"),
                    canonical_resources,
                    f"{sp_prefix}.resources",
                )
            )
        missing_sites = [s for s in expected_site_ids if s not in seen_sites]
        if missing_sites:
            errors.append(
                f"site_profiles must cover all {len(expected_site_ids)} scenario sites; "
                f"missing: {', '.join(missing_sites)}"
            )

    canonical_service_ids = {s["service_id"] for s in scenario["services"]}
    services = obj.get("services")
    seen_svc: set[tuple[str, str, str | None]] = set()
    if not isinstance(services, list):
        errors.append("services must be a list")
    else:
        for idx, entry in enumerate(services):
            prefix = f"services[{idx}]"
            if not isinstance(entry, dict):
                errors.append(f"{prefix} must be an object")
                continue
            if set(entry.keys()) != REQUIRED_SERVICE_KEYS:
                errors.append(
                    f"{prefix} must have exact keys {sorted(REQUIRED_SERVICE_KEYS)}"
                )
            sid = entry.get("service_id")
            if not isinstance(sid, str) or (
                sid not in canonical_service_ids
                and not EXTENSION_SERVICE_RE.match(sid)
            ):
                errors.append(f"{prefix}.service_id {sid!r} is not allowed")
            direction = entry.get("direction")
            if direction not in VALID_SERVICE_DIRECTIONS:
                errors.append(f"{prefix}.direction must be 'provides' or 'needs'")
            czone = entry.get("counterpart_zone")
            if czone is not None and czone not in zone_map:
                errors.append(
                    f"{prefix}.counterpart_zone {czone!r} must be null or a declared zone_id"
                )
            status = entry.get("status")
            if status not in VALID_SERVICE_STATUSES:
                errors.append(f"{prefix}.status invalid: {status!r}")
            if not _is_non_empty_str(entry.get("description")):
                errors.append(f"{prefix}.description must be a non-empty string")
            if (
                isinstance(sid, str)
                and isinstance(direction, str)
                and (czone is None or isinstance(czone, str))
            ):
                key = (sid, direction, czone)
                if key in seen_svc:
                    errors.append(f"{prefix} duplicates service entry {key}")
                seen_svc.add(key)

    dependencies = obj.get("dependencies")
    seen_deps: set[tuple[str, str]] = set()
    if not isinstance(dependencies, list):
        errors.append("dependencies must be a list")
    else:
        for idx, entry in enumerate(dependencies):
            prefix = f"dependencies[{idx}]"
            if (
                not isinstance(entry, dict)
                or set(entry.keys()) != REQUIRED_DEPENDENCY_KEYS
            ):
                errors.append(
                    f"{prefix} must have exact keys {sorted(REQUIRED_DEPENDENCY_KEYS)}"
                )
                continue
            on_repo = entry.get("on_repo")
            reason = entry.get("reason")
            if not _is_non_empty_str(on_repo):
                errors.append(f"{prefix}.on_repo must be a non-empty string")
            if not _is_non_empty_str(reason):
                errors.append(f"{prefix}.reason must be a non-empty string")
            if isinstance(on_repo, str) and isinstance(reason, str):
                pair = (on_repo, reason)
                if pair in seen_deps:
                    errors.append(f"{prefix} duplicates dependency {pair}")
                seen_deps.add(pair)

    gates = obj.get("gates")
    if not isinstance(gates, list) or not all(_is_non_empty_str(g) for g in gates):
        errors.append("gates must be a list of non-empty strings")
    elif len(set(gates)) != len(gates):
        errors.append("gates must not contain duplicates")

    return errors


def _round_band(band: dict[str, Decimal]) -> dict[str, float]:
    return {k: _round6(band[k]) for k in ("low", "reference", "high")}


def compute_caloric_sensitivity(
    *,
    scenario: dict[str, Any],
    scenario_sha256: str,
    campus_config_path: Path | str = DEFAULT_CAMPUS_CONFIG_PATH,
    repo_root: Path = REPO_ROOT,
) -> tuple[dict[str, Any], dict[str, dict[str, Decimal]]]:
    """Compute opt-in low/reference/high caloric-band sensitivity from campus crops.

    Returns ``(sensitivity_doc, site_kcal_decimals)`` where every emitted value
    is strictly labeled ``declared_assumption`` (never ``derived`` or
    agronomically calibrated).
    """
    campus_path = Path(campus_config_path)
    campus_cfg = load_scenario(str(campus_path))
    rows = crop_rows(campus_cfg)

    zone_count = int(campus_cfg["campus"]["zone_count"])
    lit_per_zone = _to_decimal(campus_cfg["campus"]["lit_area_m2_per_zone"])
    indoor_zone_fp = Decimal(zone_count) * lit_per_zone
    packhouse_area = _to_decimal(campus_cfg["campus"]["packhouse_area_m2"])
    screenhouse_area = _to_decimal(campus_cfg["campus"]["screenhouse_area_m2"])

    residents = int(scenario["population"]["residents"])
    ref_demand_kcal = Decimal(residents) * REFERENCE_DIETARY_KCAL_PER_RESIDENT_DAY

    crop_entries: list[dict[str, Any]] = []
    full_annual_kg = Decimal(0)
    full_daily_fresh = Decimal(0)
    full_daily_edible = Decimal(0)
    full_band = {"low": Decimal(0), "reference": Decimal(0), "high": Decimal(0)}

    indoor_annual_kg = Decimal(0)
    indoor_daily_fresh = Decimal(0)
    indoor_daily_edible = Decimal(0)
    indoor_band = {"low": Decimal(0), "reference": Decimal(0), "high": Decimal(0)}
    indoor_crop_count = 0
    excluded_from_indoor: list[str] = []

    for row in rows:
        crop_name = row["name"]
        if crop_name not in CALORIC_BAND_REFERENCE_TABLE:
            raise SettlementError(
                f"no caloric-band reference entry defined for crop {crop_name!r}"
            )
        ref = CALORIC_BAND_REFERENCE_TABLE[crop_name]
        edible_frac: Decimal = ref["edible_fraction"]
        if not (Decimal(0) < edible_frac <= Decimal(1)):
            raise SettlementError(
                f"invalid edible_fraction {edible_frac} for crop {crop_name!r}"
            )
        if not (Decimal(0) < ref["low"] <= ref["reference"] <= ref["high"]):
            raise SettlementError(
                f"invalid low/reference/high kcal ordering for crop {crop_name!r}"
            )

        annual_kg = _to_decimal(row["annual_kg"])
        daily_fresh = annual_kg / Decimal(365)
        daily_edible = daily_fresh * edible_frac
        as_harvested_band = {
            b: edible_frac * ref[b] for b in ("low", "reference", "high")
        }
        daily_kcal_band = {
            b: daily_edible * ref[b] for b in ("low", "reference", "high")
        }

        is_screenhouse = bool(row["screenhouse"])
        full_annual_kg += annual_kg
        full_daily_fresh += daily_fresh
        full_daily_edible += daily_edible
        for b in ("low", "reference", "high"):
            full_band[b] += daily_kcal_band[b]

        if is_screenhouse:
            excluded_from_indoor.append(crop_name)
        else:
            indoor_crop_count += 1
            indoor_annual_kg += annual_kg
            indoor_daily_fresh += daily_fresh
            indoor_daily_edible += daily_edible
            for b in ("low", "reference", "high"):
                indoor_band[b] += daily_kcal_band[b]

        crop_entries.append(
            {
                "name": crop_name,
                "system": row["system"],
                "screenhouse": is_screenhouse,
                "included_in_enclosed_indoor": not is_screenhouse,
                "area_m2": _round6(_to_decimal(row["area_m2"])),
                "cycles_per_year": _round6(_to_decimal(row["cycles_per_year"])),
                "annual_fresh_kg": _round6(annual_kg),
                "daily_fresh_kg": _round6(daily_fresh),
                "edible_fraction": _round6(edible_frac),
                "edible_fraction_note": ref["edible_fraction_note"],
                "kcal_per_kg_edible_band": {
                    b: _round6(ref[b]) for b in ("low", "reference", "high")
                },
                "kcal_per_kg_fresh_as_harvested_band": _round_band(as_harvested_band),
                "daily_kcal_band": _round_band(daily_kcal_band),
                "reference_category_note": ref["reference_category_note"],
                "status": "declared_assumption",
            }
        )

    site_sensitivity: list[dict[str, Any]] = []
    site_kcal_decimals: dict[str, dict[str, Decimal]] = {}

    for site_id in sorted(s["site_id"] for s in scenario["sites"]):
        if site_id not in SITE_FARM_PROFILES:
            raise SettlementError(
                f"no farm site profile mapping defined for scenario site_id {site_id!r}"
            )
        spec = SITE_FARM_PROFILES[site_id]
        mode = spec["mode"]
        if mode == "earth_full_campus":
            deployed_zones = zone_count
            scale_frac = Decimal(1)
            deployed_floor = indoor_zone_fp + packhouse_area + screenhouse_area
            base_daily_fresh = full_daily_fresh
            base_band = full_band
        elif mode == "subsurface_enclosed_indoor":
            deployed_zones = zone_count
            scale_frac = Decimal(1)
            deployed_floor = indoor_zone_fp + packhouse_area
            base_daily_fresh = indoor_daily_fresh
            base_band = indoor_band
        elif mode == "compact_hydroponics_module":
            deployed_zones = int(spec["deployed_indoor_zones"])
            if zone_count <= 0 or deployed_zones > zone_count:
                raise SettlementError(
                    f"site {site_id!r} requests {deployed_zones} indoor zones but "
                    f"campus config only defines {zone_count}"
                )
            scale_frac = Decimal(deployed_zones) / Decimal(zone_count)
            deployed_floor = indoor_zone_fp * scale_frac
            base_daily_fresh = indoor_daily_fresh * scale_frac
            base_band = {b: indoor_band[b] * scale_frac for b in ("low", "reference", "high")}
        elif mode == "uncrewed_none":
            deployed_zones = 0
            scale_frac = Decimal(0)
            deployed_floor = Decimal(0)
            base_daily_fresh = Decimal(0)
            base_band = {"low": Decimal(0), "reference": Decimal(0), "high": Decimal(0)}
        else:
            raise SettlementError(f"unsupported site profile mode: {mode!r}")

        site_kcal_decimals[site_id] = base_band
        crewed = bool(spec["crewed"])
        site_demand = ref_demand_kcal if crewed else Decimal(0)
        frac_demand = (
            {
                b: _round6(base_band[b] / site_demand)
                for b in ("low", "reference", "high")
            }
            if crewed and site_demand > 0
            else None
        )

        site_sensitivity.append(
            {
                "site_id": site_id,
                "applicability": spec["applicability"],
                "crop_scope": spec["crop_scope"],
                "deployed_indoor_zones": deployed_zones,
                "total_configured_indoor_zones": zone_count,
                "indoor_zone_scale_fraction": _round6(scale_frac),
                "deployed_floor_area_m2": _round6(deployed_floor),
                "daily_fresh_kg": _round6(base_daily_fresh),
                "daily_kcal_band": _round_band(base_band),
                "emitted_contribution_kcal_per_day": _round6(base_band["reference"]),
                "emitted_status": "declared_assumption",
                "site_reference_demand_kcal_per_day": _round6(site_demand),
                "fraction_of_site_reference_demand": frac_demand,
                "demand_coverage_note": (
                    "Specialty high-value fresh crops supplement crew diet only and do not "
                    "satisfy bulk staple caloric demand."
                    if crewed
                    else "Uncrewed/tended satellite platform has 0 resident dietary demand; coverage ratio is not applicable."
                ),
            }
        )

    doc = {
        "schema": CALORIC_SENSITIVITY_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha256,
        "repo": REPO_NAME,
        "zone_id": ZONE_ID,
        "synthetic": True,
        "status": "declared_assumption",
        "derived_from_agronomic_measurement": False,
        "agronomic_claim_allowed": False,
        "food_safety_claim_allowed": False,
        "sustainability": "not_assessed",
        "disclaimer": (
            "AI-assisted personal hobby and learning caloric sensitivity table for "
            "settlement-002. All kcal/kg bands and edible fractions are illustrative "
            "USDA-FoodData-Central-style placeholder ranges emitted strictly as "
            "declared_assumption—never derived or agronomically calibrated. "
            "settlement-001 artifacts remain unchanged with food_kcal_per_day=not_assessed. "
            "No agronomic, food-safety, yield, nutritional, or habitation readiness is claimed."
        ),
        "upstream_credit": (
            "Illustrative order-of-magnitude kcal/100 g and refuse/edible-fraction "
            "category concepts informed by USDA FoodData Central public food-composition "
            "categories (https://fdc.nal.usda.gov/); exact band endpoints are synthetic "
            "agent-drafted placeholders, not laboratory harvest assays."
        ),
        "source_inputs": {
            "campus_config": _display_ref(campus_path, repo_root),
            "campus_config_sha256": sha256_bytes(campus_path.read_bytes()),
        },
        "reference_population": {
            "residents": residents,
            "reference_dietary_kcal_per_resident_per_day": _round6(
                REFERENCE_DIETARY_KCAL_PER_RESIDENT_DAY
            ),
            "total_reference_demand_kcal_per_day": _round6(ref_demand_kcal),
            "status": "declared_assumption",
        },
        "crops": crop_entries,
        "aggregates": {
            "full_campus_6_crops": {
                "crop_count": len(crop_entries),
                "annual_fresh_kg": _round6(full_annual_kg),
                "daily_fresh_kg": _round6(full_daily_fresh),
                "daily_edible_kg": _round6(full_daily_edible),
                "daily_kcal_band": _round_band(full_band),
                "fraction_of_24_resident_reference_demand": {
                    b: _round6(full_band[b] / ref_demand_kcal)
                    for b in ("low", "reference", "high")
                },
            },
            "enclosed_indoor_5_crops": {
                "crop_count": indoor_crop_count,
                "excluded_crops": excluded_from_indoor,
                "annual_fresh_kg": _round6(indoor_annual_kg),
                "daily_fresh_kg": _round6(indoor_daily_fresh),
                "daily_edible_kg": _round6(indoor_daily_edible),
                "daily_kcal_band": _round_band(indoor_band),
                "fraction_of_24_resident_reference_demand": {
                    b: _round6(indoor_band[b] / ref_demand_kcal)
                    for b in ("low", "reference", "high")
                },
            },
        },
        "site_sensitivity": site_sensitivity,
        "generated_by": GENERATED_BY_V2_DEFAULT,
    }
    return doc, site_kcal_decimals


def _unmodeled_common_resources(
    *,
    site_id: str,
    src: dict[str, str],
    roles: dict[str, Any],
    day_count: int,
    chem_desc: str,
    uncrewed: bool = False,
) -> dict[str, dict[str, Any]]:
    prefix = (
        f"No farm module is deployed on {site_id}, and "
        if uncrewed
        else ""
    )
    return {
        "crew_hours_per_day": {
            "resource": "crew_hours_per_day",
            "direction": "demand",
            "value": None,
            "status": "not_assessed",
            "basis": (
                f"{prefix}{src['machinery_schedule']} explicitly notes that no labor "
                "schedule or safety review is modeled (its single role_class='human' "
                f"task averages {_fmt(roles['attended_tooling_human_hours_per_day'])} "
                f"h/day across {day_count} days as an attended-tooling electrical load "
                f"placeholder only), and {src['campus_config']} / {src['indoor_config']} "
                "model no agronomic, harvest, or packhouse crew hours; "
                "crew_hours_per_day is not imputed."
            ),
            "source_ref": f"{src['machinery_schedule']}; src/floridafarm/machinery.py",
        },
        "drone_flight_minutes_per_day": {
            "resource": "drone_flight_minutes_per_day",
            "direction": "demand",
            "value": None,
            "status": "not_assessed",
            "basis": (
                f"{prefix}rural-florida-agriculture models indoor, screenhouse, and "
                "dry-yard ground schedules only and contains no aerial drone "
                "flight-minutes fixture; aerial inspection is declared as a planned "
                "service need from drone-ops and is not imputed."
            ),
            "source_ref": "docs/resilience-and-automation.md",
        },
        "oxygen_kg_per_day": {
            "resource": "oxygen_kg_per_day",
            "direction": "supply",
            "value": None,
            "status": "not_assessed",
            "basis": (
                f"{prefix}rural-florida-agriculture does not model crop photosynthetic "
                "O2 release or canopy CO2/O2 gas exchange; oxygen_kg_per_day is not "
                "imputed."
            ),
            "source_ref": "docs/indoor-simulation.md",
        },
        "consumables_kg_per_day": {
            "resource": "consumables_kg_per_day",
            "direction": "demand",
            "value": None,
            "status": "not_assessed",
            "basis": (
                f"{prefix}chemical_inventory in {src['indoor_config']} tracks static "
                f"stock and reserve metadata only ({chem_desc}) and deliberately "
                "models no daily dosing, mixing, or consumption rate (kg/day); "
                "consumables_kg_per_day is not imputed."
            ),
            "source_ref": f"{src['indoor_config']}; docs/indoor-simulation.md",
        },
    }


def _build_site_profile(
    *,
    site_meta: dict[str, Any],
    rollup: dict[str, Any],
    humanoid_kwh_per_day: Decimal,
    outdoor_yard_kwh_per_day: Decimal,
    zone_count: int,
    caloric_doc: dict[str, Any],
    site_kcal_band: dict[str, Decimal],
    scenario_ref: str,
    caloric_ref: str,
) -> dict[str, Any]:
    site_id = site_meta["site_id"]
    spec = SITE_FARM_PROFILES[site_id]
    mode = spec["mode"]

    src = rollup["sources"]
    elec = rollup["electricity"]
    water = rollup["water"]
    area = rollup["area"]
    roles = rollup["roles"]
    yard_ref = rollup["yard_rehearsal_reference"]
    chem = rollup["chemical_inventory"]
    day_count = rollup["dispatch_day_count"]
    yard_humanoid_h = yard_ref["hours_by_role"].get("humanoid-concept", 0.0)

    chem_desc = "; ".join(
        f"{rec['name']}={_fmt(rec['stock_amount'])} {rec['unit']} "
        f"(reserve {_fmt(rec['reserve_amount'])} {rec['unit']}, {rec['reserve_status']})"
        for rec in chem["records"]
    )

    indoor_req_kwh = _to_decimal(elec["indoor_requested_kwh_per_day"])
    enclosed_indoor_elec = indoor_req_kwh + humanoid_kwh_per_day
    water_net = _to_decimal(water["net_external_demand_l_per_day"])
    indoor_zone_fp = _to_decimal(area["indoor_zone_footprint_m2"])
    packhouse_area = _to_decimal(area["packhouse_area_m2"])
    screenhouse_area = _to_decimal(area["screenhouse_area_m2"])
    enclosed_floor = indoor_zone_fp + packhouse_area
    robot_h = (
        Decimal(roles["machinery_dispatch_minutes_total_by_role"]["humanoid-concept"])
        / Decimal(60)
        / Decimal(day_count)
    )

    unmodeled = _unmodeled_common_resources(
        site_id=site_id,
        src=src,
        roles=roles,
        day_count=day_count,
        chem_desc=chem_desc,
        uncrewed=(mode == "uncrewed_none"),
    )

    kcal_ref = _round6(site_kcal_band["reference"])
    kcal_low = _round6(site_kcal_band["low"])
    kcal_high = _round6(site_kcal_band["high"])

    if mode == "earth_full_campus":
        agg = caloric_doc["aggregates"]["full_campus_6_crops"]
        by_res = {
            "electricity_kwh_per_day": {
                "resource": "electricity_kwh_per_day",
                "direction": "demand",
                "value": elec["total_gross_demand_kwh_per_day"],
                "status": "derived",
                "basis": (
                    f"Daily gross farm electrical demand from {src['indoor_config']} and "
                    f"{day_count}-day {src['machinery_schedule']}: "
                    f"{_fmt(indoor_req_kwh)} kWh/day indoor requested loads "
                    f"(critical + noncritical) + {_fmt(elec['machinery_requested_kwh_per_day'])} "
                    f"kWh/day mean recurring machinery dispatch "
                    f"({_fmt(elec['machinery_requested_kwh_total'])} kWh / {day_count} days; "
                    "one-time construction energy added = 0 kWh). Above-ground Florida PV "
                    f"({_fmt(elec['above_ground_solar_available_kwh_per_day'])} kWh/day) is not "
                    "credited as earth-subsurface utility supply, and the overlapping single-day "
                    f"{src['yard_tasks']} rehearsal ({_fmt(yard_ref['tasks_requested_kwh'])} "
                    "kWh/day) is retained as a cross-check only."
                ),
                "source_ref": f"{src['indoor_config']}; {src['machinery_schedule']}",
            },
            "water_l_per_day": {
                "resource": "water_l_per_day",
                "direction": "demand",
                "value": water["net_external_demand_l_per_day"],
                "status": "derived",
                "basis": (
                    f"Daily net external water demand from {src['indoor_config']} averaged "
                    f"across {day_count}-day {src['machinery_schedule']}: "
                    f"{_fmt(water['indoor_withdrawal_l_per_day'])} L/day gross withdrawal minus "
                    f"{_fmt(water['indoor_coupled_recovery_l_per_day'])} L/day internal "
                    f"power-coupled recovery = {_fmt(water_net)} L/day "
                    f"({_fmt(water['scheduled_makeup_l_per_day'])} L/day scheduled makeup, "
                    f"{_fmt(water['mean_shortfall_l_per_day'])} L/day mean storm shortfall). "
                    "Above-ground Florida rainwater harvest is not credited as earth-subsurface "
                    "utility supply."
                ),
                "source_ref": f"{src['indoor_config']}; {src['machinery_schedule']}",
            },
            "floor_area_m2": {
                "resource": "floor_area_m2",
                "direction": "demand",
                "value": area["total_floor_area_m2"],
                "status": "derived",
                "basis": (
                    f"Campus ground floor footprint from {src['campus_config']} via "
                    "floridafarm.model: indoor grow-zone footprint "
                    f"({_fmt(indoor_zone_fp)} m2) + packhouse ({_fmt(packhouse_area)} m2) "
                    f"+ citrus screenhouse ({_fmt(screenhouse_area)} m2) = "
                    f"{_fmt(area['total_floor_area_m2'])} m2 (supporting "
                    f"{_fmt(area['campus_canopy_area_m2'])} m2 stacked indoor canopy; "
                    f"{src['indoor_config']} models {_fmt(area['indoor_fixture_lit_area_m2'])} "
                    "m2 lit crop area)."
                ),
                "source_ref": src["campus_config"],
            },
            "robot_hours_per_day": {
                "resource": "robot_hours_per_day",
                "direction": "demand",
                "value": roles["robot_hours_per_day"],
                "status": "derived",
                "basis": (
                    f"Mean daily role_class='humanoid-concept' scheduled task duration from "
                    f"{day_count}-day {src['machinery_schedule']} "
                    f"({roles['machinery_dispatch_minutes_total_by_role']['humanoid-concept']} "
                    f"min / {day_count} days = {_fmt(robot_h)} h/day; single-day dry-yard "
                    f"rehearsal {src['yard_tasks']} schedules {_fmt(yard_humanoid_h)} h on an "
                    "active tote-handoff day). Tracked/wheeled OCE machinery hours stay separate."
                ),
                "source_ref": f"{src['machinery_schedule']}; {src['yard_tasks']}",
            },
            "food_kcal_per_day": {
                "resource": "food_kcal_per_day",
                "direction": "supply",
                "value": kcal_ref,
                "status": "declared_assumption",
                "basis": (
                    f"Opt-in reference caloric band across all {agg['crop_count']} crops in "
                    f"{src['campus_config']} ({_fmt(agg['annual_fresh_kg'])} kg/yr = "
                    f"{_fmt(agg['daily_fresh_kg'])} kg/day fresh mass; {_fmt(agg['daily_edible_kg'])} "
                    f"kg/day edible placeholder): reference {_fmt(kcal_ref)} kcal/day "
                    f"(sensitivity band {_fmt(kcal_low)} low to {_fmt(kcal_high)} high kcal/day; "
                    "USDA-FoodData-Central-style placeholder ranges in "
                    f"{caloric_ref}, never derived or agronomically calibrated)."
                ),
                "source_ref": f"{src['campus_config']}; {caloric_ref}",
            },
        }
    elif mode == "subsurface_enclosed_indoor":
        agg = caloric_doc["aggregates"]["enclosed_indoor_5_crops"]
        env_note = (
            "lunar 0.165 g gravity, vacuum thermal rejection, and regolith shielding"
            if site_id == "moon-subsurface"
            else "Martian 0.38 g gravity, thin-CO2 thermal rejection, and dust/perchlorate isolation"
        )
        by_res = {
            "electricity_kwh_per_day": {
                "resource": "electricity_kwh_per_day",
                "direction": "demand",
                "value": _round6(enclosed_indoor_elec),
                "status": "derived",
                "basis": (
                    f"Enclosed indoor farm + humanoid electrical demand grounded in "
                    f"{src['indoor_config']} and {day_count}-day {src['machinery_schedule']}: "
                    f"{_fmt(indoor_req_kwh)} kWh/day indoor requested loads (lighting, "
                    "dehumidification, pump skid, controls, packhouse cold room, airflow) + "
                    f"{_fmt(humanoid_kwh_per_day)} kWh/day indoor humanoid-concept charging "
                    f"= {_fmt(enclosed_indoor_elec)} kWh/day, excluding "
                    f"{_fmt(outdoor_yard_kwh_per_day)} kWh/day of above-ground Florida dry-yard "
                    f"tracked/wheeled/human tasks. Subsurface adaptation note: {env_note} are "
                    "not modeled here; above-ground PV is not credited."
                ),
                "source_ref": (
                    f"{src['indoor_config']}; {src['machinery_schedule']}; {src['campus_config']}"
                ),
            },
            "water_l_per_day": {
                "resource": "water_l_per_day",
                "direction": "demand",
                "value": water["net_external_demand_l_per_day"],
                "status": "derived",
                "basis": (
                    f"Enclosed indoor net external makeup water demand from "
                    f"{src['indoor_config']} averaged across {day_count}-day "
                    f"{src['machinery_schedule']}: {_fmt(water['indoor_withdrawal_l_per_day'])} "
                    f"L/day withdrawal minus {_fmt(water['indoor_coupled_recovery_l_per_day'])} "
                    f"L/day internal power-coupled recovery = {_fmt(water_net)} L/day. "
                    "Subsurface adaptation note: extra closed-loop condensate recovery beyond "
                    "the Florida humid-storm fixture is not assumed without a site-specific "
                    "water-recovery model."
                ),
                "source_ref": f"{src['indoor_config']}; {src['machinery_schedule']}",
            },
            "floor_area_m2": {
                "resource": "floor_area_m2",
                "direction": "demand",
                "value": _round6(enclosed_floor),
                "status": "derived",
                "basis": (
                    f"Enclosed controlled-environment floor footprint from {src['campus_config']} "
                    f"via floridafarm.model: indoor grow-zone footprint ({_fmt(indoor_zone_fp)} "
                    f"m2) + packhouse ({_fmt(packhouse_area)} m2) = {_fmt(enclosed_floor)} m2, "
                    f"excluding the {_fmt(screenhouse_area)} m2 above-ground outdoor citrus "
                    f"screenhouse (incompatible with {site_meta['atmosphere_mode']}). "
                    f"Supports {_fmt(area['campus_canopy_area_m2'])} m2 stacked indoor canopy."
                ),
                "source_ref": src["campus_config"],
            },
            "robot_hours_per_day": {
                "resource": "robot_hours_per_day",
                "direction": "demand",
                "value": roles["robot_hours_per_day"],
                "status": "derived",
                "basis": (
                    f"Mean daily role_class='humanoid-concept' scheduled tote/rack handling "
                    f"duration from {day_count}-day {src['machinery_schedule']} "
                    f"({roles['machinery_dispatch_minutes_total_by_role']['humanoid-concept']} "
                    f"min / {day_count} days = {_fmt(robot_h)} h/day; single-day rehearsal "
                    f"{src['yard_tasks']} schedules {_fmt(yard_humanoid_h)} h on an active day). "
                    "Outdoor tracked/wheeled earthmoving machinery stays separate in fabrication-yard."
                ),
                "source_ref": f"{src['machinery_schedule']}; {src['yard_tasks']}",
            },
            "food_kcal_per_day": {
                "resource": "food_kcal_per_day",
                "direction": "supply",
                "value": kcal_ref,
                "status": "declared_assumption",
                "basis": (
                    f"Opt-in reference caloric band across the {agg['crop_count']} enclosed "
                    f"indoor crops in {src['campus_config']} (excluding outdoor screenhouse "
                    f"citrus; {_fmt(agg['annual_fresh_kg'])} kg/yr = {_fmt(agg['daily_fresh_kg'])} "
                    f"kg/day fresh mass; {_fmt(agg['daily_edible_kg'])} kg/day edible placeholder): "
                    f"reference {_fmt(kcal_ref)} kcal/day (sensitivity band {_fmt(kcal_low)} low "
                    f"to {_fmt(kcal_high)} high kcal/day; USDA-FoodData-Central-style placeholder "
                    f"ranges in {caloric_ref}, never derived or agronomically calibrated)."
                ),
                "source_ref": f"{src['campus_config']}; {caloric_ref}",
            },
        }
    elif mode == "compact_hydroponics_module":
        deployed_zones = int(spec["deployed_indoor_zones"])
        scale_frac = Decimal(deployed_zones) / Decimal(zone_count)
        scaled_elec = enclosed_indoor_elec * scale_frac
        scaled_water = water_net * scale_frac
        scaled_floor = indoor_zone_fp * scale_frac
        scaled_robot = robot_h * scale_frac
        agg = caloric_doc["aggregates"]["enclosed_indoor_5_crops"]
        site_sens = next(
            row for row in caloric_doc["site_sensitivity"] if row["site_id"] == site_id
        )
        scaled_fresh = _to_decimal(site_sens["daily_fresh_kg"])
        scale_label = f"{deployed_zones}/{zone_count} indoor grow zones ({_fmt(scale_frac)}x)"

        by_res = {
            "electricity_kwh_per_day": {
                "resource": "electricity_kwh_per_day",
                "direction": "demand",
                "value": _round6(scaled_elec),
                "status": "declared_assumption",
                "basis": (
                    f"Compact indoor hydroponics module electrical demand for {site_id}: "
                    f"linear {scale_label} scaling of the enclosed indoor + humanoid baseline "
                    f"({_fmt(enclosed_indoor_elec)} kWh/day = {_fmt(indoor_req_kwh)} indoor + "
                    f"{_fmt(humanoid_kwh_per_day)} humanoid) = {_fmt(scaled_elec)} kWh/day; "
                    "excludes outdoor dry-yard machinery and above-ground PV."
                ),
                "source_ref": (
                    f"{src['indoor_config']}; {src['machinery_schedule']}; {src['campus_config']}"
                ),
            },
            "water_l_per_day": {
                "resource": "water_l_per_day",
                "direction": "demand",
                "value": _round6(scaled_water),
                "status": "declared_assumption",
                "basis": (
                    f"Compact indoor hydroponics module net external water demand for {site_id}: "
                    f"linear {scale_label} scaling of the indoor net external demand "
                    f"({_fmt(water_net)} L/day from {src['indoor_config']} averaged over "
                    f"{day_count}-day {src['machinery_schedule']}) = {_fmt(scaled_water)} L/day."
                ),
                "source_ref": (
                    f"{src['indoor_config']}; {src['machinery_schedule']}; {src['campus_config']}"
                ),
            },
            "floor_area_m2": {
                "resource": "floor_area_m2",
                "direction": "demand",
                "value": _round6(scaled_floor),
                "status": "declared_assumption",
                "basis": (
                    f"Compact indoor hydroponics module floor area for {site_id}: "
                    f"{scale_label} of the {_fmt(indoor_zone_fp)} m2 indoor grow-zone footprint "
                    f"in {src['campus_config']} = {_fmt(scaled_floor)} m2 (excludes separate "
                    f"{_fmt(packhouse_area)} m2 packhouse and {_fmt(screenhouse_area)} m2 "
                    "outdoor citrus screenhouse)."
                ),
                "source_ref": src["campus_config"],
            },
            "robot_hours_per_day": {
                "resource": "robot_hours_per_day",
                "direction": "demand",
                "value": _round6(scaled_robot),
                "status": "declared_assumption",
                "basis": (
                    f"Compact indoor hydroponics module robot tending demand for {site_id}: "
                    f"linear {scale_label} scaling of the {_fmt(robot_h)} h/day supervised "
                    f"humanoid-concept baseline from {src['machinery_schedule']} = "
                    f"{_fmt(scaled_robot)} h/day."
                ),
                "source_ref": f"{src['machinery_schedule']}; {src['campus_config']}",
            },
            "food_kcal_per_day": {
                "resource": "food_kcal_per_day",
                "direction": "supply",
                "value": kcal_ref,
                "status": "declared_assumption",
                "basis": (
                    f"Compact indoor hydroponics module supplemental fresh-produce caloric "
                    f"supply for {site_id}: {scale_label} scaling of the {agg['crop_count']} "
                    f"enclosed indoor crops ({_fmt(scaled_fresh)} kg/day fresh mass) under "
                    f"{caloric_ref} reference band = {_fmt(kcal_ref)} kcal/day (sensitivity "
                    f"band {_fmt(kcal_low)} low to {_fmt(kcal_high)} high kcal/day; "
                    "declared_assumption placeholder only, never derived or calibrated)."
                ),
                "source_ref": f"{src['campus_config']}; {caloric_ref}",
            },
        }
    elif mode == "uncrewed_none":
        by_res = {
            "electricity_kwh_per_day": {
                "resource": "electricity_kwh_per_day",
                "direction": "demand",
                "value": 0.0,
                "status": "declared_assumption",
                "basis": (
                    "No controlled-environment farm module is deployed on the uncrewed or "
                    "periodically tended satellite platform; farm electrical demand is 0 kWh/day."
                ),
                "source_ref": scenario_ref,
            },
            "water_l_per_day": {
                "resource": "water_l_per_day",
                "direction": "demand",
                "value": 0.0,
                "status": "declared_assumption",
                "basis": (
                    "No controlled-environment farm module is deployed on the uncrewed or "
                    "periodically tended satellite platform; farm water demand is 0 L/day."
                ),
                "source_ref": scenario_ref,
            },
            "floor_area_m2": {
                "resource": "floor_area_m2",
                "direction": "demand",
                "value": 0.0,
                "status": "declared_assumption",
                "basis": (
                    "No controlled-environment farm module is deployed on the uncrewed or "
                    "periodically tended satellite platform; farm floor area demand is 0 m2."
                ),
                "source_ref": scenario_ref,
            },
            "robot_hours_per_day": {
                "resource": "robot_hours_per_day",
                "direction": "demand",
                "value": 0.0,
                "status": "declared_assumption",
                "basis": (
                    "No controlled-environment farm module is deployed on the uncrewed or "
                    "periodically tended satellite platform; farm robot tending demand is 0 h/day."
                ),
                "source_ref": scenario_ref,
            },
            "food_kcal_per_day": {
                "resource": "food_kcal_per_day",
                "direction": "supply",
                "value": 0.0,
                "status": "declared_assumption",
                "basis": (
                    "No controlled-environment farm module is deployed on the uncrewed or "
                    "periodically tended satellite platform; farm caloric food supply is "
                    "0 kcal/day (consistent with 0 resident dietary demand)."
                ),
                "source_ref": f"{scenario_ref}; {caloric_ref}",
            },
        }
    else:
        raise SettlementError(f"unsupported site mode {mode!r} for {site_id!r}")

    by_res.update(unmodeled)
    ordered_resources = [by_res[res_name] for res_name in CANONICAL_RESOURCES]

    return {
        "site_id": site_id,
        "applicability": spec["applicability"],
        "applicability_note": spec["applicability_note"],
        "resources": ordered_resources,
    }


def build_settlement_multisite_contribution(
    *,
    scenario_path: Path | str = DEFAULT_SCENARIO_V2_PATH,
    expected_scenario_sha256: str | None = None,
    campus_config_path: Path | str = DEFAULT_CAMPUS_CONFIG_PATH,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    machinery_schedule_path: Path | str = DEFAULT_MACHINERY_SCHEDULE_PATH,
    yard_tasks_path: Path | str = DEFAULT_YARD_TASKS_PATH,
    equipment_manifest_path: Path | str = DEFAULT_EQUIPMENT_MANIFEST_PATH,
    expected_equipment_sha256: str = PINNED_EQUIPMENT_MANIFEST_SHA256,
    caloric_ref: str = "examples/settlement-002/caloric-sensitivity.json",
    repo_root: Path = REPO_ROOT,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Build ``(contribution_v2, caloric_sensitivity, daily_rollup)`` for settlement-002."""
    scenario_p = Path(scenario_path)
    scenario, scenario_sha = load_settlement_scenario_v2(
        scenario_p,
        expected_sha256=expected_scenario_sha256,
    )

    rollup = compute_daily_settlement_rollup(
        campus_config_path=campus_config_path,
        indoor_config_path=indoor_config_path,
        machinery_schedule_path=machinery_schedule_path,
        yard_tasks_path=yard_tasks_path,
        equipment_manifest_path=equipment_manifest_path,
        expected_equipment_sha256=expected_equipment_sha256,
        repo_root=repo_root,
    )

    dispatch = simulate_machinery_dispatch(
        Path(indoor_config_path),
        Path(machinery_schedule_path),
        Path(equipment_manifest_path),
        expected_equipment_sha256,
    )
    day_count = len(dispatch["days"])
    day_count_dec = Decimal(day_count)
    humanoid_kwh_total = _to_decimal(
        dispatch["totals"]["by_role"]["humanoid-concept"]["requested_kwh"]
    )
    humanoid_kwh_per_day = humanoid_kwh_total / day_count_dec
    machinery_total_kwh_per_day = (
        _to_decimal(dispatch["totals"]["machinery_requested_kwh"]) / day_count_dec
    )
    outdoor_yard_kwh_per_day = max(
        Decimal(0), machinery_total_kwh_per_day - humanoid_kwh_per_day
    )

    campus_cfg = load_scenario(str(campus_config_path))
    zone_count = int(campus_cfg["campus"]["zone_count"])

    caloric_doc, site_kcal_decimals = compute_caloric_sensitivity(
        scenario=scenario,
        scenario_sha256=scenario_sha,
        campus_config_path=campus_config_path,
        repo_root=repo_root,
    )

    scenario_ref = _display_ref(scenario_p, repo_root)
    site_profiles = [
        _build_site_profile(
            site_meta=site_meta,
            rollup=rollup,
            humanoid_kwh_per_day=humanoid_kwh_per_day,
            outdoor_yard_kwh_per_day=outdoor_yard_kwh_per_day,
            zone_count=zone_count,
            caloric_doc=caloric_doc,
            site_kcal_band=site_kcal_decimals[site_meta["site_id"]],
            scenario_ref=scenario_ref,
            caloric_ref=caloric_ref,
        )
        for site_meta in scenario["sites"]
    ]
    site_profiles.sort(key=lambda sp: sp["site_id"])

    src = rollup["sources"]
    elec = rollup["electricity"]
    water = rollup["water"]
    roles = rollup["roles"]
    yard_ref = rollup["yard_rehearsal_reference"]
    yard_humanoid_h = yard_ref["hours_by_role"].get("humanoid-concept", 0.0)
    assets_list = ", ".join(rollup["manifest_assets_referenced"]) or "none"
    wp_list = ", ".join(rollup["work_package_ids_referenced"]) or "none"
    full_agg = caloric_doc["aggregates"]["full_campus_6_crops"]
    indoor_agg = caloric_doc["aggregates"]["enclosed_indoor_5_crops"]
    enclosed_elec = _to_decimal(elec["indoor_requested_kwh_per_day"]) + humanoid_kwh_per_day

    contribution: dict[str, Any] = {
        "schema": CONTRIBUTION_V2_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha,
        "repo": REPO_NAME,
        "zone_id": ZONE_ID,
        "synthetic": True,
        "site_profiles": site_profiles,
        "services": [
            {
                "service_id": "food_supply",
                "direction": "provides",
                "counterpart_zone": "life-support",
                "status": "declared_assumption",
                "description": (
                    "Controlled-environment specialty crop production across crewed sites "
                    f"({full_agg['crop_count']} crops / {_fmt(full_agg['annual_fresh_kg'])} kg/yr "
                    f"= {_fmt(full_agg['daily_kcal_band']['reference'])} kcal/day reference on "
                    f"earth-subsurface; {indoor_agg['crop_count']} enclosed indoor crops = "
                    f"{_fmt(indoor_agg['daily_kcal_band']['reference'])} kcal/day on "
                    "moon/mars-subsurface; 0.25x-0.5x compact modules on limited-envelope sites; "
                    f"0 kcal/day on uncrewed satellite-platform) using illustrative {caloric_ref} "
                    "placeholder bands; no agronomic, nutritional, or food-safety claim is made."
                ),
            },
            {
                "service_id": "power_and_water_utilities",
                "direction": "needs",
                "counterpart_zone": "life-support",
                "status": "derived",
                "description": (
                    f"Requires {_fmt(elec['total_gross_demand_kwh_per_day'])} kWh/day gross "
                    f"electricity and {_fmt(water['net_external_demand_l_per_day'])} L/day net "
                    "external makeup water on earth-subsurface, "
                    f"{_fmt(enclosed_elec)} kWh/day and {_fmt(water['net_external_demand_l_per_day'])} "
                    "L/day enclosed indoor on moon/mars-subsurface, scaled 0.25x-0.5x loads on "
                    "limited-envelope sites, and 0 on uncrewed satellite-platform (reconcilable "
                    "via synthetic-farm-water-handoff/2)."
                ),
            },
            {
                "service_id": "robot_labor",
                "direction": "needs",
                "counterpart_zone": "robotics-bay",
                "status": "derived",
                "description": (
                    f"Requires {_fmt(roles['robot_hours_per_day'])} h/day mean supervised "
                    "humanoid-concept labor on applicable Earth/Moon/Mars subsurface sites "
                    f"({src['machinery_schedule']}; {_fmt(yard_humanoid_h)} h in single-day "
                    f"{src['yard_tasks']}), scaled 0.125-0.25 h/day on limited-envelope compact "
                    "modules, and 0 h/day on uncrewed satellite-platform."
                ),
            },
            {
                "service_id": "aerial_inspection",
                "direction": "needs",
                "counterpart_zone": "drone-ops",
                "status": "planned",
                "description": (
                    "Planned autonomous perimeter, roof solar array, and citrus screenhouse "
                    "optical/telemetry inspection support on applicable surface/subsurface-coupled "
                    "Earth deployments; flight minutes remain not_assessed across all 7 sites."
                ),
            },
            {
                "service_id": "excavation_and_earthworks",
                "direction": "needs",
                "counterpart_zone": "fabrication-yard",
                "status": "derived",
                "description": (
                    "Coordinates tracked-concept and wheeled-concept dry-yard staging tasks "
                    f"referencing pinned BUNKER-01 manifest assets ({assets_list}) and "
                    f"work-package identities ({wp_list}) for earth-subsurface site staging; "
                    "one-time construction energy stays separate (0 kWh added) and BG-001..015 "
                    "remain UNRESOLVED."
                ),
            },
            {
                "service_id": "equipment_maintenance",
                "direction": "needs",
                "counterpart_zone": "fabrication-yard",
                "status": "planned",
                "description": (
                    "Planned mechanical, hydraulic, and electrical maintenance and spares "
                    "support for pump skids, dehumidification, LED fixtures, packhouse "
                    "refrigeration, and yard machinery across active growing sites; failure "
                    "rates and spare masses are not modeled here."
                ),
            },
            {
                "service_id": "fabrication_bay_time",
                "direction": "needs",
                "counterpart_zone": "fabrication-yard",
                "status": "planned",
                "description": (
                    "Planned workshop fabrication bay time for hydroponic rack brackets, "
                    "irrigation manifold fittings, NFT tray mounts, and enclosure brackets "
                    "supporting multi-site grow-zone adaptations; bay hours are not yet "
                    "modeled in farm fixtures."
                ),
            },
            {
                "service_id": "crop_trait_evidence",
                "direction": "needs",
                "counterpart_zone": "gene-editing-evidence",
                "status": "evidence_only",
                "description": (
                    "Link-only cross-map (docs/plant-trait-evidence-linkage.md) to sibling "
                    "base-editing-evidence plant-stage records (plant-cbe-2017, "
                    "plant-cbe-offtargets-2019, rice-seedcoat-cbe-2021); evidence only with "
                    "substitutes_for_environmental_control=false and no sequence/guide/dose."
                ),
            },
        ],
        "dependencies": [
            {
                "on_repo": "habitat-resource-sandbox",
                "reason": (
                    "7-site electrical utility bus, external makeup water supply, dietary "
                    "caloric balance comparison, and synthetic-farm-water-handoff/2 "
                    "reconciliation with habitat reservoirs."
                ),
            },
            {
                "on_repo": "humanoid-robotics",
                "reason": (
                    "Supervised humanoid robot labor (humanoid-concept / pocket-pal) for "
                    "dry-yard and enclosed indoor tote/rack handoff across active sites "
                    "and storm-receipt auditing."
                ),
            },
            {
                "on_repo": "open-construction-equipment",
                "reason": (
                    "Pinned BUNKER-01 component manifest identity (BF-001..008, "
                    "BW-004/005/008/009/016), yard earthworks concepts, planned equipment "
                    "maintenance, and planned fabrication_bay_time for hydroponic/irrigation "
                    "brackets (one-time construction energy kept separate at 0 kWh)."
                ),
            },
            {
                "on_repo": "follow-me-drone-agent",
                "reason": (
                    "Planned autonomous perimeter, roof PV, and screenhouse optical/telemetry "
                    "inspection flights on applicable Earth sites (flight minutes remain not_assessed)."
                ),
            },
            {
                "on_repo": "aerial-workload-study",
                "reason": (
                    "Planned aerial survey workload scheduling and coverage-gap auditing "
                    "for farm campus inspections."
                ),
            },
            {
                "on_repo": "base-editing-evidence",
                "reason": (
                    "Link-only plant-stage trait evidence cross-map "
                    "(docs/plant-trait-evidence-linkage.md; evidence only, "
                    "substitutes_for_environmental_control=false, no agronomic claim)."
                ),
            },
        ],
        "gates": [
            "Owner review and approval of synthetic settlement-002 7-site farm contribution and opt-in caloric-band sensitivity table pending.",
            "BG-001..015 remain UNRESOLVED (human authority required; constructionAuthorized=false, physical_operation_authorized=false).",
            "Sustainability remains not_assessed across all 7 modeled sites and all farm fixtures.",
            "No agronomic, food-safety, yield, nutritional, nutrient-dosing, storm-certification, site-suitability, physical, construction, or habitation readiness claimed; synthetic/illustrative prototype only.",
            (
                "Site framing mismatch explicitly noted: rural-florida-agriculture fixtures "
                "model an elevated above-ground rural Florida campus (1.2 m raised floor, "
                "no below-grade rooms); above-ground solar PV and rainwater harvest are not "
                "credited as subsurface, underwater, orbital, or sky-island utility supply, "
                "and Moon/Mars/underwater/orbital/sky-island profiles omit site-specific "
                "gravity, vacuum/pressure-vessel, thermal-rejection, dust, and radiation physics."
            ),
            (
                "Caloric food_kcal_per_day supply is emitted strictly as declared_assumption "
                f"from illustrative USDA-FoodData-Central-style low/reference/high placeholder "
                f"bands ({caloric_ref}) and is never derived or agronomically calibrated; "
                "specialty fresh crops alone do not satisfy full 24-resident staple caloric demand."
            ),
            (
                "Four canonical resources (crew_hours_per_day, drone_flight_minutes_per_day, "
                "oxygen_kg_per_day, consumables_kg_per_day) remain not_assessed (null) across "
                "all 7 sites and are never imputed."
            ),
            (
                "Integrated deep-space-ship remains deferred per "
                f"{scenario_ref} (examples/spaceship-concept-boundary.json)."
            ),
            (
                "Plant trait evidence linkage (docs/plant-trait-evidence-linkage.md) is "
                "evidence-only with substitutes_for_environmental_control=false."
            ),
        ],
        "generated_by": GENERATED_BY_V2_DEFAULT,
    }

    errors = validate_settlement_contribution_v2(contribution, scenario, scenario_sha)
    if errors:
        raise SettlementError(
            "built settlement-002 contribution failed validation: " + "; ".join(errors)
        )
    return contribution, caloric_doc, rollup


def emit_settlement_multisite_contribution(
    out_path: Path | str,
    *,
    caloric_out_path: Path | str | None = None,
    rollup_out_path: Path | str | None = None,
    scenario_path: Path | str = DEFAULT_SCENARIO_V2_PATH,
    expected_scenario_sha256: str | None = None,
    campus_config_path: Path | str = DEFAULT_CAMPUS_CONFIG_PATH,
    indoor_config_path: Path | str = DEFAULT_INDOOR_CONFIG_PATH,
    machinery_schedule_path: Path | str = DEFAULT_MACHINERY_SCHEDULE_PATH,
    yard_tasks_path: Path | str = DEFAULT_YARD_TASKS_PATH,
    equipment_manifest_path: Path | str = DEFAULT_EQUIPMENT_MANIFEST_PATH,
    expected_equipment_sha256: str = PINNED_EQUIPMENT_MANIFEST_SHA256,
    repo_root: Path = REPO_ROOT,
) -> tuple[bytes, bytes, dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Build, validate, and write canonical settlement-contribution/2 and caloric sensitivity JSON."""
    input_paths = [
        Path(scenario_path),
        Path(campus_config_path),
        Path(indoor_config_path),
        Path(machinery_schedule_path),
        Path(yard_tasks_path),
        Path(equipment_manifest_path),
    ]
    out_target = Path(out_path)
    output_paths = [out_target]
    if caloric_out_path is not None:
        output_paths.append(Path(caloric_out_path))
    if rollup_out_path is not None:
        output_paths.append(Path(rollup_out_path))

    for target in output_paths:
        check_safe_output_path(target)

    resolved_inputs = {p.resolve() for p in input_paths}
    resolved_outputs = [p.resolve() for p in output_paths]
    if len(set(resolved_outputs)) != len(resolved_outputs):
        raise SettlementError("output files must have distinct paths")
    for out_resolved in resolved_outputs:
        if out_resolved in resolved_inputs:
            raise SettlementError("output path must be distinct from all input files")

    contribution, caloric_doc, rollup = build_settlement_multisite_contribution(
        scenario_path=scenario_path,
        expected_scenario_sha256=expected_scenario_sha256,
        campus_config_path=campus_config_path,
        indoor_config_path=indoor_config_path,
        machinery_schedule_path=machinery_schedule_path,
        yard_tasks_path=yard_tasks_path,
        equipment_manifest_path=equipment_manifest_path,
        expected_equipment_sha256=expected_equipment_sha256,
        repo_root=repo_root,
    )

    contribution_payload = canonical_json_bytes(contribution)
    caloric_payload = canonical_json_bytes(caloric_doc)

    out_target.parent.mkdir(parents=True, exist_ok=True)
    out_target.write_bytes(contribution_payload)

    if caloric_out_path is not None:
        caloric_target = Path(caloric_out_path)
        caloric_target.parent.mkdir(parents=True, exist_ok=True)
        caloric_target.write_bytes(caloric_payload)

    if rollup_out_path is not None:
        rollup_target = Path(rollup_out_path)
        rollup_target.parent.mkdir(parents=True, exist_ok=True)
        rollup_target.write_bytes(canonical_json_bytes(rollup))

    return contribution_payload, caloric_payload, contribution, caloric_doc, rollup
