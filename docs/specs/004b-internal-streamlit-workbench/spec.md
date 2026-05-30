# 004b-internal-streamlit-workbench - Spec

## Objetivo

Crear una consola interna simple en Streamlit para operar el pipeline local ya
existente de AdmiLab:

```txt
ZIP ChatGPT
-> importacion de candidatos pending
-> revision humana obligatoria
-> sincronizacion explicita al banco SQLite
-> generacion local de PDF con filtros
```

La consola debe ser una capa visual y de orquestacion. No debe mover logica pesada
a Streamlit ni duplicar validaciones ya implementadas en `imports`, `review`,
`bank` o `exams`.

## Por Que Existe

Las specs `001`, `002`, `003` y `004` ya separan las capacidades centrales del
MVP:

- importar paquetes ZIP generados externamente por ChatGPT;
- revisar candidatos de forma humana;
- sincronizar aprobadas a un banco SQLite;
- generar simulacros PDF desde el banco aprobado.

La spec 004b no agrega un producto nuevo. Solo crea una mesa de trabajo interna
para que el operador pueda recorrer el pipeline completo sin saltar entre CLIs,
scripts y una app de revision aislada.

AdmiLab sigue siendo:

> Un motor de generacion de simulacros personalizados por temas.

Esta consola no convierte AdmiLab en LMS, CRM, academia virtual, app de quizzes,
panel de estudiante, Telegram bot, sistema de creditos ni modulo B2B.

## Usuarios

- Operador interno: importa paquetes, revisa el estado del pipeline, sincroniza
  revisiones aprobadas y genera PDFs locales de prueba.
- Revisor humano interno: revisa candidatos desde una pantalla integrada sin
  perder la obligacion de aprobar manualmente cada pregunta.
- Desarrollador del MVP: necesita una UI fina que use los contratos existentes y
  permita probar el flujo end-to-end sin duplicar reglas de negocio.

## Historias De Usuario

- Como operador interno, quiero subir un ZIP ChatGPT y ver el reporte de
  importacion para saber cuantas preguntas quedaron como candidatos `pending`.
- Como revisor humano, quiero entrar desde la consola a la revision de una
  importacion y seguir viendo imagen, metadata, taxonomia, reemplazo de imagen y
  botones de decision.
- Como operador interno, quiero ver que importaciones revisadas tienen preguntas
  `approved` antes de sincronizarlas al banco.
- Como operador interno, quiero sincronizar explicitamente un `import_id`
  revisado al banco SQLite y ver el reporte de importacion del banco.
- Como operador interno, quiero generar un PDF local usando filtros de banco,
  cantidad, alias, marca de agua y clave de respuestas opcional.
- Como responsable del producto, quiero que la consola no permita aprobar
  automaticamente desde ZIP ni generar PDFs desde preguntas no aprobadas.
- Como responsable del banco, quiero que la consola no exponga listados masivos
  ni permita elegir IDs exactos de preguntas para reconstruir el banco.

## Alcance

Incluye:

- App interna de Streamlit para operar el pipeline local.
- Configuracion local de `data_dir`, `taxonomy_path`, `db_path` y alias de
  revisor.
- Vista de estado del pipeline con conteos y ultimos reportes.
- Importacion de ZIP ChatGPT llamando a `admilab.imports.import_chatgpt_package`.
- Revision humana reutilizando la logica existente de `src/admilab/review/`.
- Sincronizacion explicita al banco llamando a
  `admilab.bank.sync_reviewed_import_to_bank`.
- Filtros y conteos de banco usando `admilab.bank` y `admilab.exams`.
- Generacion de PDF llamando a `admilab.exams.generate_exam_pdf`.
- Mensajes claros de errores y warnings devueltos por las capas existentes.
- Tests para helpers de orquestacion, construccion de solicitudes y protecciones
  basicas de UI.

## Fuera De Alcance

No incluye:

- Extraer preguntas directamente desde PDF.
- Recortar imagenes dentro de AdmiLab.
- OCR o reconstruccion textual.
- Cambiar el contrato de importacion, revision, banco o PDF.
- Aprobar candidatos automaticamente al importar un ZIP.
- Sincronizar al banco automaticamente al aprobar una pregunta.
- Usar preguntas `pending`, `rejected` o `needs_fix` para simulacros.
- Telegram bot.
- Creditos, pagos, limites comerciales por usuario o entrega al estudiante.
- B2B, logos institucionales avanzados o variantes para salon.
- LMS, CRM, academia virtual, cuestionarios online o frontend complejo.
- Exportar el banco completo.
- Elegir preguntas por IDs exactos desde la UI de generacion.

## Contrato De Orquestacion

La consola debe usar funciones existentes como fuente de verdad.

Importacion:

```txt
admilab.imports.import_chatgpt_package
```

Revision:

```txt
admilab.review.candidate_loader.list_candidate_imports
admilab.review.candidate_loader.load_candidate_import
admilab.review.review_storage.save_reviewed_candidates
admilab.review.review_report.build_review_report
admilab.review.review_validator.validate_review
admilab.review.image_replacement.replace_candidate_image
admilab.review.taxonomy_options.load_taxonomy_options
```

Banco:

```txt
admilab.bank.list_reviewed_imports
admilab.bank.load_reviewed_candidates_for_bank
admilab.bank.sync_reviewed_import_to_bank
admilab.bank.count_bank_questions
admilab.bank.get_bank_filter_options
```

Examenes:

```txt
admilab.exams.validate_exam_generation_request
admilab.exams.list_exam_candidate_questions
admilab.exams.generate_exam_pdf
```

Si la app actual de revision en `src/admilab/review/app.py` necesita refactor
para ser embebida o reutilizada, ese refactor debe mantener los contratos de
`review` y limitarse a extraer componentes de UI o helpers delgados.

## Layout De Datos

La consola debe respetar el layout definido en `AGENTS.md`:

```txt
data/
  raw/
  imports/
    packages/
    extracted/
  candidates/
  reviewed/
  approved/
  generated/
```

Reglas:

- La importacion escribe bajo `data/imports/` y `data/candidates/`.
- La revision escribe bajo `data/reviewed/`.
- La sincronizacion escribe bajo `data/approved/`.
- La generacion escribe bajo `data/generated/`.
- La consola no debe crear un layout paralelo para los mismos artefactos.
- La consola no debe borrar automaticamente artefactos importados, revisados,
  aprobados o generados.

## Vistas Requeridas

### 1. Estado

Debe mostrar una vista interna de salud del pipeline:

- importaciones con candidatos;
- importaciones revisadas;
- conteos de revision por estado;
- existencia del banco SQLite;
- conteo de preguntas activas aprobadas;
- ultimas generaciones PDF disponibles.

Esta vista no debe listar el banco completo ni mostrar IDs internos de preguntas
como mecanismo de seleccion.

### 2. Importar ZIP

Debe permitir cargar un ZIP ChatGPT y ejecutar la importacion.

Reglas:

- Preferir `st.file_uploader` para evitar entrada libre de rutas locales.
- Guardar el upload en una ubicacion temporal o controlada con nombre seguro.
- Llamar a `import_chatgpt_package`.
- Mostrar `import_id`, status, conteos, errores y warnings del reporte.
- Confirmar visualmente que toda pregunta importada queda como `pending`.
- No permitir convertir preguntas importadas a `approved` en esta vista.

La seguridad interna del ZIP, rutas peligrosas, `questions.json`, imagenes y
taxonomia sigue siendo responsabilidad del importador existente.

### 3. Revisar Preguntas

Debe integrar la experiencia de revision humana existente:

- seleccionar `import_id`;
- ver imagen completa vigente;
- ver metadata sugerida, flags, errores y warnings;
- editar curso, tema, subtema, dificultad, respuesta correcta y notas;
- reemplazar imagen con trazabilidad;
- guardar `pending`, `approved`, `rejected` o `needs_fix`.

Reglas:

- Nada entra en `approved` sin accion explicita del revisor.
- La aprobacion debe seguir validando taxonomia e imagen vigente.
- El guardado debe seguir escribiendo en `data/reviewed/<import_id>/`.
- La vista no debe sincronizar automaticamente al banco despues de aprobar.

### 4. Sincronizar Banco

Debe permitir promover preguntas revisadas aprobadas al banco mediante accion
explicita.

Reglas:

- Listar solo importaciones con `reviewed_candidates.json`.
- Mostrar conteos de `approved`, `pending`, `rejected` y `needs_fix`.
- Llamar a `sync_reviewed_import_to_bank(import_id, data_dir, taxonomy_path,
  db_path)`.
- Mostrar status, importadas, actualizadas, omitidas, invalidas y desactivadas.
- Dejar claro que solo `review_status: approved` puede entrar activo al banco.
- No modificar `data/candidates/` ni `data/reviewed/`.

### 5. Generar PDF

Debe permitir generar un simulacro local desde filtros, no desde IDs.

Filtros esperados:

```txt
university
course
topic
subtopic
difficulty
source_name
question_year
exam_period
has_correct_answer
question_count
include_answer_key
alias
watermark_text
random_seed
```

Reglas:

- Usar opciones y conteos del banco cuando existan.
- Validar la solicitud con `validate_exam_generation_request` o mediante
  `generate_exam_pdf`.
- Llamar a `generate_exam_pdf`.
- Mostrar `generation_id`, status, conteos y acceso al PDF generado.
- No exponer rutas internas ni IDs de banco dentro del PDF.
- No aceptar `bank_question_id`, `bank_question_ids`, `question_ids` ni
  `selected_questions` como entrada de UI.
- No permitir descarga masiva del banco ni listado completo de preguntas.

## Seguridad Basica

- No confiar en nombres de archivos subidos por el usuario; usar basename seguro
  o nombres generados.
- No aceptar import IDs, generation IDs o rutas con separadores, `..`, valores
  vacios o nombres ambiguos.
- No borrar datos desde la consola en esta spec.
- No escribir fuera de `data_dir` salvo uploads temporales controlados.
- No exponer rutas internas, `bank_question_id` o paths de imagen en el PDF.
- No permitir que la generacion acepte selectores por IDs exactos.
- No listar ni exportar todo el banco.
- No saltarse las validaciones de taxonomia, licencia visible, imagenes o estado
  ya definidas por las capas existentes.

## Criterios De Aceptacion

- Dado un ZIP valido, la consola lo importa llamando al importador existente y
  muestra un reporte con candidatos `pending`.
- Dado un ZIP con `review_status: approved`, ninguna pregunta queda aprobada tras
  la importacion desde la consola.
- Dado un `import_id` con candidatos, la vista de revision permite revisar usando
  las mismas reglas de la spec 002.
- Dado un candidato aprobado manualmente, no entra al banco hasta que el operador
  ejecute sincronizacion explicita.
- Dado un `import_id` revisado, la consola sincroniza solo preguntas `approved`
  mediante `sync_reviewed_import_to_bank`.
- Dado un banco SQLite con preguntas activas, la consola muestra conteos por
  filtros sin exponer el banco completo.
- Dado un filtro con suficientes preguntas, la consola genera un PDF local usando
  `generate_exam_pdf`.
- Dado un filtro sin suficientes preguntas, la consola muestra el error del
  generador y no presenta un PDF incompleto como exitoso.
- Dado que el operador intenta usar IDs exactos para generar, la UI no ofrece esa
  entrada y la solicitud resultante no contiene esos campos.
- Los PDFs generados no muestran rutas internas ni IDs internos.
- La feature no implementa Telegram, creditos, pagos, B2B, LMS, CRM ni app de
  quizzes.
