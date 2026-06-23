# 002-human-review - Plan

## Enfoque General

Implementar una herramienta interna de revision humana con Streamlit sobre los
candidatos creados por `001-import-chatgpt-package`.

El enfoque MVP es local, simple y auditable:

- leer candidatos desde filesystem;
- mostrar imagen completa y metadata sugerida;
- validar contra `taxonomy/uni.yaml`;
- guardar revisiones en `data/reviewed/<import_id>/`;
- no construir el banco aprobado final.

La implementacion debe mantener separadas tres capas de datos:

```txt
data/candidates/   -> entrada importada y pending
data/reviewed/     -> decisiones humanas y correcciones
data/approved/     -> fuera de alcance para esta spec
```

## Arquitectura Propuesta

Estructura sugerida para codigo futuro:

```txt
src/
  admilab/
    review/
      __init__.py
      app.py
      candidate_loader.py
      review_models.py
      review_storage.py
      review_validator.py
      image_replacement.py
      taxonomy_options.py
      review_report.py
```

Responsabilidades:

- `app.py`: interfaz Streamlit y coordinacion de interacciones.
- `candidate_loader.py`: lista importaciones y carga `candidates.json`.
- `review_models.py`: define registros revisados y eventos de revision.
- `review_storage.py`: lee y escribe artefactos bajo `data/reviewed/`.
- `review_validator.py`: valida estado, campos requeridos y aprobacion.
- `image_replacement.py`: valida, copia y registra reemplazos de imagen.
- `taxonomy_options.py`: carga `taxonomy/uni.yaml` y produce opciones
  dependientes para curso, tema, subtema y dificultad.
- `review_report.py`: calcula avance de revision y serializa reportes simples.

## Interfaz Streamlit

La interfaz inicial debe ser utilitaria y enfocada en revision, no en marketing ni
en experiencia de estudiante.

Vista minima:

- Selector de `import_id`.
- Resumen de avance: total, pending, approved, rejected, needs_fix.
- Lista o selector de preguntas por `candidate_id`, `external_id` y numero.
- Panel principal con imagen completa.
- Panel de metadata sugerida y advertencias.
- Formulario de edicion de campos revisables.
- Control para subir o seleccionar imagen de reemplazo.
- Botones de accion: guardar, aprobar, rechazar, marcar `needs_fix`.

La pantalla no debe presentar flujos de simulacro, pagos, creditos, Telegram ni
funciones para estudiantes.

## Flujo Tecnico

1. Iniciar Streamlit con un `data_dir` configurable, por defecto `data`.
2. Listar directorios en `data/candidates/`.
3. Para cada importacion, detectar `candidates.json`.
4. Cargar `taxonomy/uni.yaml`.
5. Cuando el usuario selecciona un `import_id`, cargar:
   - candidatos importados;
   - revisiones existentes si ya hay `data/reviewed/<import_id>/reviewed_candidates.json`;
   - imagenes originales desde `data/candidates/<import_id>/images/`;
   - imagenes reemplazadas desde `data/reviewed/<import_id>/images/`.
6. Combinar candidato importado con revision existente sin perder campos
   originales.
7. Mostrar imagen vigente:
   - `current_image_path` si existe;
   - si no, `image_path` del candidato importado.
8. Poblar selects de taxonomia:
   - curso desde `courses`;
   - tema desde los temas del curso elegido;
   - subtema desde los subtemas del tema elegido;
   - dificultad desde `difficulty_levels`.
9. Validar el formulario antes de persistir.
10. Guardar cambios en `data/reviewed/<import_id>/reviewed_candidates.json`.
11. Escribir o actualizar `review_report.json`.

## Contrato De Datos Revisados

`reviewed_candidates.json` debe ser una lista de registros revisados. Cada registro
debe conservar los campos principales del candidato y agregar metadata de revision.

Campos minimos recomendados:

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
original_image_path
current_image_path
original_image_filename
image_sha256
current_image_sha256
statement
alternatives
solution
extraction_confidence
classification_confidence
classification_reason
review_status
review_notes
review_errors
review_warnings
flags
reviewed_at
reviewed_by
created_at
updated_at
```

Reglas:

- `image_path` del candidato importado debe conservarse como referencia historica.
- `original_image_path` debe apuntar a la imagen importada originalmente.
- `current_image_path` debe apuntar a la imagen vigente para revision.
- Si no hay reemplazo, `current_image_path` puede ser igual a
  `original_image_path`.
- `review_status` puede ser `pending`, `approved`, `rejected` o `needs_fix`.
- `approved` solo puede escribirse por accion explicita de un revisor.
- `reviewed_at` se actualiza cuando el revisor toma una decision no `pending`.
- `reviewed_by` puede ser un alias local configurable para el MVP.

## Trazabilidad De Reemplazo De Imagen

Cuando se reemplaza una imagen, registrar un evento de reemplazo dentro del
registro revisado.

Campos recomendados:

```txt
image_replacements[]
  replaced_at
  replaced_by
  original_image_path
  previous_image_path
  new_image_path
  new_image_sha256
  replacement_reason
```

Reglas:

- La imagen original importada no se elimina.
- La imagen reemplazada se copia a `data/reviewed/<import_id>/images/`.
- El nombre interno debe usar hash y basename seguro.
- El sistema debe validar que la nueva imagen pueda abrirse con Pillow.
- Una pregunta con reemplazo pendiente de razon puede guardarse como `pending` o
  `needs_fix`, pero no aprobarse si falta trazabilidad minima.

## Persistencia En Filesystem

Salida propuesta:

```txt
data/
  reviewed/
    <import_id>/
      reviewed_candidates.json
      review_report.json
      images/
        <image_sha256>_<original_name>
```

`reviewed_candidates.json` debe escribirse con formato estable para facilitar
revision en git cuando se usen fixtures o datos de prueba.

`review_report.json` debe incluir:

```txt
import_id
started_at
updated_at
summary
status
errors[]
warnings[]
```

`summary` debe incluir:

```txt
questions_total
questions_pending
questions_approved
questions_rejected
questions_needs_fix
questions_with_replaced_image
```

Estados sugeridos del reporte:

```txt
not_started
in_progress
completed
```

`completed` significa que no quedan preguntas `pending`. No significa que todas
esten aprobadas.

## Validaciones

### Carga De Candidatos

- El `import_id` debe existir en `data/candidates/`.
- `candidates.json` debe existir y ser JSON valido.
- Cada candidato debe tener `candidate_id`, `import_id`, `external_id`,
  `review_status` e `image_path`.
- Si una imagen original no existe o no puede abrirse, la pregunta debe mostrarse
  como problema y no puede aprobarse.

### Taxonomia

- La fuente esperada es `taxonomy/uni.yaml`.
- No se deben inventar cursos, temas ni subtemas.
- Si la taxonomia no existe o no carga, se puede visualizar candidatos, pero no
  aprobar preguntas.
- `course`, `topic` y `subtopic` deben pertenecer a la jerarquia de la taxonomia.
- `difficulty` debe pertenecer a `difficulty_levels`.

### Estados

- Estados validos: `pending`, `approved`, `rejected`, `needs_fix`.
- `approved` requiere validacion completa.
- `rejected` debe permitir campos incompletos, pero debe conservar imagen y
  metadata disponible.
- `needs_fix` debe permitir campos incompletos y debe quedar visible en reportes.
- `pending` se usa cuando aun no hay decision humana.

### Aprobacion

Para aprobar una pregunta deben cumplirse como minimo:

- imagen vigente existente y valida;
- `course` valido;
- `topic` valido;
- `subtopic` valido;
- `difficulty` valido;
- `correct_answer` valido si esta presente;
- ausencia de `correct_answer` registrada de forma visible si no se conoce;
- `reviewed_by` presente;
- `reviewed_at` generado por el sistema.

Si alguno de estos puntos falla, el sistema debe impedir `approved` y mostrar
errores de revision.

## Manejo De Conflictos

Para el MVP, la revision puede asumir un solo revisor a la vez sobre un mismo
`import_id`.

Medidas minimas:

- escribir `updated_at` por registro;
- evitar guardar si el archivo de revision cambio desde que se cargo, cuando sea
  razonable implementarlo;
- no borrar revisiones existentes al recargar candidatos;
- preservar campos desconocidos para no perder datos de specs futuras.

No se requiere colaboracion multiusuario ni bloqueo distribuido.

## Dependencias Minimas

Dependencias esperadas:

- `Streamlit`: interfaz interna.
- `Pillow`: validar y abrir imagenes de reemplazo.
- `PyYAML`: leer `taxonomy/uni.yaml`.

Libreria estandar:

- `json`
- `pathlib`
- `hashlib`
- `datetime`
- `shutil`

No introducir FastAPI, PostgreSQL, frontend complejo, autenticacion externa ni
servicios remotos para esta feature.

## Pruebas Esperadas

Priorizar pruebas unitarias para:

- carga de candidatos;
- merge entre candidato importado y revision existente;
- validacion de taxonomia;
- validacion de aprobacion;
- reemplazo de imagen;
- escritura de `reviewed_candidates.json`;
- conteos de `review_report.json`.

La interfaz Streamlit puede cubrirse inicialmente con pruebas de funciones puras y
una verificacion manual documentada.

## Restricciones De Producto

- No aprobar automaticamente.
- No escribir en `data/approved/`.
- No crear ni modificar banco SQLite.
- No generar PDF.
- No crear Telegram bot.
- No implementar creditos, pagos ni B2B.
- No convertir la herramienta en LMS, CRM, academia virtual ni app de quizzes.
- No exponer el banco completo a usuarios finales.
- No eliminar datos importados sin confirmacion explicita.
