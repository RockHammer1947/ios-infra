#!/usr/bin/env python3
"""Validate static product, content, store, grant, and model contracts.

The validator intentionally uses only Python's standard library so the same
gate runs from Xcode, Gradle, and CI without installing another package.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
REGISTERED_FEATURES = {"story-path", "parable-atlas", "voices-in-debate"}
VALID_BLOCK_KINDS = {
    "translation",
    "original",
    "insight",
    "dialogue",
    "quotation",
    "context",
    "glossary",
    "reflectionPrompt",
    "illustration",
}
VALID_MODES = {"story", "fullText", "insight", "narration"}


class ValidationError(Exception):
    pass


@dataclass(frozen=True)
class ProductReport:
    product_id: str
    spec: Path
    release_ready: bool
    features: int
    grants: int
    required_model_bytes: int


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def object_value(value: Any, path: str) -> dict[str, Any]:
    require(isinstance(value, dict), f"{path} must be an object")
    return value


def array_value(value: Any, path: str) -> list[Any]:
    require(isinstance(value, list), f"{path} must be an array")
    return value


def string_value(value: Any, path: str) -> str:
    require(isinstance(value, str) and bool(value.strip()), f"{path} must be a non-empty string")
    require(not any(character.isspace() for character in value), f"{path} cannot contain whitespace")
    return value


def display_string(value: Any, path: str) -> str:
    require(isinstance(value, str) and bool(value.strip()), f"{path} must be a non-empty string")
    return value


def integer_value(value: Any, path: str, minimum: int = 0) -> int:
    require(isinstance(value, int) and not isinstance(value, bool), f"{path} must be an integer")
    require(value >= minimum, f"{path} must be at least {minimum}")
    return value


def load_json(path: Path) -> dict[str, Any]:
    require(path.is_file(), f"missing referenced file: {path}")
    return object_value(json.loads(path.read_text(encoding="utf-8")), str(path))


def resolve_inside(base: Path, relative: str, path: str) -> Path:
    require(not Path(relative).is_absolute(), f"{path} must be relative")
    resolved = (base / relative).resolve()
    require(base.resolve() == resolved or base.resolve() in resolved.parents, f"{path} escapes {base}")
    return resolved


def unique_strings(values: Any, path: str) -> list[str]:
    strings = [string_value(value, f"{path}[{index}]") for index, value in enumerate(array_value(values, path))]
    require(len(strings) == len(set(strings)), f"{path} contains duplicates")
    return strings


def validate_grants(path: Path, product_id: str) -> set[str]:
    payload = load_json(path)
    require(payload.get("schemaVersion") == 1, f"{path}.schemaVersion must be 1")
    require(payload.get("productId") == product_id, f"{path}.productId must be {product_id}")
    grants = array_value(payload.get("grants"), f"{path}.grants")
    grant_ids: list[str] = []
    for index, raw_grant in enumerate(grants):
        grant_path = f"{path}.grants[{index}]"
        grant = object_value(raw_grant, grant_path)
        grant_id = string_value(grant.get("id"), f"{grant_path}.id")
        require(grant_id.startswith(f"{product_id}."), f"{grant_path}.id must be namespaced to {product_id}")
        grant_ids.append(grant_id)
        ranges = array_value(grant.get("ranges"), f"{grant_path}.ranges")
        require(bool(ranges), f"{grant_path}.ranges cannot be empty")
        for range_index, raw_range in enumerate(ranges):
            range_path = f"{grant_path}.ranges[{range_index}]"
            access_range = object_value(raw_range, range_path)
            unit_id = string_value(access_range.get("unitId"), f"{range_path}.unitId")
            section_id = string_value(access_range.get("sectionId"), f"{range_path}.sectionId")
            require(unit_id.startswith(f"{product_id}."), f"{range_path}.unitId crosses products")
            require(section_id.startswith(f"{unit_id}.section."), f"{range_path}.sectionId is not in {unit_id}")
            start = access_range.get("startBlockId")
            end = access_range.get("endBlockId")
            require((start is None) == (end is None), f"{range_path} must provide both block bounds or neither")
            if start is not None:
                string_value(start, f"{range_path}.startBlockId")
                string_value(end, f"{range_path}.endBlockId")
        kinds = set(unique_strings(grant.get("allowedBlockKinds"), f"{grant_path}.allowedBlockKinds"))
        modes = set(unique_strings(grant.get("allowedModes"), f"{grant_path}.allowedModes"))
        require(bool(kinds) and kinds <= VALID_BLOCK_KINDS, f"{grant_path}.allowedBlockKinds is invalid")
        require(bool(modes) and modes <= VALID_MODES, f"{grant_path}.allowedModes is invalid")
    require(len(grant_ids) == len(set(grant_ids)), f"{path}.grants contains duplicate IDs")
    return set(grant_ids)


def validate_content_manifest(path: Path, product_id: str, work_id: str, release: bool) -> tuple[bool, set[str]]:
    payload = load_json(path)
    require(payload.get("schemaVersion") == 1, f"{path}.schemaVersion must be 1")
    require(payload.get("productId") == product_id, f"{path}.productId must be {product_id}")
    require(payload.get("workId") == work_id, f"{path}.workId must be {work_id}")
    display_string(payload.get("contentRevision"), f"{path}.contentRevision")
    display_string(payload.get("editorialStatus"), f"{path}.editorialStatus")
    require(payload.get("defaultLocale") == "en-US", f"{path}.defaultLocale must be en-US")
    require(payload.get("internalMasterLocale") == "zh-Hans", f"{path}.internalMasterLocale must be zh-Hans")
    release_locales = unique_strings(payload.get("releaseLocales"), f"{path}.releaseLocales")
    require(release_locales == ["en-US"], f"{path}.releaseLocales must contain only en-US")
    require(integer_value(payload.get("expectedDivisionCount"), f"{path}.expectedDivisionCount", 1) == 3,
            f"{path}.expectedDivisionCount must be 3")
    require(integer_value(payload.get("expectedUnitCount"), f"{path}.expectedUnitCount", 1) == 33,
            f"{path}.expectedUnitCount must be 33")
    require(integer_value(payload.get("minimumParableCount"), f"{path}.minimumParableCount", 1) >= 30,
            f"{path}.minimumParableCount must be at least 30")
    grants_file = display_string(payload.get("accessGrantsFile"), f"{path}.accessGrantsFile")
    grants = validate_grants(resolve_inside(path.parent, grants_file, f"{path}.accessGrantsFile"), product_id)
    release_ready = payload.get("releaseReady") is True
    if release:
        require(release_ready, f"{product_id} content is not release-ready")
    return release_ready, grants


def validate_store(path: Path, product_id: str, display_name: str, family_sharing: bool, release: bool) -> None:
    payload = load_json(path)
    require(payload.get("schemaVersion") == 1, f"{path}.schemaVersion must be 1")
    require(payload.get("productId") == product_id, f"{path}.productId must be {product_id}")
    if release:
        require(payload.get("status") == "ready", f"{product_id} store spec is not ready")
    metadata = object_value(payload.get("metadata"), f"{path}.metadata")
    require(metadata.get("name") == display_name, f"{path}.metadata.name differs from product identity")
    display_string(metadata.get("subtitle"), f"{path}.metadata.subtitle")
    commerce = object_value(payload.get("commerce"), f"{path}.commerce")
    require(commerce.get("type") == "non-consumable", f"{path}.commerce.type must be non-consumable")
    require(commerce.get("usBasePrice") == "2.99", f"{path}.commerce.usBasePrice must be 2.99")
    require(commerce.get("appleFamilySharing") is family_sharing,
            f"{path}.commerce.appleFamilySharing differs from product spec")
    availability = object_value(payload.get("availability"), f"{path}.availability")
    require(availability.get("mode") == "all-except", f"{path}.availability.mode must be all-except")
    excluded = unique_strings(availability.get("excludedTerritories"), f"{path}.availability.excludedTerritories")
    require(excluded == ["CHN"], f"{path} must exclude CHN and no other territory")
    release_policy = object_value(payload.get("release"), f"{path}.release")
    require(release_policy.get("policy") == "manual", f"{path}.release.policy must be manual")


def validate_product(spec_path: Path, repository_root: Path, release: bool = False) -> ProductReport:
    spec = load_json(spec_path)
    require(spec.get("schemaVersion") == 1, f"{spec_path}.schemaVersion must be 1")
    product_id = string_value(spec.get("productId"), f"{spec_path}.productId")
    identity = object_value(spec.get("identity"), f"{spec_path}.identity")
    display_name = display_string(identity.get("displayName"), f"{spec_path}.identity.displayName")
    ios_bundle = string_value(identity.get("iosBundleId"), f"{spec_path}.identity.iosBundleId")
    android_id = string_value(identity.get("androidApplicationId"), f"{spec_path}.identity.androidApplicationId")
    require(ios_bundle == f"com.rockhammerlabs.{product_id}", f"{spec_path} has unexpected iOS bundle ID")
    require(android_id == f"com.rockhammerlabs.{product_id}", f"{spec_path} has unexpected Android application ID")

    work = object_value(spec.get("work"), f"{spec_path}.work")
    work_id = string_value(work.get("workId"), f"{spec_path}.work.workId")
    require(work.get("defaultLocale") == "en-US", f"{spec_path}.work.defaultLocale must be en-US")
    content_relative = display_string(work.get("contentManifest"), f"{spec_path}.work.contentManifest")
    release_ready, known_grants = validate_content_manifest(
        resolve_inside(spec_path.parent, content_relative, f"{spec_path}.work.contentManifest"),
        product_id,
        work_id,
        release,
    )

    experience = object_value(spec.get("experience"), f"{spec_path}.experience")
    display_string(experience.get("primaryJourney"), f"{spec_path}.experience.primaryJourney")
    features = unique_strings(experience.get("featureIds"), f"{spec_path}.experience.featureIds")
    unknown_features = sorted(set(features) - REGISTERED_FEATURES)
    require(not unknown_features, f"{spec_path} contains unknown feature IDs: {unknown_features}")

    narration = object_value(spec.get("narration"), f"{spec_path}.narration")
    display_string(narration.get("strategyId"), f"{spec_path}.narration.strategyId")
    packs = array_value(narration.get("resourcePacks"), f"{spec_path}.narration.resourcePacks")
    pack_ids: list[str] = []
    required_bytes = 0
    for index, raw_pack in enumerate(packs):
        pack_path = f"{spec_path}.narration.resourcePacks[{index}]"
        pack = object_value(raw_pack, pack_path)
        pack_ids.append(string_value(pack.get("id"), f"{pack_path}.id"))
        maximum = integer_value(pack.get("maxInstalledBytes"), f"{pack_path}.maxInstalledBytes", 1)
        manifest_relative = display_string(pack.get("manifest"), f"{pack_path}.manifest")
        model_manifest = load_json(resolve_inside(repository_root, manifest_relative, f"{pack_path}.manifest"))
        installed = integer_value(model_manifest.get("installedSize"), f"{pack_path}.manifest.installedSize", 1)
        require(installed <= maximum, f"{pack_path} model is {installed} bytes, above {maximum}")
        if pack.get("required") is True:
            required_bytes += installed
    require(len(pack_ids) == len(set(pack_ids)), f"{spec_path}.narration.resourcePacks has duplicate IDs")

    policy = object_value(narration.get("deliveryPolicy"), f"{spec_path}.narration.deliveryPolicy")
    require(policy.get("initialDisclosureRequired") is True, f"{spec_path} must require initial disclosure")
    require(policy.get("activation") == "after-user-consent", f"{spec_path} must activate after consent")
    require(policy.get("wifiPolicy") == "continue-in-background", f"{spec_path} has invalid Wi-Fi policy")
    require(policy.get("cellularPolicy") == "require-explicit-consent", f"{spec_path} has invalid cellular policy")
    maximum_installed = integer_value(policy.get("maxInstalledBytes"), f"{spec_path}.narration.deliveryPolicy.maxInstalledBytes", 1)
    require(required_bytes <= maximum_installed, f"{spec_path} required narration resources exceed total budget")
    soft_cache = integer_value(policy.get("softSynthesisCacheBytes"), f"{spec_path}.narration.deliveryPolicy.softSynthesisCacheBytes", 1)
    hard_cache = integer_value(policy.get("maxSynthesisCacheBytes"), f"{spec_path}.narration.deliveryPolicy.maxSynthesisCacheBytes", 1)
    require(soft_cache <= hard_cache, f"{spec_path} synthesis cache budgets are reversed")

    analytics = object_value(spec.get("analytics"), f"{spec_path}.analytics")
    require(analytics.get("mode") == "app-scoped-pseudonymous", f"{spec_path} has invalid analytics scope")
    require(isinstance(analytics.get("enabledByDefault"), bool),
            f"{spec_path}.analytics.enabledByDefault must be a boolean")
    require(analytics.get("rawContentCollection") is False,
            f"{spec_path} analytics must not collect raw content")
    require(analytics.get("preciseLocationCollection") is False,
            f"{spec_path} analytics must not collect precise location")
    require(analytics.get("accountIdentifierCollection") is False,
            f"{spec_path} analytics must not collect account identifiers")
    require(analytics.get("deletionControl") == "in-app",
            f"{spec_path} analytics must expose in-app deletion")
    analytics_transport = analytics.get("transport")
    require(analytics_transport in {"unconfigured", "posthog"}, f"{spec_path} has invalid analytics transport")
    if release:
        require(analytics_transport != "unconfigured", f"{product_id} analytics transport is not configured")

    commerce = object_value(spec.get("commerce"), f"{spec_path}.commerce")
    string_value(commerce.get("entitlementId"), f"{spec_path}.commerce.entitlementId")
    string_value(commerce.get("iosProductId"), f"{spec_path}.commerce.iosProductId")
    string_value(commerce.get("androidProductId"), f"{spec_path}.commerce.androidProductId")
    family_sharing = commerce.get("appleFamilySharing")
    require(family_sharing is False, f"{spec_path}.commerce.appleFamilySharing must be false for V1")
    free_grants = unique_strings(commerce.get("freeAccessGrantIds"), f"{spec_path}.commerce.freeAccessGrantIds")
    require(len(free_grants) == 5, f"{spec_path} must declare exactly five free grants")
    require(set(free_grants) <= known_grants, f"{spec_path} references unknown free grants")

    store_relative = display_string(spec.get("storeSpec"), f"{spec_path}.storeSpec")
    validate_store(
        resolve_inside(spec_path.parent, store_relative, f"{spec_path}.storeSpec"),
        product_id,
        display_name,
        family_sharing,
        release,
    )
    return ProductReport(
        product_id=product_id,
        spec=spec_path,
        release_ready=release_ready,
        features=len(features),
        grants=len(free_grants),
        required_model_bytes=required_bytes,
    )


def validate_all(spec_paths: list[Path], repository_root: Path, release: bool) -> list[ProductReport]:
    reports = [validate_product(path.resolve(), repository_root.resolve(), release) for path in spec_paths]
    product_ids = [report.product_id for report in reports]
    require(len(product_ids) == len(set(product_ids)), "product IDs must be unique")
    identities = [load_json(report.spec)["identity"] for report in reports]
    ios_ids = [identity["iosBundleId"] for identity in identities]
    android_ids = [identity["androidApplicationId"] for identity in identities]
    require(len(ios_ids) == len(set(ios_ids)), "iOS bundle IDs must be unique")
    require(len(android_ids) == len(set(android_ids)), "Android application IDs must be unique")
    return reports


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository-root", type=Path, default=REPOSITORY_ROOT)
    parser.add_argument("--products-root", type=Path)
    parser.add_argument("--spec", type=Path, action="append")
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    products_root = args.products_root or args.repository_root / "Products"
    spec_paths = args.spec or sorted(products_root.glob("*/product.json"))
    try:
        require(bool(spec_paths), f"no product.json found below {products_root}")
        reports = validate_all(spec_paths, args.repository_root, args.release)
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValidationError) as error:
        print(f"product validation failed: {error}", file=sys.stderr)
        return 1
    payload = [
        {
            "productId": report.product_id,
            "spec": str(report.spec),
            "releaseReady": report.release_ready,
            "features": report.features,
            "freeGrants": report.grants,
            "requiredModelBytes": report.required_model_bytes,
        }
        for report in reports
    ]
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        for report in reports:
            state = "release-ready" if report.release_ready else "development"
            print(
                f"Validated {report.product_id}: {report.features} features, "
                f"{report.grants} free grants, {report.required_model_bytes} model bytes ({state})."
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
