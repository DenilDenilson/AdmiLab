# 002-human-review - Tasks

## T001 - Preparacion

- [ ] Confirmar que la rama de trabajo corresponde a `spec/002-human-review`.
- [ ] Confirmar que el alcance se limita a revision humana interna.
- [ ] Revisar contratos existentes de `001-import-chatgpt-package`.
- [ ] Crear paquete Python `src/admilab/review/` si aun no existe.
- [ ] Confirmar que Streamlit esta disponible o agregar dependencia justificada.

## T002 - Modelos De Revision

- [ ] Definir estructura para `ReviewedCandidate`.
- [ ] Definir estructura para eventos de `image_replacements`.
- [ ] Definir estructura para `ReviewReport`.
- [ ] Definir estados validos: `pending`, `approved`, `rejected`, `needs_fix`.
- [ ] Definir errores y warnings de revision.
- [ ] Agregar tests de serializacion a JSON.

## T003 - Carga De Candidatos

- [ ] Listar importaciones disponibles desde `data/candidates/`.
- [ ] Detectar importaciones que tengan `candidates.json`.
- [ ] Cargar `data/candidates/<import_id>/candidates.json`.
- [ ] Validar que el JSON sea una lista de candidatos.
- [ ] Validar presencia de `candidate_id`, `import_id`, `external_id` e
  `image_path`.
- [ ] Reportar candidatos con imagen original faltante.
- [ ] Agregar tests para importacion existente, importacion vacia y JSON invalido.

## T004 - Carga De Revisiones Existentes

- [ ] Cargar `data/reviewed/<import_id>/reviewed_candidates.json` si existe.
- [ ] Crear revision base desde candidatos cuando no exista revision previa.
- [ ] Combinar candidatos importados con revisiones existentes por `candidate_id`.
- [ ] Preservar campos originales del candidato importado.
- [ ] Preservar campos desconocidos de revisiones existentes.
- [ ] Agregar tests de merge sin perder datos.

## T005 - Opciones De Taxonomia

- [ ] Cargar `taxonomy/uni.yaml`.
- [ ] Extraer cursos disponibles desde `courses`.
- [ ] Extraer temas dependientes del curso elegido.
- [ ] Extraer subtemas dependientes del tema elegido.
- [ ] Extraer dificultades desde `difficulty_levels`.
- [ ] Manejar taxonomia ausente sin inventar valores.
- [ ] Agregar tests para opciones validas y taxonomia ausente.

## T006 - Validaciones De Revision

- [ ] Validar que `review_status` sea permitido.
- [ ] Validar `course`, `topic` y `subtopic` contra la taxonomia.
- [ ] Validar `difficulty` contra `difficulty_levels`.
- [ ] Validar formato de `correct_answer` cuando exista.
- [ ] Permitir `correct_answer: null` dejando visible la ausencia de clave.
- [ ] Validar que la imagen vigente exista.
- [ ] Validar que la imagen vigente pueda abrirse con Pillow.
- [ ] Impedir `approved` si faltan campos obligatorios.
- [ ] Permitir `rejected` con campos incompletos.
- [ ] Permitir `needs_fix` con campos incompletos.
- [ ] Agregar tests para aprobacion valida e invalida.

## T007 - Persistencia

- [ ] Crear `data/reviewed/<import_id>/` cuando se guarde una revision.
- [ ] Escribir `reviewed_candidates.json` con formato estable.
- [ ] Escribir `review_report.json` con conteos por estado.
- [ ] Actualizar `updated_at` al guardar cambios.
- [ ] Actualizar `reviewed_at` cuando el estado sea `approved`, `rejected` o
  `needs_fix`.
- [ ] Registrar `reviewed_by` desde configuracion o entrada local.
- [ ] Confirmar que no se escriba nada en `data/approved/`.
- [ ] Agregar tests de layout de salida.

## T008 - Reemplazo De Imagen

- [ ] Permitir seleccionar o subir una imagen de reemplazo desde Streamlit.
- [ ] Validar que el archivo sea una imagen legible con Pillow.
- [ ] Calcular SHA-256 de la imagen nueva.
- [ ] Copiar la imagen a `data/reviewed/<import_id>/images/`.
- [ ] Registrar `original_image_path`, `previous_image_path`, `new_image_path` y
  `replacement_reason`.
- [ ] Actualizar `current_image_path` y `current_image_sha256`.
- [ ] No eliminar la imagen original importada.
- [ ] Rechazar reemplazos con imagen invalida.
- [ ] Agregar tests para reemplazo valido e invalido.

## T009 - Interfaz Streamlit

- [ ] Crear app interna de Streamlit para revision.
- [ ] Agregar selector de `import_id`.
- [ ] Mostrar resumen de avance de revision.
- [ ] Agregar selector/lista de preguntas por `candidate_id`, `external_id` y
  numero.
- [ ] Mostrar imagen completa vigente.
- [ ] Mostrar metadata sugerida, flags, errores y warnings.
- [ ] Agregar formulario para curso, tema, subtema, dificultad, respuesta correcta
  y notas.
- [ ] Usar selects dependientes basados en taxonomia.
- [ ] Agregar acciones: guardar, aprobar, rechazar, marcar `needs_fix`.
- [ ] Mostrar errores de validacion antes de persistir.

## T010 - Reporte De Revision

- [ ] Calcular total de preguntas.
- [ ] Calcular conteos `pending`, `approved`, `rejected` y `needs_fix`.
- [ ] Calcular cantidad de preguntas con imagen reemplazada.
- [ ] Calcular estado global `not_started`, `in_progress` o `completed`.
- [ ] Escribir `review_report.json` despues de cada guardado.
- [ ] Agregar tests de conteos.

## T011 - Pruebas De Integracion

- [ ] Revisar un candidato y dejarlo `approved`.
- [ ] Intentar aprobar un candidato con clasificacion fuera de taxonomia.
- [ ] Marcar un candidato como `rejected`.
- [ ] Marcar un candidato como `needs_fix`.
- [ ] Reemplazar imagen de un candidato y verificar trazabilidad.
- [ ] Recargar la revision y confirmar que los cambios persisten.
- [ ] Verificar que `data/candidates/` no se corrompa.
- [ ] Verificar que `data/approved/` no se cree ni se modifique.

## T012 - Verificacion Manual

- [ ] Ejecutar la app Streamlit localmente.
- [ ] Abrir una importacion de prueba.
- [ ] Confirmar que la imagen se ve completa.
- [ ] Confirmar que las opciones de taxonomia dependen del curso seleccionado.
- [ ] Guardar una pregunta `approved`.
- [ ] Guardar una pregunta `needs_fix`.
- [ ] Guardar una pregunta `rejected`.
- [ ] Reemplazar una imagen y confirmar que aparece la nueva imagen.
- [ ] Revisar `reviewed_candidates.json` y `review_report.json`.

## T013 - Cierre De La Feature

- [ ] Revisar que no se haya implementado banco SQLite aprobado.
- [ ] Revisar que no se haya escrito en `data/approved/`.
- [ ] Revisar que no se haya implementado generacion PDF.
- [ ] Revisar que no se haya implementado Telegram, creditos, pagos ni B2B.
- [ ] Ejecutar tests relevantes.
- [ ] Actualizar documentacion si la estructura real difiere del plan.
- [ ] Preparar commit pequeno y enfocado en una task completada de
  `002-human-review`.
