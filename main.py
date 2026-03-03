#!/usr/bin/env python3
from __future__ import annotations
import argparse
import json
from utils.utiles import expand_path, load_yaml, deep_merge, load_json, save_json, patch_pipeline_json

def main():
    ap = argparse.ArgumentParser(description="Patch ADF pipeline JSONs: DatabricksNotebook linkedServiceName (replace).")
    ap.add_argument("--yaml", required=True, help="Ruta al YAML de configuración.")
    ap.add_argument("--root-dir", default=None, help="Override del root_dir del YAML.")
    ap.add_argument("--dry-run", action="store_true", help="No escribe cambios, solo muestra qué haría.")
    ap.add_argument("--no-backup", action="store_true", help="No crear .bak antes de escribir.")
    args = ap.parse_args()

    modified_pipelines = []
    details = []

    cfg = load_yaml(expand_path(args.yaml))

    root_dir = cfg.get("root_dir", "~/proyectos/Cloud-Ingestas-ADF/pipeline")
    if args.root_dir:
        root_dir = args.root_dir
    root_dir = expand_path(root_dir)

    defaults = cfg.get("defaults") or {}
    default_new_ref = defaults.get("new_reference_name")
    default_new_params = defaults.get("new_parameters") or {}

    if not default_new_ref:
        raise SystemExit("El YAML debe incluir defaults.new_reference_name (o override por pipeline).")

    pipelines = cfg.get("pipelines") or []
    if not pipelines:
        raise SystemExit("El YAML no trae pipelines.")

    total_files = 0
    total_matched = 0
    total_changed = 0
    total_skipped = 0

    for p in pipelines:
        if isinstance(p, str):
            name = p
            override = {}
            exclude_names = []
        else:
            name = p.get("name")
            override = (p.get("override") or {})
            exclude_names = p.get("exclude_activity_names") or []
        if not name:
            print("WARN: pipeline sin name, se omite.")
            continue

        json_path = root_dir / f"{name}.json"
        if not json_path.exists():
            print(f"WARN: no existe {json_path}")
            continue

        # defaults + override (override pisa defaults)
        eff_new_ref = override.get("new_reference_name", default_new_ref)
        eff_new_params = deep_merge(default_new_params, override.get("new_parameters") or {})

        if not eff_new_ref:
            print(f"WARN: [{name}] no tiene new_reference_name efectivo, se omite.")
            continue

        data = load_json(json_path)            

        matched, changed, skipped = patch_pipeline_json(
            pipeline_json=data,
            new_ref=eff_new_ref,
            new_params=eff_new_params,
            only_if_has_linked_service=True,
            exclude_activity_names=exclude_names,
        )

        total_files += 1
        total_matched += matched
        total_changed += changed
        total_skipped += skipped

        if changed > 0 or skipped > 0:
            modified_pipelines.append(name)
            details.append((name, matched, changed, skipped))

        if matched == 0 and skipped == 0:
            print(f"[{name}] OK (0 DatabricksNotebook relevantes)")
            continue

        print(f"[{name}] matched={matched}, modified={changed}, skipped={skipped}")

        if args.dry_run:
            continue

        if not args.no_backup:
            bak = json_path.with_suffix(json_path.suffix + ".bak")
            if not bak.exists():
                bak.write_text(json.dumps(load_json(json_path), ensure_ascii=False, indent=2), encoding="utf-8")

        save_json(json_path, data)

    print("\nResumen:")
    print(f"  archivos procesados: {total_files}")
    print(f"  DatabricksNotebook matcheadas: {total_matched}")
    print(f"  DatabricksNotebook modificadas: {total_changed}")
    print(f"  DatabricksNotebook skipped (excluidas): {total_skipped}")

    print("\nPipelines modificados (o con exclusions):")
    if not modified_pipelines:
        print("  (ninguno)")
    else:
        for n, m, c, s in details:
            print(f"  - {n}: matched={m}, modified={c}, skipped={s}")


if __name__ == "__main__":
    main()