import copy
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Tuple
import yaml


def expand_path(p: str) -> Path:
    return Path(os.path.expanduser(os.path.expandvars(p))).resolve()


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: dict) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def deep_merge(base: dict, override: dict) -> dict:
    """
    Merge recursivo: override pisa base. Dicts se fusionan, otros tipos reemplazan.
    """
    out = copy.deepcopy(base) if isinstance(base, dict) else {}
    override = override or {}
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def iter_activities_recursive(node: Any) -> List[dict]:
    """
    Devuelve actividades ADF (incluye anidadas) SIN DUPLICADOS.
    Recorre rutas típicas: properties.activities y anidaciones vía typeProperties.
    """
    found: List[dict] = []
    seen = set()

    def add_if_activity(obj: dict):
        if "type" in obj and "name" in obj:
            oid = id(obj)
            if oid not in seen:
                seen.add(oid)
                found.append(obj)

    def walk(obj: Any):
        if isinstance(obj, dict):
            add_if_activity(obj)

            # 1) pipeline root: properties.activities
            props = obj.get("properties")
            if isinstance(props, dict) and isinstance(props.get("activities"), list):
                for a in props["activities"]:
                    walk(a)

            # 2) actividades list directas (por si aparece sin properties)
            if isinstance(obj.get("activities"), list):
                for a in obj["activities"]:
                    walk(a)

            # 3) ramas típicas de control-flow (a veces están directas o dentro de typeProperties)
            for key in ("ifTrueActivities", "ifFalseActivities", "defaultActivities"):
                if isinstance(obj.get(key), list):
                    for a in obj[key]:
                        walk(a)

            tp = obj.get("typeProperties")
            if isinstance(tp, dict):
                # IfCondition: tp.ifTrueActivities / tp.ifFalseActivities
                for key in ("ifTrueActivities", "ifFalseActivities"):
                    if isinstance(tp.get(key), list):
                        for a in tp[key]:
                            walk(a)

                # ForEach/Until: tp.activities
                if isinstance(tp.get("activities"), list):
                    for a in tp["activities"]:
                        walk(a)

                # Switch: tp.cases[].activities
                if isinstance(tp.get("cases"), list):
                    for case in tp["cases"]:
                        if isinstance(case, dict) and isinstance(case.get("activities"), list):
                            for a in case["activities"]:
                                walk(a)

                # Switch default: tp.defaultActivities (algunos JSON lo usan aquí)
                if isinstance(tp.get("defaultActivities"), list):
                    for a in tp["defaultActivities"]:
                        walk(a)

        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    walk(node)
    return found


def patch_pipeline_json(
    pipeline_json: dict,
    new_ref: str,
    new_params: dict,
    only_if_has_linked_service: bool = True,
    exclude_activity_names: List[str] | None = None,
) -> Tuple[int, int, int]:
    activities = iter_activities_recursive(pipeline_json)

    matched = 0
    changed = 0
    skipped = 0
    exclude_set = set(exclude_activity_names or [])

    for act in activities:
        if act.get("type") != "DatabricksNotebook":
            continue

        # Excluir por name (match exacto)
        act_name = act.get("name")
        if act_name in exclude_set:
            skipped += 1
            continue

        lsn = act.get("linkedServiceName")
        if only_if_has_linked_service:
            if not isinstance(lsn, dict):
                continue
        else:
            if not isinstance(lsn, dict):
                lsn = {}
                act["linkedServiceName"] = lsn

        matched += 1

        before_ref = lsn.get("referenceName")
        before_params = lsn.get("parameters")
        before_type = lsn.get("type")

        after_ref = new_ref
        after_params = copy.deepcopy(new_params)
        after_type = "LinkedServiceReference"

        lsn["type"] = after_type
        lsn["referenceName"] = after_ref
        lsn["parameters"] = after_params

        if before_ref != after_ref or before_type != after_type or before_params != after_params:
            changed += 1

    return matched, changed, skipped