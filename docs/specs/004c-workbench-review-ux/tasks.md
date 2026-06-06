# 004c-workbench-review-ux - Tasks

## T001 - Preparacion

- [ ] Confirmar rama `004c-workbench-review-ux`.
- [ ] Leer `AGENTS.md`.
- [ ] Leer spec, plan y tasks de `004b-internal-streamlit-workbench`.
- [ ] Revisar codigo actual en `src/admilab/review`.
- [ ] Revisar codigo actual en `src/admilab/bank`.
- [ ] Revisar codigo actual en `src/admilab/exams`.
- [ ] Revisar codigo actual en `src/admilab/workbench`.
- [ ] Confirmar que no se implementara Telegram, creditos, pagos, B2B, LMS ni
  CRM.

## T002 - Tests Base De Subtopic Opcional En Review

- [ ] Agregar test donde `validate_review` permite `approved` sin `subtopic` si
  `course`, `topic`, `difficulty` e imagen son validos.
- [ ] Agregar test donde `validate_review` rechaza `approved` con `subtopic`
  desconocido.
- [ ] Agregar test donde `course`, `topic` y `difficulty` siguen siendo
  obligatorios para `approved`.
- [ ] Confirmar que estados no aprobados siguen reportando warnings utiles.

## T003 - Implementar Subtopic Opcional En Review

- [ ] Quitar `subtopic` de campos obligatorios para aprobar.
- [ ] Cambiar validacion de taxonomia para que `subtopic` vacio no bloquee.
- [ ] Mantener validacion de `subtopic` cuando tenga valor.
- [ ] Mantener `course`, `topic` y `difficulty` como obligatorios.
- [ ] Ejecutar tests de review relevantes.

## T004 - Tests Base De Subtopic Opcional En Banco

- [ ] Agregar test de `validate_reviewed_candidate_for_bank` para approved sin
  `subtopic`.
- [ ] Agregar test de banco para approved con `subtopic` desconocido.
- [ ] Agregar test de sync/import que guarde pregunta activa sin `subtopic`.
- [ ] Agregar test de schema o migracion que permita `subtopic NULL`.

## T005 - Implementar Subtopic Opcional En Banco

- [ ] Cambiar `bank_validator.py` para no requerir `subtopic`.
- [ ] Validar `subtopic` contra taxonomia solo cuando tenga valor.
- [ ] Cambiar `repository.py` para que schema nuevo permita `subtopic NULL`.
- [ ] Definir migracion local segura para bancos existentes con `subtopic NOT
  NULL`, sin borrar datos.
- [ ] Cambiar `bank_importer.py` para guardar `subtopic` opcional.
- [ ] Confirmar que `source_payload_json` conserva el candidato original.
- [ ] Ejecutar tests de bank relevantes.

## T006 - Tests De Filtros Multiples En Banco

- [ ] Agregar test de `count_bank_questions` con filtro escalar existente.
- [ ] Agregar test de `count_bank_questions` con lista de universidades.
- [ ] Agregar test de filtros multiples por curso y tema.
- [ ] Agregar test donde lista vacia equivale a sin filtro.
- [ ] Agregar test donde valores blancos o duplicados se limpian.
- [ ] Agregar test de `get_bank_filter_options` con filtros multiples.

## T007 - Implementar Filtros Multiples En Banco

- [ ] Extender normalizacion de `BankQuestionFilters` o queries para aceptar
  strings y colecciones.
- [ ] Actualizar `_where_clause` para usar `IN` parametrizado cuando corresponda.
- [ ] Mantener compatibilidad con filtros escalares.
- [ ] Mantener `limit` y `offset` sin semantica multiple.
- [ ] Actualizar opciones dependientes de filtros.
- [ ] Ejecutar tests de bank queries.

## T008 - Tests De Filtros Multiples En Examenes

- [ ] Agregar test de request valido con varias universidades.
- [ ] Agregar test de request valido con varios cursos y temas.
- [ ] Agregar test donde filtro vacio significa todas las opciones.
- [ ] Agregar test que confirme rechazo de `bank_question_id`.
- [ ] Agregar test que confirme rechazo de `bank_question_ids`.
- [ ] Agregar test que confirme rechazo de `question_ids`.
- [ ] Agregar test que confirme rechazo de `selected_questions`.
- [ ] Agregar test de selector usando multiples filtros.

## T009 - Implementar Filtros Multiples En Examenes

- [ ] Ajustar modelos o normalizadores para aceptar `str | list[str] | None` en
  `university`, `course` y `topic`.
- [ ] Mantener compatibilidad con requests escalares existentes.
- [ ] Cambiar validacion para que lista vacia no bloquee generacion.
- [ ] Mantener limite de `question_count`.
- [ ] Mantener rechazo de selectores exactos.
- [ ] Pasar filtros multiples normalizados a `BankQuestionFilters`.
- [ ] Ejecutar tests de exams relevantes.

## T010 - Tests De Workbench Actions Para Multiselect

- [ ] Agregar test de `build_exam_request_from_form` con listas seleccionadas.
- [ ] Agregar test de listas vacias como filtro no restrictivo.
- [ ] Agregar test de limpieza de strings vacios y duplicados.
- [ ] Agregar test que confirme whitelist de campos permitidos.
- [ ] Agregar test que confirme que IDs exactos no entran al request.

## T011 - Implementar Multiselect En Workbench PDF

- [ ] Cambiar `Universidad` a `st.multiselect`.
- [ ] Cambiar `Curso` a `st.multiselect`.
- [ ] Cambiar `Tema` a `st.multiselect`.
- [ ] Mantener `Subtema` y `Dificultad` opcionales.
- [ ] Cargar opciones dependientes usando filtros multiples seleccionados.
- [ ] Mostrar conteo agregado de disponibilidad.
- [ ] No mostrar preguntas individuales del banco.
- [ ] Ejecutar tests de workbench actions.

## T012 - Tests De Navegacion De Revision

- [ ] Extraer helpers puros si hace falta para calcular indice siguiente.
- [ ] Agregar test de indice anterior desde posicion media.
- [ ] Agregar test de indice siguiente desde posicion media.
- [ ] Agregar test de primera pregunta no baja de cero.
- [ ] Agregar test de ultima pregunta no excede el largo.
- [ ] Agregar test de cambio de `import_id` resetea o acota indice.

## T013 - Implementar Navegacion Anterior/Siguiente

- [ ] Guardar indice actual por `import_id` en `st.session_state`.
- [ ] Mantener selectbox actual de pregunta.
- [ ] Agregar boton `Anterior`.
- [ ] Agregar boton `Siguiente`.
- [ ] Deshabilitar botones en extremos.
- [ ] Sincronizar selectbox con indice actual.
- [ ] Confirmar que guardar una revision no pierde el indice inesperadamente.

## T014 - Tests De Default De Dificultad

- [ ] Extraer helper puro para elegir dificultad inicial si hace falta.
- [ ] Agregar test donde dificultad valida existente se conserva.
- [ ] Agregar test donde dificultad vacia usa `intermedio`.
- [ ] Agregar test donde dificultad desconocida usa `intermedio`.
- [ ] Agregar test donde no existe `intermedio` y queda vacio.

## T015 - Implementar Default `intermedio`

- [ ] Detectar opcion `intermedio` en `taxonomy_options.difficulty_levels`.
- [ ] Usarla como default solo cuando el candidato no tenga dificultad valida.
- [ ] No mutar el candidato hasta guardar.
- [ ] Mantener warning para dificultad original fuera de taxonomia.
- [ ] Ejecutar tests de helper o revision.

## T016 - Comando Corto MVP De Revision

- [ ] Evaluar si Streamlit permite un comando corto limpio sin dependencia.
- [ ] Si es simple, agregar input/formulario de comando visible.
- [ ] Soportar `n` para siguiente.
- [ ] Soportar `p` para anterior.
- [ ] Soportar `a` para aprobar reutilizando validacion existente.
- [ ] Soportar `r` para rechazar reutilizando guardado existente.
- [ ] Soportar `f` para `needs_fix` reutilizando guardado existente.
- [ ] Soportar `g` para guardar `pending` reutilizando guardado existente.
- [ ] Si no queda limpio, documentar que hotkeys reales quedan fuera de alcance y
  cerrar MVP con botones.

## T017 - Seguridad Anti-Extraccion

- [ ] Confirmar que no hay selector por `bank_question_id`.
- [ ] Confirmar que no hay selector por IDs exactos en Workbench.
- [ ] Confirmar que filtros multiples no renderizan listado completo del banco.
- [ ] Confirmar que no hay exportacion masiva.
- [ ] Confirmar que request de UI no contiene `bank_question_id`.
- [ ] Confirmar que request de UI no contiene `bank_question_ids`.
- [ ] Confirmar que request de UI no contiene `question_ids`.
- [ ] Confirmar que request de UI no contiene `selected_questions`.

## T018 - Verificacion Manual End-To-End

- [ ] Ejecutar `streamlit run src/admilab/workbench/app.py`.
- [ ] Abrir vista `Revisar`.
- [ ] Seleccionar una importacion con varias preguntas.
- [ ] Probar botones `Anterior` y `Siguiente`.
- [ ] Confirmar default `intermedio` en candidato sin dificultad.
- [ ] Aprobar una pregunta sin `subtopic`.
- [ ] Sincronizar la importacion al banco.
- [ ] Confirmar que la pregunta sin `subtopic` queda activa.
- [ ] Abrir vista `Generar PDF`.
- [ ] Seleccionar multiples universidades, cursos o temas.
- [ ] Dejar al menos un filtro vacio y confirmar que significa todas.
- [ ] Generar PDF local.
- [ ] Abrir PDF y confirmar que no contiene rutas internas ni IDs de banco.

## T019 - Cierre De Feature

- [ ] Ejecutar tests relevantes.
- [ ] Revisar que no se aprobo automaticamente desde ZIP.
- [ ] Revisar que no se sincroniza automaticamente al banco.
- [ ] Revisar que PDFs usan solo preguntas `approved`.
- [ ] Revisar que `subtopic` opcional esta documentado en la implementacion.
- [ ] Revisar que no se agregaron dependencias pesadas.
- [ ] Revisar que no se implemento Telegram, creditos, pagos, B2B, LMS ni CRM.
- [ ] Preparar commits pequenos con formato
  `<type>(004c-workbench-review-ux/T0XX): ...`.

## T020 - Correcciones Post Prueba Manual De Navegacion

- [ ] Corregir `Anterior` y `Siguiente` para que avancen desde la pregunta
  actualmente seleccionada.
- [ ] Confirmar que seleccionar manualmente una pregunta alta no reinicia el
  indice a la segunda pregunta.
- [ ] Eliminar comando corto basado en input si no puede operar como hotkey real
  sin dependencia pesada.
- [ ] Mantener tests puros de helpers de navegacion.

## T021 - Nombre De ZIP E Import ID Desde Streamlit

- [ ] Guardar el ZIP subido con nombre original sanitizado.
- [ ] Evitar prefijos hash/UUID visibles cuando no hay colision.
- [ ] Usar el nombre del ZIP como `import_id` seguro para carpetas de importacion
  y candidatos.
- [ ] Agregar sufijo local cuando el nombre ya exista para no pisar datos.

## T022 - Validacion Y Aprobacion Masiva De Revision

- [ ] Agregar boton `Validar todas`.
- [ ] Mostrar solo preguntas con faltantes de curso, tema, subtema o clave.
- [ ] Agregar boton para aprobar preguntas no rechazadas.
- [ ] No cambiar preguntas `rejected`.
- [ ] No aprobar candidatas con errores bloqueantes del validador.
- [ ] Guardar resultados mediante `save_reviewed_candidates`.

## T023 - Pantalla De Banco Aprobado

- [ ] Agregar vista de Workbench para banco aprobado.
- [ ] Mostrar total de preguntas active/approved.
- [ ] Mostrar conteo por curso.
- [ ] Mostrar conteo por curso y tema.
- [ ] No listar preguntas individuales ni IDs internos.
