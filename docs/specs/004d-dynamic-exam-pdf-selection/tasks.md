# 004d-dynamic-exam-pdf-selection - Tasks

## T001 - Preparacion

- [ ] Confirmar rama `004d-dynamic-exam-pdf-selection`.
- [ ] Leer `AGENTS.md`.
- [ ] Leer spec, plan y tasks de `004-exam-pdf-generation`.
- [ ] Leer spec, plan y tasks de `004b-internal-streamlit-workbench`.
- [ ] Leer spec, plan y tasks de `004c-workbench-review-ux`.
- [ ] Revisar taxonomias existentes en `taxonomy/`.
- [ ] Revisar generacion actual en `src/admilab/exams`.
- [ ] Revisar vista actual de generacion PDF en `src/admilab/workbench`.
- [ ] Confirmar que no se implementara Telegram, creditos, pagos, B2B, LMS, CRM
  ni quiz online.

## T002 - Tests De Contrato Para `exam_profiles.yaml`

- [ ] Agregar fixture minima de perfiles UNI.
- [ ] Agregar test que exige `version`.
- [ ] Agregar test que exige `universities`.
- [ ] Agregar test que valida universidad existente en taxonomia.
- [ ] Agregar test que valida cursos existentes en taxonomia.
- [ ] Agregar test que valida topics existentes cuando un curso usa cuotas por
  topic.
- [ ] Agregar test que rechaza cuotas fijas faltantes o no positivas.
- [ ] Agregar test que valida `fixed_quotas`.
- [ ] Agregar test que valida cuotas por topic dentro de un curso.
- [ ] Agregar test que valida `configurable_quotas` con `total_questions`.
- [ ] Agregar test que rechaza cursos inventados por el perfil.

## T003 - Crear Y Cargar `exam_profiles.yaml`

- [ ] Crear `taxonomy/exam_profiles.yaml`.
- [ ] Definir `version`.
- [ ] Definir perfil UNI `aptitud_academica`.
- [ ] Definir perfil UNI `matematica`.
- [ ] Definir perfil UNI `ciencias`.
- [ ] Definir contrato futuro Callao `ordinario` si existe taxonomia suficiente o
  dejarlo marcado como pendiente/configurable.
- [ ] Implementar loader de perfiles.
- [ ] Implementar validacion de perfiles contra taxonomia.
- [ ] Ejecutar tests de contrato de perfiles.

## T004 - Tests De Orden De Topics

- [ ] Agregar test que carga topics ordenados por `order`.
- [ ] Agregar test que rechaza `order` duplicado dentro de un curso.
- [ ] Agregar test que reporta topic sin `order` cuando el curso usa rangos.
- [ ] Agregar test que construye rango desde/hasta topic.
- [ ] Agregar test que rechaza `desde.order > hasta.order`.
- [ ] Agregar test que rechaza rango con topics de cursos distintos.
- [ ] Agregar test que carga subtopics ordenados en `humanidades`.
- [ ] Agregar test que construye rango desde/hasta subtopic dentro de un topic
  de `humanidades`.
- [ ] Agregar test que rechaza `order` duplicado en subtopics del mismo topic.

## T005 - Implementar Orden De Topics En Taxonomia

- [ ] Agregar o validar campo `order` en topics de taxonomia requeridos por UNI.
- [ ] Implementar helper `get_ordered_topics`.
- [ ] Implementar helper `get_ordered_subtopics`.
- [ ] Implementar helper para validar unicidad de `order` por curso.
- [ ] Implementar helper para validar unicidad de `order` por topic en
  subtopics.
- [ ] Implementar helper para construir rango de topics.
- [ ] Implementar helper para construir rango de subtopics en `humanidades`.
- [ ] Asegurar que el perfil no duplique el orden de topics.
- [ ] Ejecutar tests de orden de topics.

## T006 - Tests De Modelos De Request Dinamico

- [ ] Agregar test de `DynamicExamRequest` para perfil `fixed_quotas`.
- [ ] Agregar test de seleccion `all_topics`.
- [ ] Agregar test de seleccion `topic_range`.
- [ ] Agregar test que deriva cuotas desde perfil UNI matematica.
- [ ] Agregar test que rechaza campos `bank_question_id`.
- [ ] Agregar test que rechaza campos `bank_question_ids`.
- [ ] Agregar test que rechaza campos `question_ids`.
- [ ] Agregar test que rechaza campos `selected_questions`.

## T007 - Implementar Modelos Y Validacion De Request Dinamico

- [ ] Definir modelos para perfil, curso con cuota y seleccion de topics.
- [ ] Definir modelo de request dinamico.
- [ ] Normalizar selecciones vacias.
- [ ] Derivar cursos y cuotas desde perfil para `fixed_quotas`.
- [ ] Derivar cuotas por topic cuando el perfil las defina dentro de un curso.
- [ ] Permitir seleccion por subtopics para `humanidades`.
- [ ] Permitir cuotas manuales solo para `configurable_quotas`.
- [ ] Validar que cuotas manuales sumen `total_questions`.
- [ ] Mantener rechazo de selectores exactos.
- [ ] Ejecutar tests de request dinamico.

## T008 - Tests De Disponibilidad Agregada

- [ ] Crear banco temporal con preguntas `approved` y `active`.
- [ ] Agregar preguntas inactivas para confirmar exclusion.
- [ ] Agregar preguntas no aprobadas para confirmar exclusion.
- [ ] Agregar pregunta `license_status: restricted` para confirmar exclusion.
- [ ] Agregar test de disponibilidad por curso.
- [ ] Agregar test de disponibilidad por topic.
- [ ] Agregar test de disponibilidad con cuota requerida por topic.
- [ ] Agregar test de disponibilidad con rango de topics.
- [ ] Agregar test donde `can_generate` es false por cuota insuficiente.

## T009 - Implementar Servicio De Disponibilidad

- [ ] Crear servicio para calcular disponibilidad desde request dinamico.
- [ ] Reutilizar queries del banco cuando sea posible.
- [ ] Aplicar siempre `review_status: approved`.
- [ ] Aplicar siempre `bank_status: active`.
- [ ] Excluir `license_status: restricted`.
- [ ] Contar por curso frente a cuota.
- [ ] Contar por topic dentro del rango seleccionado.
- [ ] Contar por subtopic cuando `humanidades` use rangos por tema.
- [ ] Contar por topic frente a cuota cuando el perfil use cuotas por topic.
- [ ] Devolver warnings y errores agregados.
- [ ] No devolver filas individuales del banco para UI.
- [ ] Ejecutar tests de disponibilidad.

## T010 - Tests De Selector Por Cuotas

- [ ] Agregar test de selector UNI matematica con cuotas 10/10/10/10.
- [ ] Agregar test de selector UNI ciencias con cuotas 20/20.
- [ ] Agregar test de selector sin duplicados.
- [ ] Agregar test de selector con `random_seed` reproducible.
- [ ] Agregar test que falla si un curso no cubre cuota.
- [ ] Agregar test que no compensa cuota faltante con otro curso.
- [ ] Agregar test que no selecciona fuera del rango de topics.
- [ ] Agregar test que no compensa un topic insuficiente con otro topic del
  mismo curso.
- [ ] Agregar test que no selecciona restricted, inactive ni pending.

## T011 - Implementar Selector Por Cuotas

- [ ] Construir pool elegible por curso.
- [ ] Aplicar topics calculados desde `all_topics` o rango.
- [ ] Aplicar subtopics calculados cuando `humanidades` use rango por tema.
- [ ] Validar disponibilidad por curso antes de seleccionar.
- [ ] Mezclar con seed interna si existe.
- [ ] Seleccionar exactamente la cuota de cada curso.
- [ ] Seleccionar exactamente la cuota de cada topic cuando el curso use cuotas
  por topic.
- [ ] Evitar duplicados dentro del PDF.
- [ ] Preservar estructura del examen para manifest y PDF.
- [ ] Fallar sin crear PDF exitoso si alguna cuota no se cumple.
- [ ] Ejecutar tests del selector por cuotas.

## T012 - Tests De Workbench Actions Para Wizard

- [ ] Agregar test de cambio de universidad resetea examen incompatible.
- [ ] Agregar test de cambio de examen resetea selecciones de topics
  incompatibles.
- [ ] Agregar test que construye request desde pasos del wizard.
- [ ] Agregar test que incluye cuotas derivadas del perfil.
- [ ] Agregar test que deshabilita generacion cuando `can_generate` es false.
- [ ] Agregar test que confirma whitelist de campos permitidos.
- [ ] Agregar test que confirma que IDs exactos no entran al request.

## T013 - Implementar Wizard Streamlit De Generacion PDF

- [ ] Cambiar vista de generacion PDF a flujo por pasos.
- [ ] Paso 1: seleccionar universidad.
- [ ] Paso 2: seleccionar tipo de examen disponible para la universidad.
- [ ] Paso 3: mostrar cursos y cuotas derivadas del perfil.
- [ ] Paso 4: seleccionar todos los temas o rango desde/hasta por curso.
- [ ] Paso 5: mostrar disponibilidad y warnings.
- [ ] Paso 6: generar PDF cuando `can_generate` sea true.
- [ ] Resetear estado dependiente al cambiar universidad o examen.
- [ ] No mostrar listado de preguntas individuales.
- [ ] Ejecutar tests de actions del wizard.

## T014 - Tests De Perfil UNI Obligatorio

- [ ] Agregar test que `uni` expone `aptitud_academica`.
- [ ] Agregar test que `uni` expone `matematica`.
- [ ] Agregar test que `uni` expone `ciencias`.
- [ ] Agregar test que `matematica` define 10 aritmetica.
- [ ] Agregar test que `matematica` define 10 algebra.
- [ ] Agregar test que `matematica` define 10 geometria.
- [ ] Agregar test que `matematica` define 10 trigonometria.
- [ ] Agregar test que `ciencias` define 20 fisica y 20 quimica.
- [ ] Agregar test que `aptitud_academica` define 25 razonamiento matematico.
- [ ] Agregar test que `aptitud_academica` define 25 razonamiento verbal.
- [ ] Agregar test que `aptitud_academica` soporta cuotas por topic para
  `humanidades` cuando el perfil las configure.

## T015 - Implementar Y Validar Perfil UNI

- [ ] Confirmar IDs reales de cursos UNI en taxonomia.
- [ ] Mapear aptitud academica a cursos y cuotas reales disponibles.
- [ ] Si Aptitud Academica incluye Humanidades, modelar `humanidades` como curso
  con cuotas por topic, no como cursos independientes inventados.
- [ ] En Humanidades, tratar los topics como areas internas y los subtopics como
  temas seleccionables por rango.
- [ ] Mapear matematica a aritmetica, algebra, geometria y trigonometria.
- [ ] Mapear ciencias a fisica y quimica.
- [ ] Documentar cualquier cuota de humanidades que quede pendiente por falta de
  taxonomia o decision de producto.
- [ ] Ejecutar tests de perfil UNI obligatorio.

## T016 - Tests De Callao Futuro

- [ ] Agregar test de perfil Callao `ordinario` cuando exista taxonomia.
- [ ] Agregar test de `total_questions: 100`.
- [ ] Agregar test de cuotas manuales que suman 100.
- [ ] Agregar test de cuotas manuales que no suman 100.
- [ ] Agregar test que no inventa cursos si falta taxonomia Callao.

## T017 - Preparar Contrato Callao

- [ ] Definir perfil futuro Callao solo si la taxonomia permite validarlo.
- [ ] Usar `configurable_quotas` si no hay cuotas oficiales por curso.
- [ ] Exigir suma 100 para cuotas manuales.
- [ ] Mostrar error claro si Callao no esta listo por falta de taxonomia.
- [ ] Ejecutar tests de Callao futuro.

## T018 - Tests De PDF Con Trazabilidad

- [ ] Agregar test que PDF incluye universidad y tipo de examen.
- [ ] Agregar test que PDF incluye `generation_id`.
- [ ] Agregar test que PDF incluye resumen de cuotas o filtros principales.
- [ ] Agregar test que trazabilidad visible incluye curso y topic.
- [ ] Agregar test que trazabilidad visible incluye anio, periodo o numero
  original cuando existen.
- [ ] Agregar test que PDF no incluye `bank_question_id`.
- [ ] Agregar test que PDF no incluye rutas internas.
- [ ] Agregar test de hoja final de respuestas imprimible.

## T019 - Implementar PDF Y Manifest Dinamicos

- [ ] Extender PDF para mostrar perfil de examen.
- [ ] Agregar resumen de cuotas y rangos seleccionados.
- [ ] Agregar trazabilidad visible por pregunta o tabla asociada.
- [ ] Mantener imagen completa como fuente principal.
- [ ] Agregar hoja final de respuestas cuando corresponda.
- [ ] Mostrar `sin clave` cuando falte respuesta.
- [ ] Extender manifest con perfil, cuotas, rangos y disponibilidad.
- [ ] No exponer IDs internos ni rutas en PDF visible.
- [ ] Ejecutar tests de PDF y manifest.

## T020 - Tests End-To-End De Generacion Dinamica

- [ ] Crear banco temporal suficiente para UNI matematica.
- [ ] Generar examen UNI matematica desde request dinamico.
- [ ] Verificar cuotas 10/10/10/10.
- [ ] Verificar que el PDF existe y se puede abrir.
- [ ] Verificar que el manifest existe.
- [ ] Verificar que preguntas seleccionadas pertenecen a rangos elegidos.
- [ ] Crear banco temporal insuficiente y confirmar error antes de PDF exitoso.
- [ ] Confirmar que el banco SQLite no cambia durante la generacion.

## T021 - Seguridad Anti-Extraccion

- [ ] Confirmar que wizard no tiene selector por `bank_question_id`.
- [ ] Confirmar que request no acepta `bank_question_id`.
- [ ] Confirmar que request no acepta `bank_question_ids`.
- [ ] Confirmar que request no acepta `question_ids`.
- [ ] Confirmar que request no acepta `selected_questions`.
- [ ] Confirmar que disponibilidad muestra conteos agregados, no filas.
- [ ] Confirmar que PDF no muestra IDs internos.
- [ ] Confirmar que PDF no muestra rutas internas.
- [ ] Confirmar que cada generacion queda registrada en manifest interno.

## T022 - Verificacion Manual En Workbench

- [ ] Ejecutar `streamlit run src/admilab/workbench/app.py`.
- [ ] Abrir vista de generacion PDF.
- [ ] Seleccionar universidad `uni`.
- [ ] Confirmar que aparecen `aptitud_academica`, `matematica` y `ciencias`.
- [ ] Seleccionar `matematica`.
- [ ] Confirmar cuotas 10/10/10/10.
- [ ] Elegir rango de topics por curso.
- [ ] Confirmar disponibilidad por curso y topic.
- [ ] Generar PDF con hoja de respuestas.
- [ ] Abrir PDF y confirmar trazabilidad visible.
- [ ] Confirmar que no aparecen IDs internos ni rutas.
- [ ] Probar rango insuficiente y confirmar que no genera PDF exitoso.

## T023 - Cierre De Feature

- [ ] Ejecutar tests relevantes.
- [ ] Revisar que `exam_profiles.yaml` no inventa cursos ni topics.
- [ ] Revisar que el orden natural vive en `order` de topics y, para
  `humanidades`, tambien en `order` de subtopics.
- [ ] Revisar que no se duplico orden de topics dentro del perfil.
- [ ] Revisar que generacion usa solo preguntas `approved` y `active`.
- [ ] Revisar que no se implemento Telegram.
- [ ] Revisar que no se implementaron creditos ni pagos.
- [ ] Revisar que no se implemento B2B.
- [ ] Revisar que no se implemento LMS, CRM ni quiz online.
- [ ] Preparar commits pequenos con formato
  `<type>(004d-dynamic-exam-pdf-selection/T0XX): ...`.
