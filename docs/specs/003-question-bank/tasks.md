# 003-question-bank - Tasks

## T001 - Preparacion

- [ ] Confirmar que la rama de trabajo corresponde a `003-question-bank`.
- [ ] Confirmar que el alcance se limita a banco SQLite aprobado.
- [ ] Revisar contratos de `001-import-chatgpt-package`.
- [ ] Revisar contratos de `002-human-review`.
- [ ] Crear paquete Python `src/admilab/bank/` si aun no existe.
- [ ] Confirmar que no se requiere dependencia externa para SQLite.

## T002 - Modelos Y Reportes

- [ ] Definir estructura para pregunta de banco.
- [ ] Definir estructura para filtros de banco.
- [ ] Definir estructura para resultado por pregunta.
- [ ] Definir estructura para reporte de importacion del banco.
- [ ] Definir estados de resultado: `imported`, `updated`, `skipped`,
  `invalid`, `deactivated`.
- [ ] Agregar tests de serializacion a JSON.

## T003 - Carga De Revisiones

- [ ] Listar importaciones disponibles desde `data/reviewed/`.
- [ ] Cargar `data/reviewed/<import_id>/reviewed_candidates.json`.
- [ ] Reportar error si falta el archivo de revision.
- [ ] Reportar error si el JSON no es valido.
- [ ] Validar que el contenido sea una lista.
- [ ] Separar registros `approved` de estados no aprobados.
- [ ] Agregar tests para revision existente, revision ausente y JSON invalido.

## T004 - Schema SQLite

- [ ] Crear inicializador de `data/approved/question_bank.sqlite`.
- [ ] Crear tabla `questions`.
- [ ] Crear tabla `bank_imports`.
- [ ] Crear indices para filtros principales.
- [ ] Agregar restricciones para `review_status`, `bank_status` y
  `has_correct_answer`.
- [ ] Asegurar que el schema pueda inicializarse mas de una vez.
- [ ] Agregar tests de creacion de schema.

## T005 - Validacion De Preguntas Aprobadas

- [ ] Validar que solo `review_status: approved` sea importable.
- [ ] Marcar `pending`, `rejected` y `needs_fix` como `skipped`.
- [ ] Validar presencia de `candidate_id`, `import_id`, `external_id` y
  `university`.
- [ ] Validar presencia de `reviewed_at` y `reviewed_by`.
- [ ] Validar `course`, `topic` y `subtopic` contra `taxonomy/uni.yaml`.
- [ ] Validar `difficulty` contra `difficulty_levels`.
- [ ] Preservar `license_status` sin asumir autorizacion comercial.
- [ ] Evitar que `license_status: restricted` quede activo sin decision futura.
- [ ] Agregar tests para aprobada valida, aprobada incompleta y estado omitido.

## T006 - Almacenamiento De Imagenes Aprobadas

- [ ] Resolver imagen vigente desde `current_image_path`, `image_path` u
  `original_image_path`.
- [ ] Validar que la imagen exista.
- [ ] Validar que la imagen pueda abrirse con Pillow.
- [ ] Calcular SHA-256 de la imagen vigente.
- [ ] Copiar la imagen a `data/approved/images/` con nombre seguro.
- [ ] Conservar paths de imagen original y vigente de revision.
- [ ] No eliminar ni modificar imagenes en `data/candidates/` o
  `data/reviewed/`.
- [ ] Agregar tests para imagen valida, faltante y corrupta.

## T007 - Importacion Inicial Al Banco

- [ ] Implementar orquestador para sincronizar un `import_id` revisado.
- [ ] Crear `bank_question_id` estable desde `import_id` y `candidate_id`.
- [ ] Insertar preguntas aprobadas validas en SQLite.
- [ ] Guardar `correct_answer` y derivar `has_correct_answer`.
- [ ] Guardar metadata de fuente, licencia, revision y timestamps.
- [ ] Registrar preguntas importadas en el reporte.
- [ ] Agregar test de importacion inicial con dos preguntas aprobadas.

## T008 - Actualizacion E Idempotencia

- [ ] Reejecutar sync sin duplicar preguntas.
- [ ] Actualizar campos cuando una pregunta aprobada cambia en la revision.
- [ ] Preservar `created_at` en updates.
- [ ] Actualizar `updated_at` y `synced_at` en updates.
- [ ] Marcar como `inactive` preguntas previamente activas que ya no esten
  aprobadas en el mismo `import_id`.
- [ ] No borrar filas automaticamente.
- [ ] Agregar tests de upsert idempotente y desactivacion.

## T009 - Consultas Y Filtros

- [ ] Implementar consulta de preguntas activas del banco.
- [ ] Filtrar por universidad.
- [ ] Filtrar por curso, tema y subtema.
- [ ] Filtrar por dificultad.
- [ ] Filtrar por fuente.
- [ ] Filtrar por anio y periodo.
- [ ] Filtrar por disponibilidad de respuesta correcta.
- [ ] Aplicar por defecto `bank_status: active` y `review_status: approved`.
- [ ] Agregar tests para combinaciones representativas de filtros.

## T010 - Conteos Y Opciones

- [ ] Implementar conteo de preguntas activas por filtros.
- [ ] Implementar opciones disponibles para universidad, curso, tema, subtema y
  dificultad desde el banco activo.
- [ ] Asegurar que preguntas inactivas no afecten conteos.
- [ ] Asegurar que preguntas sin respuesta puedan contarse por separado.
- [ ] Agregar tests de conteos y opciones.

## T011 - Reporte De Importacion Del Banco

- [ ] Escribir `data/approved/imports/<bank_import_id>.json`.
- [ ] Registrar `started_at`, `finished_at`, `status`, `db_path` y
  `reviewed_candidates_path`.
- [ ] Registrar conteos de vistas, importadas, actualizadas, omitidas,
  invalidas y desactivadas.
- [ ] Registrar errores y warnings por pregunta.
- [ ] Registrar fila en tabla `bank_imports`.
- [ ] Agregar tests de layout y conteos del reporte.

## T012 - CLI Local

- [ ] Agregar comando local minimo para sincronizar un `import_id`.
- [ ] Imprimir resumen de importacion del banco.
- [ ] Devolver codigo de salida distinto de cero ante errores de carga o schema.
- [ ] No iniciar Streamlit ni servidores.
- [ ] Documentar el comando cuando exista implementacion real.

## T013 - Pruebas De Integracion

- [ ] Sincronizar una revision con preguntas aprobadas y no aprobadas.
- [ ] Verificar que solo las aprobadas queden activas.
- [ ] Sincronizar dos veces y verificar que no haya duplicados.
- [ ] Cambiar una pregunta aprobada a `rejected` y verificar desactivacion.
- [ ] Consultar por filtros requeridos.
- [ ] Verificar que `correct_answer: null` derive `has_correct_answer: false`.
- [ ] Verificar que metadata legal y fuente se conserve.
- [ ] Verificar que no se modifique `data/candidates/`.
- [ ] Verificar que no se modifique `data/reviewed/`.

## T014 - Cierre De La Feature

- [ ] Revisar que no se haya implementado generacion PDF.
- [ ] Revisar que no se haya implementado Telegram, creditos, pagos ni B2B.
- [ ] Revisar que no se haya creado selector para estudiantes.
- [ ] Revisar que no se exponga el banco completo a usuarios finales.
- [ ] Ejecutar tests relevantes.
- [ ] Actualizar documentacion si la estructura real difiere del plan.
- [ ] Preparar commits pequenos usando el formato `003-question-bank/T00*`.
