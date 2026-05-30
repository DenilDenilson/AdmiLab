# 004b-internal-streamlit-workbench - Tasks

## T001 - Preparacion

- [x] Confirmar que la rama de trabajo corresponde a
  `004b-internal-streamlit-workbench`.
- [x] Revisar contratos de `001-import-chatgpt-package`.
- [x] Revisar contratos de `002-human-review`.
- [x] Revisar contratos de `003-question-bank`.
- [x] Revisar contratos de `004-exam-pdf-generation`.
- [x] Confirmar que el alcance es una consola interna Streamlit.
- [x] Confirmar que no se implementara Telegram, creditos, pagos ni B2B.

## T002 - Estructura De Workbench

- [x] Crear paquete `src/admilab/workbench/`.
- [x] Crear entrada Streamlit `src/admilab/workbench/app.py`.
- [x] Agregar navegacion simple por vistas internas.
- [x] Agregar settings locales para `data_dir`, `taxonomy_path`, `db_path` y
  `reviewed_by`.
- [x] Usar defaults del proyecto: `data`, `taxonomy/uni.yaml` y
  `data/approved/question_bank.sqlite`.
- [x] Evitar dependencias nuevas si Streamlit ya existe.

## T003 - Helpers De Settings Y Paths

- [x] Implementar helper para normalizar settings locales.
- [x] Validar que `data_dir` sea una ruta local controlada.
- [x] Resolver `db_path` relativo al layout de `data/approved/` cuando aplique.
- [x] Evitar aceptar `import_id` o `generation_id` manual con separadores o `..`.
- [x] Agregar tests para settings por defecto y rutas invalidas.

## T004 - Vista Estado

- [x] Listar importaciones candidatas con `list_candidate_imports`.
- [x] Listar importaciones revisadas con `list_reviewed_imports`.
- [x] Calcular conteos de revision con `build_review_report` o loaders
  existentes.
- [x] Detectar existencia del banco SQLite.
- [x] Calcular preguntas activas con `count_bank_questions`.
- [x] Mostrar ultimas generaciones bajo `data/generated/` sin exponer banco.
- [x] Agregar tests de helpers de resumen con fixtures.

## T005 - Upload Seguro De ZIP

- [x] Crear helper `safe_upload_filename`.
- [x] Rechazar nombres vacios, extensiones no `.zip` y nombres ambiguos.
- [x] Guardar upload en ubicacion controlada bajo `data/imports/packages/`.
- [x] No extraer ZIP desde la UI.
- [x] No borrar artefactos existentes.
- [x] Agregar tests para nombres seguros y peligrosos.

## T006 - Vista Importar ZIP

- [x] Crear formulario Streamlit para subir ZIP.
- [x] Llamar a `import_chatgpt_package` con `data_dir` y `taxonomy_path`.
- [x] Mostrar `import_id`, `status` y summary del reporte.
- [x] Mostrar errores y warnings de paquete y preguntas.
- [x] Mostrar aviso de que toda pregunta importada queda `pending`.
- [x] Confirmar que la vista no escribe en `data/approved/`.
- [x] Agregar test de orquestacion con `import_chatgpt_package` monkeypatcheado.

## T007 - Integracion De Revision Existente

- [x] Decidir si se reutiliza `src/admilab/review/app.py` por componentes o si
  se replica solo el render usando helpers existentes.
- [x] Si hace falta, extraer helpers de UI de revision sin cambiar contratos de
  datos.
- [x] Mantener carga con `load_candidate_import`.
- [x] Mantener opciones con `load_taxonomy_options`.
- [x] Mantener validacion con `validate_review`.
- [x] Mantener reemplazo con `replace_candidate_image`.
- [x] Mantener persistencia con `save_reviewed_candidates`.
- [x] Confirmar que aprobar requiere accion explicita del revisor.

## T008 - Vista Revisar Preguntas

- [x] Agregar vista de revision dentro del workbench.
- [x] Seleccionar `import_id` desde candidatos existentes.
- [x] Mostrar resumen por estado.
- [x] Mostrar imagen completa vigente.
- [x] Mostrar metadata sugerida, flags, errores y warnings.
- [x] Permitir editar curso, tema, subtema, dificultad, respuesta correcta y
  notas.
- [x] Permitir reemplazar imagen con razon.
- [x] Permitir guardar `pending`, `approved`, `rejected` y `needs_fix`.
- [x] Confirmar que la vista no sincroniza automaticamente al banco.
- [x] Agregar o conservar tests existentes de validacion y persistencia.

## T009 - Vista Sincronizar Banco

- [x] Listar importaciones revisadas con `list_reviewed_imports`.
- [x] Cargar conteos con `load_reviewed_candidates_for_bank`.
- [x] Mostrar aprobadas y omitidas antes de sincronizar.
- [x] Requerir boton explicito para ejecutar sync.
- [x] Llamar a `sync_reviewed_import_to_bank`.
- [x] Mostrar `bank_import_id`, status, importadas, actualizadas, skipped,
  invalidas y deactivadas.
- [x] Mostrar errores y warnings del reporte.
- [x] Confirmar que `data/candidates/` y `data/reviewed/` no se modifican.
- [x] Agregar test de orquestacion con sync monkeypatcheado.

## T010 - Opciones Y Conteos Para PDF

- [x] Cargar opciones de filtros con `get_bank_filter_options`.
- [x] Calcular disponibilidad con `count_bank_questions`.
- [x] Actualizar opciones dependientes cuando cambien filtros.
- [x] Mostrar error claro si el banco no existe.
- [x] No listar preguntas individuales del banco.
- [x] No mostrar `bank_question_id` en la UI.
- [x] Agregar tests de construccion de filtros.

## T011 - Formulario De Generacion PDF

- [x] Crear formulario para universidad, curso, tema, subtema y dificultad.
- [x] Agregar filtros opcionales de fuente, anio, periodo y disponibilidad de
  clave.
- [x] Agregar `question_count` con limite del generador.
- [x] Agregar `include_answer_key`, `alias`, `watermark_text` y `random_seed`.
- [x] Construir request sin campos de IDs exactos.
- [x] Validar request con `validate_exam_generation_request` cuando sea util.
- [x] Agregar tests para request valido e intento con campos prohibidos.

## T012 - Vista Generar PDF

- [x] Llamar a `generate_exam_pdf` con `db_path` y `data/generated/`.
- [x] Mostrar `generation_id`, status, disponibles y seleccionadas.
- [x] Mostrar errores y warnings.
- [x] Ofrecer acceso al PDF solo cuando el reporte sea `success`.
- [x] No tratar una generacion fallida como descargable.
- [x] Confirmar que la UI no permite seleccionar por IDs exactos.
- [x] Agregar test de orquestacion con generador monkeypatcheado.

## T013 - Seguridad Anti-Extraccion

- [x] Confirmar que no existe selector por `bank_question_id`.
- [x] Confirmar que no se aceptan `bank_question_ids`, `question_ids` ni
  `selected_questions` en requests construidos por UI.
- [x] Confirmar que no se renderiza listado completo del banco.
- [x] Confirmar que no hay boton de exportar banco.
- [x] Confirmar que el PDF generado no muestra rutas internas ni IDs internos.
- [x] Agregar tests para helpers que eliminan o rechazan campos prohibidos.

## T014 - Manejo De Errores Y Reportes

- [x] Crear helpers para renderizar errores y warnings de imports, review, bank
  y exams.
- [x] Mostrar summaries antes de JSON completo.
- [x] Permitir expandir reportes JSON internos para operadores.
- [x] Evitar excepciones no manejadas de Streamlit ante archivos faltantes.
- [x] No reintentar automaticamente acciones que escriben datos.
- [x] Agregar tests de render/helpers serializables donde aplique.

## T015 - Verificacion Manual End-To-End

- [ ] Ejecutar `streamlit run src/admilab/workbench/app.py`.
- [ ] Importar un ZIP fixture valido.
- [ ] Confirmar candidatos `pending`.
- [ ] Aprobar manualmente una pregunta desde la vista de revision.
- [ ] Sincronizar la importacion revisada al banco.
- [ ] Confirmar conteo de preguntas activas.
- [ ] Generar PDF con filtros simples.
- [ ] Abrir PDF y confirmar que no contiene rutas internas ni IDs de banco.
- [ ] Confirmar que `manifest.json` queda bajo `data/generated/<generation_id>/`.

## T016 - Cierre De Feature

- [x] Revisar que la UI solo orquesta funciones existentes.
- [x] Revisar que no se haya aprobado automaticamente desde ZIP.
- [x] Revisar que no se haya sincronizado automaticamente al banco.
- [x] Revisar que no se usen preguntas no aprobadas para PDFs.
- [x] Revisar que se preserve el layout de `data/`.
- [x] Revisar que no haya borrado de datos.
- [x] Revisar que no se haya implementado Telegram, creditos, pagos ni B2B.
- [x] Ejecutar tests relevantes.
- [x] Preparar commits pequenos con formato
  `<type>(004b-internal-streamlit-workbench/T0XX): ...`.
