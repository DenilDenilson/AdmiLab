# 004-exam-pdf-generation - Tasks

## T001 - Preparacion

- [ ] Confirmar que la rama de trabajo corresponde a `004-exam-pdf-generation`.
- [ ] Confirmar que la spec 003 esta implementada y existe banco SQLite.
- [ ] Confirmar que el alcance se limita a generacion local de PDF.
- [ ] Revisar consultas disponibles en `src/admilab/bank/`.
- [ ] Crear paquete Python `src/admilab/exams/` si aun no existe.
- [ ] Confirmar que PyMuPDF esta disponible o documentar dependencia faltante.

## T002 - Modelos De Generacion

- [ ] Definir estructura para solicitud de generacion.
- [ ] Definir estructura para filtros de simulacro.
- [ ] Definir estructura para pregunta seleccionada.
- [ ] Definir estructura para reporte de generacion.
- [ ] Definir estructura para manifest interno.
- [ ] Agregar serializacion a JSON.
- [ ] Agregar tests de modelos y serializacion.

## T003 - Validacion De Solicitud

- [ ] Validar que `university` exista.
- [ ] Validar que `question_count` sea mayor que cero.
- [ ] Definir y validar `max_questions_per_exam`.
- [ ] Normalizar strings vacios a `None`.
- [ ] Validar `include_answer_key`.
- [ ] Sanear `alias` y `watermark_text`.
- [ ] Rechazar selectores por IDs exactos como entrada publica.
- [ ] Agregar tests para solicitud valida e invalida.

## T004 - Consulta Del Banco Para Simulacros

- [ ] Reutilizar consultas de `src/admilab/bank/` cuando sea posible.
- [ ] Aplicar filtros por universidad, curso, tema, subtema y dificultad.
- [ ] Aplicar filtros por fuente, anio, periodo y disponibilidad de respuesta.
- [ ] Aplicar siempre `review_status: approved`.
- [ ] Aplicar siempre `bank_status: active`.
- [ ] Excluir `license_status: restricted`.
- [ ] Agregar tests para que no entren preguntas inactivas o restringidas.

## T005 - Seleccion De Preguntas

- [ ] Implementar seleccion sin duplicados.
- [ ] Usar `random_seed` para reproducibilidad cuando exista.
- [ ] Usar aleatoriedad local cuando no exista seed.
- [ ] Fallar si la disponibilidad es menor que `question_count`.
- [ ] Preservar orden seleccionado para PDF y manifest.
- [ ] No permitir seleccionar por `bank_question_id` desde la solicitud publica.
- [ ] Agregar tests de seed, duplicados e insuficiencia de preguntas.

## T006 - Validacion De Imagenes Seleccionadas

- [ ] Resolver `bank_image_path` de cada pregunta seleccionada.
- [ ] Validar que cada imagen exista.
- [ ] Validar que cada imagen pueda abrirse con Pillow.
- [ ] Reportar error claro si una imagen falta o esta corrupta.
- [ ] Evitar crear PDF parcial si una imagen seleccionada no es valida.
- [ ] Agregar tests para imagen valida, faltante y corrupta.

## T007 - Identidad Y Carpeta De Salida

- [ ] Generar `generation_id` unico.
- [ ] Crear carpeta `data/generated/<generation_id>/`.
- [ ] Definir paths para `exam.pdf` y `manifest.json`.
- [ ] Evitar sobrescribir una generacion existente.
- [ ] Agregar tests para layout de salida.

## T008 - Constructor PDF Base

- [ ] Crear PDF A4 vertical con PyMuPDF.
- [ ] Agregar portada simple.
- [ ] Agregar `generation_id`.
- [ ] Agregar fecha de generacion.
- [ ] Agregar filtros principales.
- [ ] Agregar alias o watermark cuando aplique.
- [ ] Verificar que el PDF se pueda abrir tras generarse.
- [ ] Agregar tests de PDF minimo.

## T009 - Render De Preguntas

- [ ] Insertar preguntas como imagenes completas.
- [ ] Numerar preguntas localmente desde 1.
- [ ] Escalar imagenes sin deformarlas.
- [ ] Evitar recortes.
- [ ] Agregar salto de pagina cuando una imagen no entre.
- [ ] No mostrar rutas internas ni IDs de banco en el PDF.
- [ ] Agregar tests con imagenes de distintos tamanos.

## T010 - Clave De Respuestas

- [ ] Agregar seccion final de respuestas cuando `include_answer_key` sea true.
- [ ] Omitir seccion de respuestas cuando `include_answer_key` sea false.
- [ ] Mostrar `sin clave` cuando `correct_answer` sea null.
- [ ] Usar numeracion local del simulacro.
- [ ] No mostrar IDs internos en la clave.
- [ ] Agregar tests con y sin clave de respuestas.

## T011 - Manifest Interno

- [ ] Escribir `data/generated/<generation_id>/manifest.json`.
- [ ] Registrar solicitud normalizada.
- [ ] Registrar filtros usados.
- [ ] Registrar seed usado.
- [ ] Registrar preguntas seleccionadas con IDs internos.
- [ ] Registrar paths de salida.
- [ ] Registrar warnings, errores y status.
- [ ] Agregar tests de contenido del manifest.

## T012 - Orquestador De Generacion

- [ ] Implementar funcion principal para generar simulacro.
- [ ] Integrar validacion, consulta, seleccion, imagenes, PDF y manifest.
- [ ] Devolver reporte de generacion.
- [ ] Garantizar que el banco SQLite no se modifique.
- [ ] Evitar dejar PDF parcial ante errores de validacion previos.
- [ ] Agregar tests de flujo exitoso y flujo fallido.

## T013 - CLI Local

- [ ] Agregar comando local minimo para generar un PDF.
- [ ] Recibir filtros principales desde argumentos.
- [ ] Recibir cantidad desde argumento `--count`.
- [ ] Permitir `--include-answer-key`.
- [ ] Permitir `--alias`.
- [ ] Permitir `--seed` para pruebas internas.
- [ ] Imprimir resumen corto con path del PDF.
- [ ] Devolver codigo distinto de cero ante error.
- [ ] Documentar comando cuando exista implementacion real.

## T014 - Pruebas De Integracion

- [ ] Crear banco SQLite temporal con preguntas aprobadas y activas.
- [ ] Crear imagenes temporales validas.
- [ ] Generar PDF con filtros simples.
- [ ] Verificar que el PDF existe y tiene paginas.
- [ ] Verificar que el manifest existe y coincide con la seleccion.
- [ ] Verificar que preguntas inactivas no aparecen.
- [ ] Verificar que preguntas restringidas no aparecen.
- [ ] Verificar error por disponibilidad insuficiente.
- [ ] Verificar que el banco SQLite no cambia durante la generacion.

## T015 - Revision Anti-Extraccion

- [ ] Confirmar que no se aceptan IDs exactos como selector publico.
- [ ] Confirmar que el PDF no muestra `bank_question_id`.
- [ ] Confirmar que el PDF no muestra rutas internas.
- [ ] Confirmar que existe limite local de preguntas por simulacro.
- [ ] Confirmar que cada generacion queda registrada en manifest.
- [ ] Confirmar que el PDF incluye `generation_id`.

## T016 - Cierre De La Feature

- [ ] Revisar que no se haya implementado Telegram.
- [ ] Revisar que no se hayan implementado creditos ni pagos.
- [ ] Revisar que no se haya implementado B2B.
- [ ] Revisar que no se haya creado frontend complejo ni LMS.
- [ ] Ejecutar tests relevantes.
- [ ] Actualizar documentacion si la estructura real difiere del plan.
- [ ] Preparar commits pequenos usando el formato `004-exam-pdf-generation/T00*`.
