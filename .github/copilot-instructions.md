# GitHub Copilot / AI Agent Instructions

This repository contains a small utility for mass‑patching Azure Data Factory
pipeline JSON files.  The whole application lives in `main.py` and a handful of
helpers in `utils/utiles.py`.  Most of the knowledge an agent needs is about the
configuration format and the semantics of the patching logic.

---
## 🧭 Big picture

- **Purpose**: read a YAML configuration that lists one or more ADF pipeline
  names and applies a transformation to `DatabricksNotebook` activities inside
the corresponding `<name>.json` files.
  The typical use case is changing the `linkedServiceName.referenceName` and
  optionally its `parameters` in a bunch of pipelines.

- **Entrypoint**: `main.py` is a standalone script with a UNIX shebang.  It
  uses only the standard library plus `PyYAML` (imported in
  `utils/utiles.py`).  There is no build system or tests – just run it with
  Python 3.8+.

- **Helpers**: `utils/utiles.py` exports filesystem helpers (`expand_path`,
  `load_yaml`, `load_json`, `save_json`) plus the core patching logic
  (`iter_activities_recursive`, `patch_pipeline_json`) and a generic
  `deep_merge` used for merging default/override parameters.
  Comments are in Spanish and should be preserved when editing.

- **Configuration**: YAML files live under `config/` (only
  `params.yaml` exists currently).  Structure:

  ```yaml
  root_dir: "~/proyectos/Cloud-Ingestas-ADF/pipeline"  # base directory
  defaults:
    match_linked_service_reference: "lks_adb_jc_pool"  # value to look
      for in activities
    new_reference_name: "..."      # replacement if a match is found
    new_parameters:                  # merged into existing parameters
      param1:
        value: "@pipeline().globalParameters.foo"
        type: "Expression"
  pipelines:
    - name: "PLP_SOME_PIPELINE"      # plain string uses defaults
    - name: "PLP_OTHER"
      override:
        new_reference_name: "custom"
        new_parameters: { ... }
  ```

  - `pipelines` is a list of either strings (pipeline name) or objects with a
    `name` and optional `override` dict.
  - `defaults` provide the base patch values.  `override` entries are merged
    with `deep_merge` so only changed keys need to be specified.
  - `root_dir` may be overridden on the command line via `--root-dir`.

- **Behavior**: for each pipeline name the script looks for
  `<root_dir>/<name>.json`; if the file exists it loads it, walks the JSON
  recursively to find DatabricksNotebook activities, and if the
  `linkedServiceName.referenceName` matches `match_ref` it updates the
  reference name and parameters according to the effective config.  Counters
  are printed and, unless `--dry-run`, the file is overwritten.  Backups are
  created with a `.bak` suffix unless `--no-backup` is passed.

---
## 🛠 Developer workflows

- **Run locally**
  ```bash
  python main.py --yaml config/params.yaml [--root-dir path] [--dry-run]
  ```
  Use `--dry-run` to validate what would change without writing files.  Use
  `--no-backup` when you already have your own source control snapshots.

- **Edit configuration**
  Add or remove pipeline names in the `pipelines` list.  Add per-pipeline
  overrides when a particular pipeline needs non‑standard parameters.

- **Debugging**
  - `print` statements in `main.py` are the only logging; use them liberally for
    debugging small problems.
  - You can import functions from `utils/utiles.py` from an interactive shell
    (`python -i`) for unit testing; there are no formal tests in this repo.

- **Dependencies**
  Only `PyYAML` is required.  Install via
  `pip install pyyaml` or add it to your virtualenv manually.  There is no
  requirements file.

- **Conventions**
  - Spanish comments and variable names mixed with English code are common.
  - Path operations use `pathlib.Path` and functions in `utils/utiles.py`.
  - JSON dumps use `ensure_ascii=False` and `indent=2` to keep files readable.
  - Activity traversal is intentionally conservative; new ADF control types
    should be added to `iter_activities_recursive` if necessary.

---
## 🔗 Integration points & patterns

- The script doesn’t call any external services; it manipulates static JSON
  files exported from ADF.  There are no network calls or database
  dependencies.
- Future enhancements typically involve extending `patch_pipeline_json` or
  the YAML schema.
- To add support for a new activity type, modify
  `iter_activities_recursive` and/or `patch_pipeline_json` in
  `utils/utiles.py`.

---
### 🎯 Notes for AI agents

- Preserve the current YAML format when generating or modifying
  configuration examples.
- Look at `utils/utiles.py` for the recursion logic; any patch needs to
  operate on the data structures expected there.
- Be aware that the script uses `Path.exists()` to check files and creates
  backups if absent.  Avoid writing code that bypasses this logic unless
  intentionally changing behavior.

---
Please review these instructions and let me know if anything is unclear or if
more detail is needed on a particular part of the workflow.
