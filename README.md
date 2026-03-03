
# replace_jc

## 📋 Descripción

Utilidad ligera para aplicar transformaciones en masa a archivos JSON de pipelines de Azure Data Factory (ADF). Específicamente, modifica actividades `DatabricksNotebook` para cambiar referencias de servicios vinculados y sus parámetros asociados.

## 🚀 Instalación

### Requisitos previos
- Python 3.12 o superior
- pip o astral UV (gestor de paquetes de Python)

### Pasos de instalación

1. **Clonar o descargar el repositorio**
    ```bash
    cd ~/proyectos/replace_jc
    ```

2. **Instalar dependencias**
    ```bash
    pip install pyyaml
    ```

No hay más dependencias requeridas; el resto usa la librería estándar de Python.

## ⚙️ Configuración

### Archivo de configuración YAML

La configuración se define en `config/params.yaml`:

```yaml
root_dir: "~/proyectos/Cloud-Ingestas-ADF/pipeline"
defaults:
  new_reference_name: "lks_adb_jc_pool"
  new_parameters:
    policyId:
      value: "@pipeline().globalParameters.adb_jc_single_node_m['policyId']"
      type: "Expression"
    domain:
      value: "@pipeline().globalParameters.adb_url_workspace"
      type: "Expression"
    workspaceResourceId:
      value: "@pipeline().globalParameters.adb_workspace_id"
      type: "Expression"
    instancePoolId:
      value: "@pipeline().globalParameters.adb_jc_single_node_m['poolId']"
      type: "Expression"
    newClusterNumOfWorker:
      value: "@pipeline().globalParameters.adb_jc_single_node_m['numWorkers']"
      type: "Expression"
    newClusterVersion:
      value: "@pipeline().globalParameters.adb_jc_single_node_m['clusterVersion']"
      type: "Expression"

pipelines:
  - name: "PLP_PIPELINE_UNO"
    exclude_activity_names: 
       - "script_ingesta_compuesta"
  - name: "PLP_PIPELINE_DOS"
     override: # reemplaza los valores por defecto (si aplica)
      new_reference_name: "lks_adb_jc_pool"
      new_parameters:
        policyId:
          value: "@pipeline().globalParameters.adb_jc_single_node_s['policyId']"
          type: "Expression"
        domain:
          value: "@pipeline().globalParameters.adb_url_workspace"
          type: "Expression"
        workspaceResourceId:
          value: "@pipeline().globalParameters.adb_workspace_id"
          type: "Expression"
        instancePoolId:
          value: "@pipeline().globalParameters.adb_jc_single_node_s['poolId']"
          type: "Expression"
        newClusterNumOfWorker:
          value: "@pipeline().globalParameters.adb_jc_single_node_s['numWorkers']"
          type: "Expression"
        newClusterVersion:
          value: "@pipeline().globalParameters.adb_jc_single_node_s['clusterVersion']"
          type: "Expression"
```

**Campos principales:**
- `root_dir`: directorio donde se encuentran los archivos JSON de pipelines
- `defaults`: configuración aplicada a todos los pipelines
  - `match_linked_service_reference`: valor a buscar en las actividades
  - `new_reference_name`: nombre de la nueva referencia
  - `new_parameters`: parámetros a fusionar (opcional)
- `pipelines`: lista de pipelines a procesar
  - Strings simples usan configuración por defecto
  - Objetos con `override` aplican cambios específicos

## ▶️ Ejecución

### Comando básico
```bash
python main.py --yaml config/params.yaml
```

### Opciones disponibles

| Opción | Descripción |
|--------|-------------|
| `--yaml FILE` | Path del archivo YAML de configuración (requerido) |
| `--root-dir PATH` | Sobrescribe `root_dir` del YAML |
| `--dry-run` | Valida cambios sin escribir archivos |
| `--no-backup` | No crea archivos `.bak` de respaldo |

### Ejemplos de como ejecutar

```bash
# Ejecutar generando backups y realizando modificacion ademas de utilizar la ruta del yaml root_dir
python main.py --yaml config/params.yaml

# Validar cambios sin modificar archivos
python main.py --yaml config/params.yaml --dry-run

# Ejecutar con directorio personalizado
python main.py --yaml config/params.yaml --root-dir /ruta/custom

# Sin crear backups
python main.py --yaml config/params.yaml --no-backup
```

## 📝 Notas

- Se crean automáticamente respaldos con extensión `.bak` antes de modificar archivos
- El script solo manipula archivos JSON locales; no requiere conexión a servicios externos
- Los comentarios del código están en español; se recomienda mantenerlos al editar
