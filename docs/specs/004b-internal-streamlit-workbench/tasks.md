# 004b-internal-streamlit-workbench - Tasks

## T001 - Preparacion

- [ ] Confirmar que la rama de trabajo corresponde a
  `004b-internal-streamlit-workbench`.
- [ ] Revisar contratos de `001-import-chatgpt-package`.
- [ ] Revisar contratos de `002-human-review`.
- [ ] Revisar contratos de `003-question-bank`.
- [ ] Revisar contratos de `004-exam-pdf-generation`.
- [ ] Confirmar que el alcance es una consola interna Streamlit.
- [ ] Confirmar que no se implementara Telegram, creditos, pagos ni B2B.

## T002 - Estructura De Workbench

- [ ] Crear paquete `src/admilab/workbench/`.
- [ ] Crear entrada Streamlit `src/admilab/workbench/app.py`.
- [ ] Agregar navegacion simple por vistas internas.
- [ ] Agregar settings locales para `data_dir`, `taxonomy_path`, `db_path` y
  `reviewed_by`.
- [ ] Usar defaults del proyecto: `data`, `taxonomy/uni.yaml` y
  `data/approved/question_bank.sqlite`.
- [ ] Evitar dependencias nuevas si Streamlit ya existe.

## T003 - Helpers De Settings Y Paths

- [ ] Implementar helper para normalizar settings locales.
- [ ] Validar que `data_dir` sea una ruta local controlada.
- [ ] Resolver `db_path` relativo al layout de `data/approved/` cuando aplique.
- [ ] Evitar aceptar `import_id` o `generation_id` manual con separadores o `..`.
- [ ] Agregar tests para settings por defecto y rutas invalidas.

## T004 - Vista Estado

- [ ] Listar importaciones candidatas con `list_candidate_imports`.
- [ ] Listar importaciones revisadas con `list_reviewed_imports`.
- [ ] Calcular conteos de revision con `build_review_report` o loaders
  existentes.
- [ ] Detectar existencia del banco SQLite.
- [ ] Calcular preguntas activas con `count_bank_questions`.
- [ ] Mostrar ultimas generaciones bajo `data/generated/` sin exponer banco.
- [ ] Agregar tests de helpers de resumen con fixtures.

## T005 - Upload Seguro De ZIP

- [ ] Crear helper `safe_upload_filename`.
- [ ] Rechazar nombres vacios, extensiones no `.zip` y nombres ambiguos.
- [ ] Guardar upload en ubicacion controlada bajo `data/imports/packages/`.
- [ ] No extraer ZIP desde la UI.
- [ ] No borrar artefactos existentes.
- [ ] Agregar tests para nombres seguros y peligrosos.

## T006 - Vista Importar ZIP

- [ ] Crear formulario Streamlit para subir ZIP.
- [ ] Llamar a `import_chatgpt_package` con `data_dir` y `taxonomy_path`.
- [ ] Mostrar `import_id`, `status` y summary del reporte.
- [ ] Mostrar errores y warnings de paquete y preguntas.
- [ ] Mostrar aviso de que toda pregunta importada queda `pending`.
- [ ] Confirmar que la vista no escribe en `data/approved/`.
- [ ] Agregar test de orquestacion con `import_chatgpt_package` monkeypatcheado.

## T007 - Integracion De Revision Existente

- [ ] Decidir si se reutiliza `src/admilab/review/app.py` por componentes o si
  se replica solo el render usando helpers existentes.
- [ ] Si hace falta, extraer helpers de UI de revision sin cambiar contratos de
  datos.
- [ ] Mantener carga con `load_candidate_import`.
- [ ] Mantener opciones con `load_taxonomy_options`.
- [ ] Mantener validacion con `validate_review`.
- [ ] Mantener reemplazo con `replace_candidate_image`.
- [ ] Mantener persistencia con `save_reviewed_candidates`.
- [ ] Confirmar que aprobar requiere accion explicita del revisor.

## T008 - Vista Revisar Preguntas

- [ ] Agregar vista de revision dentro del workbench.
- [ ] Seleccionar `import_id` desde candidatos existentes.
- [ ] Mostrar resumen por estado.
- [ ] Mostrar imagen completa vigente.
- [ ] Mostrar metadata sugerida, flags, errores y warnings.
- [ ] Permitir editar curso, tema, subtema, dificultad, respuesta correcta y
  notas.
- [ ] Permitir reemplazar imagen con razon.
- [ ] Permitir guardar `pending`, `approved`, `rejected` y `needs_fix`.
- [ ] Confirmar que la vista no sincroniza automaticamente al banco.
- [ ] Agregar o conservar tests existentes de validacion y persistencia.

## T009 - Vista Sincronizar Banco

- [ ] Listar importaciones revisadas con `list_reviewed_imports`.
- [ ] Cargar conteos con `load_reviewed_candidates_for_bank`.
- [ ] Mostrar aprobadas y omitidas antes de sincronizar.
- [ ] Requerir boton explicito para ejecutar sync.
- [ ] Llamar a `sync_reviewed_import_to_bank`.
- [ ] Mostrar `bank_import_id`, status, importadas, actualizadas, skipped,
  invalidas y deactivadas.
- [ ] Mostrar errores y warnings del reporte.
- [ ] Confirmar que `data/candidates/` y `data/reviewed/` no se modifican.
- [ ] Agregar test de orquestacion con sync monkeypatcheado.

## T010 - Opciones Y Conteos Para PDF

- [ ] Cargar opciones de filtros con `get_bank_filter_options`.
- [ ] Calcular disponibilidad con `count_bank_questions`.
- [ ] Actualizar opciones dependientes cuando cambien filtros.
- [ ] Mostrar error claro si el banco no existe.
- [ ] No listar preguntas individuales del banco.
- [ ] No mostrar `bank_question_id` en la UI.
- [ ] Agregar tests de construccion de filtros.

## T011 - Formulario De Generacion PDF

- [ ] Crear formulario para universidad, curso, tema, subtema y dificultad.
- [ ] Agregar filtros opcionales de fuente, anio, periodo y disponibilidad de
  clave.
- [ ] Agregar `question_count` con limite del generador.
- [ ] Agregar `include_answer_key`, `alias`, `watermark_text` y `random_seed`.
- [ ] Construir request sin campos de IDs exactos.
- [ ] Validar request con `validate_exam_generation_request` cuando sea util.
- [ ] Agregar tests para request valido e intento con campos prohibidos.

## T012 - Vista Generar PDF

- [ ] Llamar a `generate_exam_pdf` con `db_path` y `data/generated/`.
- [ ] Mostrar `generation_id`, status, disponibles y seleccionadas.
- [ ] Mostrar errores y warnings.
- [ ] Ofrecer acceso al PDF solo cuando el reporte sea `success`.
- [ ] No tratar una generacion fallida como descargable.
- [ ] Confirmar que la UI no permite seleccionar por IDs exactos.
- [ ] Agregar test de orquestacion con generador monkeypatcheado.

## T013 - Seguridad Anti-Extraccion

- [ ] Confirmar que no existe selector por `bank_question_id`.
- [ ] Confirmar que no se aceptan `bank_question_ids`, `question_ids` ni
  `selected_questions` en requests construidos por UI.
- [ ] Confirmar que no se renderiza listado completo del banco.
- [ ] Confirmar que no hay boton de exportar banco.
- [ ] Confirmar que el PDF generado no muestra rutas internas ni IDs internos.
- [ ] Agregar tests para helpers que eliminan o rechazan campos prohibidos.

## T014 - Manejo De Errores Y Reportes

- [ ] Crear helpers para renderizar errores y warnings de imports, review, bank
  y exams.
- [ ] Mostrar summaries antes de JSON completo.
- [ ] Permitir expandir reportes JSON internos para operadores.
- [ ] Evitar excepciones no manejadas de Streamlit ante archivos faltantes.
- [ ] No reintentar automaticamente acciones que escriben datos.
- [ ] Agregar tests de render/helpers serializables donde aplique.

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

- [ ] Revisar que la UI solo orquesta funciones existentes.
- [ ] Revisar que no se haya aprobado automaticamente desde ZIP.
- [ ] Revisar que no se haya sincronizado automaticamente al banco.
- [ ] Revisar que no se usen preguntas no aprobadas para PDFs.
- [ ] Revisar que se preserve el layout de `data/`.
- [ ] Revisar que no haya borrado de datos.
- [ ] Revisar que no se haya implementado Telegram, creditos, pagos ni B2B.
- [ ] Ejecutar tests relevantes.
- [ ] Preparar commits pequenos con formato
  `<type>(004b-internal-streamlit-workbench/T0XX): ...`.
