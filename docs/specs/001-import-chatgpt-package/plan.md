# 001-import-chatgpt-package - Plan

## Enfoque General

Implementar un importador local, pequeno y testeable para paquetes ZIP generados
externamente por ChatGPT. La salida principal sera almacenamiento interno de
candidatos `pending` y un reporte de importacion.

La implementacion debe favorecer funciones pequenas, validaciones explicitas y
errores recuperables por pregunta cuando sea posible.

## Arquitectura Propuesta

Estructura sugerida para codigo futuro:

```txt
src/
  admilab/
    __init__.py
    imports/
      __init__.py
      package_importer.py
      zip_safety.py
      questions_schema.py
      image_validator.py
      taxonomy_validator.py
      storage.py
      report.py
```

Responsabilidades:

- `package_importer.py`: orquesta el flujo completo de importacion.
- `zip_safety.py`: valida que el ZIP sea legible y que sus rutas internas sean
  seguras.
- `questions_schema.py`: parsea y valida la estructura de `questions.json`.
- `image_validator.py`: verifica existencia, apertura y hash SHA-256 de imagenes.
- `taxonomy_validator.py`: carga `taxonomy/uni.yaml` cuando exista y valida
  `course`, `topic` y `subtopic`.
- `storage.py`: copia artefactos validos a `data/` y escribe candidatos pending.
- `report.py`: define errores, warnings, conteos y serializacion del reporte.

## Flujo Tecnico

1. Recibir ruta local del ZIP y crear un `import_id`.
2. Validar que la ruta exista y sea archivo.
3. Abrir el ZIP con `zipfile`.
4. Inspeccionar `ZipInfo.filename` de cada entrada antes de extraer.
5. Rechazar rutas absolutas, rutas con `..`, rutas vacias, backslashes
   sospechosos, nombres que apunten fuera del directorio destino y entradas tipo
   directorio usadas como archivo.
6. Confirmar que exista `questions.json` en la raiz del ZIP.
7. Parsear JSON con `json`.
8. Validar campos minimos de `document` y `questions[]`.
9. Validar cada pregunta de forma independiente.
10. Resolver `image_filename` como ruta interna segura.
11. Confirmar que la imagen exista en el ZIP.
12. Leer bytes de imagen, calcular SHA-256 y abrir con Pillow.
13. Validar taxonomia contra `taxonomy/uni.yaml` si existe.
14. Crear registro de candidato con `review_status: pending`.
15. Copiar artefactos validos a almacenamiento interno.
16. Escribir `import_report.json`.

## Contrato De Salida

Por cada importacion exitosa o parcialmente exitosa:

```txt
data/
  imports/
    packages/
      <import_id>.zip
    extracted/
      <import_id>/
        questions.json
        import_report.json
        source.pdf        # si existe en el ZIP
        notes.md          # si existe en el ZIP
  candidates/
    <import_id>/
      candidates.json
      images/
        <image_sha256>_<original_name>
```

`candidates.json` debe contener solo candidatos importables. Las preguntas
invalidas deben quedar descritas en `import_report.json`.

## Registro De Candidato

Campos sugeridos:

```txt
candidate_id
import_id
external_id
source_name
source_type
university
license_status
question_number
question_year
exam_period
course
topic
subtopic
difficulty
correct_answer
image_path
original_image_filename
image_sha256
statement
alternatives
solution
extraction_confidence
classification_confidence
classification_reason
review_status
flags
validation_errors
validation_warnings
created_at
updated_at
```

Regla obligatoria: `review_status` de salida siempre debe ser `pending`.

Si la entrada trae `approved`, `rejected` o `needs_fix`, eso debe registrarse como
warning o error de metadata, pero nunca debe trasladarse como estado efectivo del
candidato importado.

## Reporte De Importacion

`import_report.json` debe incluir:

```txt
import_id
started_at
finished_at
package_filename
package_sha256
status
summary
package_errors
package_warnings
question_results[]
```

`summary` debe incluir conteos:

```txt
questions_total
questions_imported
questions_invalid
errors_total
warnings_total
```

Cada elemento de `question_results[]` debe incluir:

```txt
external_id
question_number
image_filename
status
candidate_id
errors[]
warnings[]
```

Estados sugeridos:

```txt
imported
invalid
skipped
```

## Validaciones

### ZIP

- Debe poder abrirse con `zipfile`.
- No debe contener rutas absolutas.
- No debe contener rutas con `..`.
- No debe escribir fuera del directorio destino.
- No debe depender de permisos o atributos del ZIP.
- Debe limitarse a ZIP; RAR queda fuera del MVP.

### `questions.json`

- Debe existir en la raiz del ZIP.
- Debe ser JSON valido.
- Debe contener `package_version`, `document` y `questions`.
- `questions` debe ser una lista no vacia.
- `external_id` debe existir y ser unico dentro del paquete.
- `image_filename` debe existir y apuntar a una imagen dentro del ZIP.
- No se debe confiar ciegamente en ningun campo.

### Imagenes

- La ruta debe existir dentro del ZIP.
- La imagen debe poder abrirse con Pillow.
- Se debe calcular SHA-256 desde los bytes originales.
- La imagen es la fuente principal de la pregunta.

### Taxonomia

- La fuente esperada es `taxonomy/uni.yaml`.
- Si el archivo existe, `course`, `topic` y `subtopic` se validan contra ese
  archivo.
- Si el archivo no existe, no se inventan categorias y se registra warning de
  validacion no disponible.
- Si una clasificacion no existe en la taxonomia, la pregunta puede conservarse
  como candidata pending, pero debe quedar marcada con warning y/o flag.

### Estado De Revision

- Toda pregunta importada debe salir como `pending`.
- Ninguna pregunta importada puede escribirse como `approved`.
- Las preguntas `pending` no son banco usable para simulacros.

## SQLite En Esta Etapa

No usar SQLite para el banco aprobado en esta feature. `001-import-chatgpt-package`
solo prepara candidatos y reportes en filesystem.

SQLite queda para `003-question-bank`, cuando existan preguntas revisadas y
aprobadas. Si mas adelante se necesita registrar importaciones en SQLite, debe
hacerse sin mezclar candidatos con banco aprobado.

## Dependencias Minimas

Usar primero libreria estandar de Python:

- `zipfile`
- `json`
- `pathlib`
- `hashlib`
- `datetime`
- `uuid`
- `shutil`

Dependencias externas esperadas:

- `Pillow`: validar y abrir imagenes.
- `PyYAML`: leer `taxonomy/uni.yaml` cuando exista.

No introducir frameworks pesados. No introducir FastAPI, PostgreSQL, frontend
complejo ni servicios externos para esta feature.

## Interfaz De Uso Inicial

La primera interfaz puede ser una funcion Python y, opcionalmente, un CLI local
simple:

```txt
python -m admilab.imports.package_importer path/to/package.zip
```

No crear interfaz Streamlit en esta feature. Streamlit pertenece a
`002-human-review`.

## Restricciones De Producto

- No aprobar automaticamente.
- No generar PDFs.
- No crear Telegram bot.
- No implementar creditos ni pagos.
- No crear funcionalidad B2B.
- No exponer ni construir banco aprobado.
- No inventar taxonomia.
- No eliminar datos importados sin confirmacion explicita.
