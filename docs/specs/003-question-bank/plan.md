# 003-question-bank - Plan

## Enfoque General

Implementar un banco local aprobado sobre SQLite, alimentado por revisiones
humanas de la spec 002.

El enfoque MVP es simple y auditable:

- leer `data/reviewed/<import_id>/reviewed_candidates.json`;
- validar solo preguntas con `review_status: approved`;
- copiar la imagen vigente a `data/approved/images/`;
- insertar o actualizar registros en `data/approved/question_bank.sqlite`;
- consultar solo preguntas activas;
- escribir un reporte de importacion del banco.

La revision humana y el banco son pasos distintos. Una pregunta aprobada por un
revisor queda lista para banco, pero no entra al SQLite hasta que se ejecute la
sincronizacion de esta spec.

## Arquitectura Propuesta

Estructura sugerida para codigo futuro:

```txt
src/
  admilab/
    bank/
      __init__.py
      models.py
      reviewed_loader.py
      bank_validator.py
      image_store.py
      repository.py
      bank_importer.py
      queries.py
      report.py
```

Responsabilidades:

- `models.py`: define estructuras para preguntas de banco, filtros, reportes y
  resultados por pregunta.
- `reviewed_loader.py`: lista importaciones revisadas y carga
  `reviewed_candidates.json`.
- `bank_validator.py`: valida estado aprobado, campos minimos, taxonomia,
  licencia visible e imagen vigente.
- `image_store.py`: valida y copia imagenes aprobadas a `data/approved/images/`
  con nombres seguros basados en hash.
- `repository.py`: inicializa SQLite, ejecuta migraciones simples, upserts y
  actualizaciones de estado.
- `bank_importer.py`: orquesta la sincronizacion desde reviewed hacia el banco.
- `queries.py`: expone consultas filtradas para uso interno futuro.
- `report.py`: serializa resumen, errores, warnings y resultados por pregunta.

## Flujo Tecnico

1. Recibir `import_id`, `data_dir`, `taxonomy_path` y `db_path`.
2. Resolver el archivo:

   ```txt
   data/reviewed/<import_id>/reviewed_candidates.json
   ```

3. Abrir o crear `data/approved/question_bank.sqlite`.
4. Inicializar schema si no existe.
5. Cargar taxonomia desde `taxonomy/uni.yaml`.
6. Cargar revisiones humanas.
7. Para cada registro:
   - si `review_status` no es `approved`, registrar `skipped`;
   - si es `approved`, validar campos minimos;
   - validar `course`, `topic`, `subtopic` y `difficulty`;
   - validar imagen vigente;
   - calcular hash de la imagen vigente;
   - copiar imagen a `data/approved/images/`;
   - construir `bank_question_id` estable;
   - insertar o actualizar en SQLite.
8. Marcar como `inactive` preguntas activas de ese `import_id` que ya no esten
   aprobadas en la revision actual.
9. Escribir reporte JSON en `data/approved/imports/`.
10. Devolver el reporte como objeto.

## Contrato De Entrada

Cada registro aprobado debe proveer o derivar:

```txt
candidate_id
import_id
external_id
university
course
topic
subtopic
difficulty
current_image_path
original_image_path
review_status
reviewed_at
reviewed_by
license_status
```

Campos recomendados cuando existan:

```txt
source_name
source_type
source_path
source_url
institution
question_number
question_year
exam_period
correct_answer
statement
alternatives
solution
review_notes
classification_reason
image_sha256
current_image_sha256
```

Si `current_image_path` no existe, se puede usar `image_path` u
`original_image_path` como fallback solo si apunta a una imagen valida.

## Layout De Salida

```txt
data/
  approved/
    question_bank.sqlite
    images/
      <image_sha256>_<safe_name>
    imports/
      <bank_import_id>.json
```

`bank_import_id` puede usar fecha UTC e `import_id` para que los reportes sean
auditables:

```txt
<import_id>_<YYYYMMDDTHHMMSSZ>
```

## Schema SQLite Inicial

Tabla `questions`:

```txt
id INTEGER PRIMARY KEY AUTOINCREMENT
bank_question_id TEXT NOT NULL UNIQUE
import_id TEXT NOT NULL
candidate_id TEXT NOT NULL
external_id TEXT NOT NULL
source_name TEXT
source_type TEXT
source_path TEXT
source_url TEXT
institution TEXT
university TEXT NOT NULL
question_number TEXT
question_year INTEGER
exam_period TEXT
course TEXT NOT NULL
topic TEXT NOT NULL
subtopic TEXT NOT NULL
difficulty TEXT NOT NULL
correct_answer TEXT
has_correct_answer INTEGER NOT NULL
bank_image_path TEXT NOT NULL
original_image_path TEXT
review_current_image_path TEXT
image_sha256 TEXT NOT NULL
statement TEXT
alternatives_json TEXT
solution TEXT
review_status TEXT NOT NULL
bank_status TEXT NOT NULL
reviewed_at TEXT NOT NULL
reviewed_by TEXT NOT NULL
license_status TEXT
legal_notes TEXT
source_payload_json TEXT
created_at TEXT NOT NULL
updated_at TEXT NOT NULL
synced_at TEXT NOT NULL
```

Restricciones recomendadas:

```txt
UNIQUE(import_id, candidate_id)
CHECK(review_status = 'approved')
CHECK(bank_status IN ('active', 'inactive'))
CHECK(has_correct_answer IN (0, 1))
```

Tabla `bank_imports`:

```txt
id INTEGER PRIMARY KEY AUTOINCREMENT
bank_import_id TEXT NOT NULL UNIQUE
import_id TEXT NOT NULL
reviewed_candidates_path TEXT NOT NULL
started_at TEXT NOT NULL
finished_at TEXT
status TEXT NOT NULL
questions_seen INTEGER NOT NULL
questions_imported INTEGER NOT NULL
questions_updated INTEGER NOT NULL
questions_skipped INTEGER NOT NULL
questions_invalid INTEGER NOT NULL
questions_deactivated INTEGER NOT NULL
errors_total INTEGER NOT NULL
warnings_total INTEGER NOT NULL
report_path TEXT
```

Indices recomendados:

```txt
idx_questions_filters
  (bank_status, university, course, topic, subtopic, difficulty)

idx_questions_source
  (bank_status, source_name, question_year, exam_period)

idx_questions_answer
  (bank_status, has_correct_answer)

idx_questions_import
  (import_id, candidate_id)
```

## Identidad E Idempotencia

`bank_question_id` debe ser estable. Para el MVP:

```txt
bank_question_id = "<import_id>:<candidate_id>"
```

Reglas:

- Si `bank_question_id` no existe, insertar.
- Si existe y la revision sigue aprobada, actualizar campos editables y paths.
- Si existe y la revision ya no esta aprobada tras sincronizar el mismo
  `import_id`, marcar `bank_status: inactive`.
- No borrar filas automaticamente.
- No duplicar preguntas en reejecuciones.
- Preservar `created_at` en updates.
- Actualizar `updated_at` y `synced_at` en cada sync efectiva.

## Validaciones

### Estado

- Solo `review_status: approved` se considera importable.
- Estados `pending`, `rejected` y `needs_fix` se reportan como `skipped`.
- Si un registro dice `approved` pero no tiene `reviewed_at` o `reviewed_by`,
  queda `invalid`.

### Taxonomia

- La fuente esperada es `taxonomy/uni.yaml`.
- `course`, `topic` y `subtopic` deben pertenecer a la jerarquia.
- `difficulty` debe pertenecer a `difficulty_levels`.
- Si la taxonomia no existe o no carga, no se debe importar como activo.
- No se deben inventar categorias.

### Imagen

- La imagen vigente debe existir.
- La imagen vigente debe poder abrirse con Pillow.
- El hash debe calcularse desde bytes reales.
- La copia a `data/approved/images/` debe usar basename seguro.
- La ruta en SQLite debe apuntar a la copia aprobada, no a una ruta temporal.

### Fuente Y Licencia

- `university` debe estar presente.
- `source_name`, `source_type` y `license_status` deben conservarse cuando
  existan.
- `restricted` debe quedar fuera de consultas activas salvo decision futura
  explicita.
- `unknown` y `needs_review` pueden conservarse, pero deben seguir visibles como
  riesgos legales.
- Esta spec no decide derechos comerciales.

### Respuesta Correcta

- `correct_answer` puede ser `null`.
- `has_correct_answer` se deriva de `correct_answer`.
- Las consultas deben poder filtrar preguntas con y sin respuesta.

## API Interna Sugerida

Funcion principal:

```txt
sync_reviewed_import_to_bank(
    import_id,
    data_dir="data",
    taxonomy_path="taxonomy/uni.yaml",
    db_path="data/approved/question_bank.sqlite",
)
```

Funciones de consulta:

```txt
list_bank_questions(filters)
count_bank_questions(filters)
get_filter_options()
```

Filtros soportados:

```txt
university
course
topic
subtopic
difficulty
source_name
source_type
question_year
exam_period
has_correct_answer
license_status
limit
offset
```

Las consultas deben aplicar por defecto:

```txt
bank_status = 'active'
review_status = 'approved'
```

## Reporte De Importacion Del Banco

`data/approved/imports/<bank_import_id>.json` debe incluir:

```txt
bank_import_id
import_id
started_at
finished_at
status
reviewed_candidates_path
db_path
summary
question_results[]
errors[]
warnings[]
```

`summary`:

```txt
questions_seen
questions_imported
questions_updated
questions_skipped
questions_invalid
questions_deactivated
errors_total
warnings_total
```

Cada `question_results[]`:

```txt
candidate_id
external_id
review_status
bank_question_id
result
errors[]
warnings[]
```

Estados de resultado:

```txt
imported
updated
skipped
invalid
deactivated
```

## CLI Local Opcional

Puede agregarse un comando local simple:

```txt
python -m admilab.bank.bank_importer <import_id>
```

Debe imprimir resumen:

```txt
seen
imported
updated
skipped
invalid
deactivated
errors
warnings
```

No debe iniciar servidores ni interfaces.

## Pruebas Esperadas

Priorizar pruebas unitarias e integracion para:

- carga de revisiones aprobadas;
- exclusion de estados no aprobados;
- validacion taxonomica;
- validacion de imagen vigente;
- creacion de schema SQLite;
- insert inicial;
- upsert idempotente;
- desactivacion cuando una pregunta deja de estar aprobada;
- filtros por universidad, curso, tema, subtema, dificultad, fuente, anio,
  periodo y disponibilidad de respuesta;
- preservacion de licencia y metadata de fuente;
- escritura de reporte;
- no modificar `data/candidates/` ni `data/reviewed/`.

No se requiere testear generacion PDF, Telegram, creditos ni B2B.

## Restricciones De Producto

- No aprobar automaticamente preguntas.
- No leer directamente desde ZIPs.
- No usar candidatos `pending` como fuente de banco.
- No usar preguntas `pending`, `rejected` ni `needs_fix` en consultas activas.
- No generar PDF.
- No exponer el banco completo a usuarios finales.
- No crear selector de simulacros para estudiantes.
- No crear Telegram bot.
- No implementar creditos, pagos ni B2B.
- No introducir PostgreSQL, FastAPI ni servicios externos.
- No eliminar datos importados o revisados sin confirmacion.
