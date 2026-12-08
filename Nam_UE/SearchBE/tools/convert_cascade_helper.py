"""Optional UE 5.8 Editor helper to convert legacy Cascade (P_*) assets to Niagara (NS_*).

Usage inside UnrealEditor-Cmd.exe (only needed if native Niagara packs fall short of ~200 VFX):
  UnrealEditor-Cmd.exe VFXSearchHost.uproject -ExecutePythonScript="f:/Docs/VFX_Search_UE5/SearchBE/tools/convert_cascade_helper.py --source /Game/LegacyVFX --dest /Game/LegacyConverted" -unattended -nop4 -nosplash
"""

from __future__ import annotations

import argparse
import sys


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert UE Cascade ParticleSystem assets to NiagaraSystem.")
    parser.add_argument("--source", required=True, help="UE Content path containing P_* Cascade systems, e.g. /Game/InfinityBladeEffects")
    parser.add_argument("--dest", default="/Game/LegacyConverted", help="Destination Content path for generated NS_* assets")
    parser.add_argument("--dry-run", action="store_true", help="Only list discovered Cascade ParticleSystem assets")
    return parser.parse_args(argv)


def main() -> int:
    try:
        import unreal  # type: ignore
    except ImportError:
        print("[convert_cascade_helper] Must be executed inside Unreal Editor / UnrealEditor-Cmd Python environment.", file=sys.stderr)
        return 1

    args = parse_args(sys.argv[1:])
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    ar_filter = unreal.ARFilter(
        class_names=["ParticleSystem"],
        package_paths=[args.source],
        recursive_paths=True,
    )
    assets = registry.get_assets(ar_filter)
    print(f"[convert_cascade_helper] Found {len(assets)} Cascade ParticleSystem assets under {args.source}")

    if args.dry_run or not assets:
        for a in assets[:25]:
            print(f"  - {a.package_name}")
        return 0

    converter_cls = getattr(unreal, "CascadeToNiagaraConverterLibrary", None) or getattr(
        unreal, "CascadeToNiagaraConverter", None
    )
    if converter_cls is None:
        print("[convert_cascade_helper] CascadeToNiagaraConverter plugin is not enabled in this project.", file=sys.stderr)
        return 2

    converted = 0
    for asset_data in assets:
        ps = asset_data.get_asset()
        if not ps:
            continue
        raw_name = str(asset_data.asset_name)
        target_name = f"NS_{raw_name[2:]}" if raw_name.startswith("P_") else f"NS_{raw_name}"
        target_pkg = f"{args.dest.rstrip('/')}/{target_name}"
        try:
            ok = False
            if hasattr(converter_cls, "convert_cascade_to_niagara"):
                ok = bool(converter_cls.convert_cascade_to_niagara(ps, target_pkg))
            if ok:
                converted += 1
        except Exception as exc:  # pragma: no cover - UE runtime only
            print(f"[convert_cascade_helper] Skipped {raw_name}: {exc}")

    print(f"[convert_cascade_helper] Converted {converted}/{len(assets)} assets to {args.dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
