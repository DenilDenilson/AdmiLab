# 004d-dynamic-exam-pdf-selection - Tasks

## T001 - Preparacion

- [x] Confirmar rama `004d-dynamic-exam-pdf-selection`.
- [x] Leer `AGENTS.md`.
- [x] Leer spec, plan y tasks de `004-exam-pdf-generation`.
- [x] Leer spec, plan y tasks de `004b-internal-streamlit-workbench`.
- [x] Leer spec, plan y tasks de `004c-workbench-review-ux`.
- [x] Revisar taxonomias existentes en `taxonomy/`.
- [x] Revisar generacion actual en `src/admilab/exams`.
- [x] Revisar vista actual de generacion PDF en `src/admilab/workbench`.
- [x] Confirmar que no se implementara Telegram, creditos, pagos, B2B, LMS, CRM
  ni quiz online.

## T002 - Tests De Contrato Para `exam_profiles.yaml`

- [x] Agregar fixture minima de perfiles UNI.
- [x] Agregar test que exige `version`.
- [x] Agregar test que exige `universities`.
- [x] Agregar test que valida universidad existente en taxonomia.
- [x] Agregar test que valida cursos existentes en taxonomia.
- [x] Agregar test que valida topics existentes cuando un curso usa cuotas por
  topic.
- [x] Agregar test que rechaza cuotas fijas faltantes o no positivas.
- [x] Agregar test que valida `fixed_quotas`.
- [x] Agregar test que valida cuotas por topic dentro de un curso.
- [x] Agregar test que rechaza cursos inventados por el perfil.

## T003 - Crear Y Cargar `exam_profiles.yaml`

- [x] Crear `taxonomy/exam_profiles.yaml`.
- [x] Definir `version`.
- [x] Definir perfil UNI `aptitud_academica`.
- [x] Definir perfil UNI `matematica`.
- [x] Definir perfil UNI `ciencias`.
- [x] Implementar loader de perfiles.
- [x] Implementar validacion de perfiles contra taxonomia.
- [x] Ejecutar tests de contrato de perfiles.

## T004 - Tests De Orden De Topics

- [x] Agregar test que carga topics ordenados por `order`.
- [x] Agregar test que rechaza `order` duplicado dentro de un curso.
- [x] Agregar test que reporta topic sin `order` cuando el curso usa rangos.
- [x] Agregar test que construye rango desde/hasta topic.
- [x] Agregar test que rechaza `desde.order > hasta.order`.
- [x] Agregar test que rechaza rango con topics de cursos distintos.
- [x] Agregar test que carga subtopics ordenados en `humanidades`.
- [x] Agregar test que construye rango desde/hasta subtopic dentro de un topic
  de `humanidades`.
- [x] Agregar test que rechaza `order` duplicado en subtopics del mismo topic.

## T005 - Implementar Orden De Topics En Taxonomia

- [x] Agregar o validar campo `order` en topics de taxonomia requeridos por UNI.
- [x] Implementar helper `get_ordered_topics`.
- [x] Implementar helper `get_ordered_subtopics`.
- [x] Implementar helper para validar unicidad de `order` por curso.
- [x] Implementar helper para validar unicidad de `order` por topic en
  subtopics.
- [x] Implementar helper para construir rango de topics.
- [x] Implementar helper para construir rango de subtopics en `humanidades`.
- [x] Asegurar que el perfil no duplique el orden de topics.
- [x] Ejecutar tests de orden de topics.

## T006 - Tests De Modelos De Request Dinamico

- [x] Agregar test de `DynamicExamRequest` para perfil `fixed_quotas`.
- [x] Agregar test de seleccion `all_topics`.
- [x] Agregar test de seleccion `topic_range`.
- [x] Agregar test que deriva cuotas desde perfil UNI matematica.
- [x] Agregar test que rechaza campos `bank_question_id`.
- [x] Agregar test que rechaza campos `bank_question_ids`.
- [x] Agregar test que rechaza campos `question_ids`.
- [x] Agregar test que rechaza campos `selected_questions`.

## T007 - Implementar Modelos Y Validacion De Request Dinamico

- [x] Definir modelos para perfil, curso con cuota y seleccion de topics.
- [x] Definir modelo de request dinamico.
- [x] Normalizar selecciones vacias.
- [x] Derivar cursos y cuotas desde perfil para `fixed_quotas`.
- [x] Derivar cuotas por topic cuando el perfil las defina dentro de un curso.
- [x] Permitir seleccion por subtopics para `humanidades`.
- [x] Mantener rechazo de selectores exactos.
- [x] Ejecutar tests de request dinamico.

## T008 - Tests De Disponibilidad Agregada

- [x] Crear banco temporal con preguntas `approved` y `active`.
- [x] Agregar preguntas inactivas para confirmar exclusion.
- [x] Agregar preguntas no aprobadas para confirmar exclusion.
- [x] Agregar pregunta `license_status: restricted` para confirmar exclusion.
- [x] Agregar test de disponibilidad por curso.
- [x] Agregar test de disponibilidad por topic.
- [x] Agregar test de disponibilidad con cuota requerida por topic.
- [x] Agregar test de disponibilidad con rango de topics.
- [x] Agregar test donde `can_generate` es false por cuota insuficiente.

## T009 - Implementar Servicio De Disponibilidad

- [x] Crear servicio para calcular disponibilidad desde request dinamico.
- [x] Reutilizar queries del banco cuando sea posible.
- [x] Aplicar siempre `review_status: approved`.
- [x] Aplicar siempre `bank_status: active`.
- [x] Excluir `license_status: restricted`.
- [x] Contar por curso frente a cuota.
- [x] Contar por topic dentro del rango seleccionado.
- [x] Contar por subtopic cuando `humanidades` use rangos por tema.
- [x] Contar por topic frente a cuota cuando el perfil use cuotas por topic.
- [x] Devolver warnings y errores agregados.
- [x] No devolver filas individuales del banco para UI.
- [x] Ejecutar tests de disponibilidad.

## T010 - Tests De Selector Por Cuotas

- [x] Agregar test de selector UNI matematica con cuotas 10/10/10/10.
- [x] Agregar test de selector UNI ciencias con cuotas 20/20.
- [x] Agregar test de selector sin duplicados.
- [x] Agregar test de selector con `random_seed` reproducible.
- [x] Agregar test que falla si un curso no cubre cuota.
- [x] Agregar test que no compensa cuota faltante con otro curso.
- [x] Agregar test que no selecciona fuera del rango de topics.
- [x] Agregar test que no compensa un topic insuficiente con otro topic del
  mismo curso.
- [x] Agregar test que no selecciona restricted, inactive ni pending.

## T011 - Implementar Selector Por Cuotas

- [x] Construir pool elegible por curso.
- [x] Aplicar topics calculados desde `all_topics` o rango.
- [x] Aplicar subtopics calculados cuando `humanidades` use rango por tema.
- [x] Validar disponibilidad por curso antes de seleccionar.
- [x] Mezclar con seed interna si existe.
- [x] Seleccionar exactamente la cuota de cada curso.
- [x] Seleccionar exactamente la cuota de cada topic cuando el curso use cuotas
  por topic.
- [x] Evitar duplicados dentro del PDF.
- [x] Preservar estructura del examen para manifest y PDF.
- [x] Fallar sin crear PDF exitoso si alguna cuota no se cumple.
- [x] Ejecutar tests del selector por cuotas.

## T012 - Tests De Workbench Actions Para Wizard

- [x] Agregar test de cambio de universidad resetea examen incompatible.
- [x] Agregar test de cambio de examen resetea selecciones de topics
  incompatibles.
- [x] Agregar test que construye request desde pasos del wizard.
- [x] Agregar test que incluye cuotas derivadas del perfil.
- [x] Agregar test que deshabilita generacion cuando `can_generate` es false.
- [x] Agregar test que confirma whitelist de campos permitidos.
- [x] Agregar test que confirma que IDs exactos no entran al request.

## T013 - Implementar Wizard Streamlit De Generacion PDF

- [x] Cambiar vista de generacion PDF a flujo por pasos.
- [x] Paso 1: seleccionar universidad.
- [x] Paso 2: seleccionar tipo de examen disponible para la universidad.
- [x] Paso 3: mostrar cursos y cuotas derivadas del perfil.
- [x] Paso 4: seleccionar todos los temas o rango desde/hasta por curso.
- [x] Paso 5: mostrar disponibilidad y warnings.
- [x] Paso 6: generar PDF cuando `can_generate` sea true.
- [x] Resetear estado dependiente al cambiar universidad o examen.
- [x] No mostrar listado de preguntas individuales.
- [x] Ejecutar tests de actions del wizard.

## T014 - Tests De Perfil UNI Obligatorio

- [x] Agregar test que `uni` expone `aptitud_academica`.
- [x] Agregar test que `uni` expone `matematica`.
- [x] Agregar test que `uni` expone `ciencias`.
- [x] Agregar test que `matematica` define 10 aritmetica.
- [x] Agregar test que `matematica` define 10 algebra.
- [x] Agregar test que `matematica` define 10 geometria.
- [x] Agregar test que `matematica` define 10 trigonometria.
- [x] Agregar test que `ciencias` define 20 fisica y 20 quimica.
- [x] Agregar test que `aptitud_academica` define 25 razonamiento matematico.
- [x] Agregar test que `aptitud_academica` define 25 razonamiento verbal.
- [x] Agregar test que `aptitud_academica` soporta cuotas por topic para
  `humanidades` cuando el perfil las configure.

## T015 - Implementar Y Validar Perfil UNI

- [x] Confirmar IDs reales de cursos UNI en taxonomia.
- [x] Mapear aptitud academica a cursos y cuotas reales disponibles.
- [x] Si Aptitud Academica incluye Humanidades, modelar `humanidades` como curso
  con cuotas por topic, no como cursos independientes inventados.
- [x] En Humanidades, tratar los topics como areas internas y los subtopics como
  temas seleccionables por rango.
- [x] Mapear matematica a aritmetica, algebra, geometria y trigonometria.
- [x] Mapear ciencias a fisica y quimica.
- [x] Documentar cualquier cuota de humanidades que quede pendiente por falta de
  taxonomia o decision de producto.
- [x] Ejecutar tests de perfil UNI obligatorio.

## T016 - Tests De PDF Con Trazabilidad

- [x] Agregar test que PDF incluye universidad y tipo de examen.
- [x] Agregar test que PDF incluye `generation_id`.
- [x] Agregar test que PDF incluye resumen de cuotas o filtros principales.
- [x] Agregar test que trazabilidad visible incluye curso y topic.
- [x] Agregar test que trazabilidad visible incluye anio, periodo o numero
  original cuando existen.
- [x] Agregar test que PDF no incluye `bank_question_id`.
- [x] Agregar test que PDF no incluye rutas internas.
- [x] Agregar test de hoja final de respuestas imprimible.

## T017 - Implementar PDF Y Manifest Dinamicos

- [x] Extender PDF para mostrar perfil de examen.
- [x] Agregar resumen de cuotas y rangos seleccionados.
- [x] Agregar trazabilidad visible por pregunta o tabla asociada.
- [x] Mantener imagen completa como fuente principal.
- [x] Agregar hoja final de respuestas cuando corresponda.
- [x] Mostrar `sin clave` cuando falte respuesta.
- [x] Extender manifest con perfil, cuotas, rangos y disponibilidad.
- [x] No exponer IDs internos ni rutas en PDF visible.
- [x] Ejecutar tests de PDF y manifest.

## T018 - Tests End-To-End De Generacion Dinamica

- [x] Crear banco temporal suficiente para UNI matematica.
- [x] Generar examen UNI matematica desde request dinamico.
- [x] Verificar cuotas 10/10/10/10.
- [x] Verificar que el PDF existe y se puede abrir.
- [x] Verificar que el manifest existe.
- [x] Verificar que preguntas seleccionadas pertenecen a rangos elegidos.
- [x] Crear banco temporal insuficiente y confirmar error antes de PDF exitoso.
- [x] Confirmar que el banco SQLite no cambia durante la generacion.

## T019 - Seguridad Anti-Extraccion

- [x] Confirmar que wizard no tiene selector por `bank_question_id`.
- [x] Confirmar que request no acepta `bank_question_id`.
- [x] Confirmar que request no acepta `bank_question_ids`.
- [x] Confirmar que request no acepta `question_ids`.
- [x] Confirmar que request no acepta `selected_questions`.
- [x] Confirmar que disponibilidad muestra conteos agregados, no filas.
- [x] Confirmar que PDF no muestra IDs internos.
- [x] Confirmar que PDF no muestra rutas internas.
- [x] Confirmar que cada generacion queda registrada en manifest interno.

## T020 - Verificacion Manual En Workbench

- [x] Ejecutar `streamlit run src/admilab/workbench/app.py`.
- [x] Abrir vista de generacion PDF.
- [x] Seleccionar universidad `uni`.
- [x] Confirmar que aparecen `aptitud_academica`, `matematica` y `ciencias`.
- [x] Seleccionar `matematica`.
- [x] Confirmar cuotas 10/10/10/10.
- [x] Elegir rango de topics por curso.
- [x] Confirmar disponibilidad por curso y topic.
- [x] Generar PDF con hoja de respuestas.
- [x] Abrir PDF y confirmar trazabilidad visible.
- [x] Confirmar que no aparecen IDs internos ni rutas.
- [x] Probar rango insuficiente y confirmar que no genera PDF exitoso.

## T021 - Cierre De Feature

- [x] Ejecutar tests relevantes.
- [x] Revisar que `exam_profiles.yaml` no inventa cursos ni topics.
- [x] Revisar que el orden natural vive en `order` de topics y, para
  `humanidades`, tambien en `order` de subtopics.
- [x] Revisar que no se duplico orden de topics dentro del perfil.
- [x] Revisar que generacion usa solo preguntas `approved` y `active`.
- [x] Revisar que no se implemento Telegram.
- [x] Revisar que no se implementaron creditos ni pagos.
- [x] Revisar que no se implemento B2B.
- [x] Revisar que no se implemento LMS, CRM ni quiz online.
- [x] Preparar commits pequenos con formato
  `<type>(004d-dynamic-exam-pdf-selection/T0XX): ...`.
