# 004e-improvement-pdf - Tasks

## T001 - Preparacion

- [ ] Confirmar rama `004e-improvement-pdf`.
- [ ] Leer `AGENTS.md`.
- [ ] Leer `docs/specs/004-exam-pdf-generation/spec.md`.
- [ ] Leer `docs/specs/004d-dynamic-exam-pdf-selection/spec.md`.
- [ ] Revisar generador actual en `src/admilab/exams`.
- [ ] Revisar estructura actual de `data/generated/`.
- [ ] Confirmar que esta spec no implementa Telegram, pagos, creditos, landing
  page real, marca de agua, soluciones ni anti-extraccion fuerte.

## T002 - Tests De Nombres De Archivo

- [ ] Agregar test para nombre publico del PDF principal.
- [ ] Agregar test para nombre publico del PDF de clave.
- [ ] Agregar test que incluye fecha `YYYY-MM-DD`.
- [ ] Agregar test que incluye sufijo corto del `generation_id`.
- [ ] Agregar test que normaliza tildes, espacios y caracteres inseguros.
- [ ] Agregar test que no incluye rutas ni IDs internos de banco.

## T003 - Implementar Nombres Publicos De Archivo

- [ ] Crear helper de nombres de archivo.
- [ ] Generar nombre principal tipo
  `AdmiLab_UNI_Matematica_2026-06-06_8836cd.pdf`.
- [ ] Generar nombre de clave tipo
  `AdmiLab_UNI_Matematica_Clave_2026-06-06_8836cd.pdf`.
- [ ] Usar universidad y examen en formato humano seguro.
- [ ] Escribir ambos nombres en manifest.
- [ ] Ejecutar tests de nombres de archivo.

## T004 - Tests De Contenido Editable

- [ ] Agregar test que carga `content/pdf_cover_message.md`.
- [ ] Agregar test con fallback cuando el mensaje de portada no existe.
- [ ] Agregar test con warning cuando el mensaje esta vacio.
- [ ] Agregar test que carga `content/pdf_motivational_phrases.yaml`.
- [ ] Agregar test que ignora frases invalidas o vacias.
- [ ] Agregar test que selecciona frase reproducible con `generation_id`.
- [ ] Agregar test que genera sin frase cuando no hay frases validas.

## T005 - Crear Contenido Editable

- [ ] Crear `content/pdf_cover_message.md`.
- [ ] Crear `content/pdf_motivational_phrases.yaml`.
- [ ] Definir mensaje inicial sobrio para portada.
- [ ] Definir bloque inicial de novedades o comunicacion.
- [ ] Definir frases motivacionales cortas sin prometer resultados.
- [ ] Documentar formato esperado en los propios archivos o en comentarios
  minimos cuando aplique.

## T006 - Implementar Loader De Contenido PDF

- [ ] Crear loader para mensaje de portada.
- [ ] Crear loader para frases motivacionales.
- [ ] Agregar fallback sobrio para mensaje faltante o vacio.
- [ ] Registrar warnings internos ante contenido faltante, vacio o invalido.
- [ ] Seleccionar frase random reproducible con `generation_id` o seed.
- [ ] Devolver contenido listo para el modelo de portada.
- [ ] Ejecutar tests de contenido editable.

## T007 - Tests De Modelo Publico De Documento

- [ ] Agregar test que construye numeracion local desde `1`.
- [ ] Agregar test que mantiene la misma numeracion para la clave.
- [ ] Agregar test que no incluye `question_number` original en metadata visible.
- [ ] Agregar test que no incluye `bank_question_id`.
- [ ] Agregar test que no incluye rutas internas.
- [ ] Agregar test que no incluye topic ids crudos cuando hay labels humanos.
- [ ] Agregar test que no muestra subtopic por defecto en metadata visible.
- [ ] Agregar test que degrada metadata faltante sin mostrar `None` ni `null`.

## T008 - Implementar Modelo Publico De Documento

- [ ] Crear modelo para portada publica.
- [ ] Crear modelo para pregunta publica.
- [ ] Crear modelo para clave publica.
- [ ] Mapear preguntas seleccionadas a numeracion AdmiLab.
- [ ] Construir metadata visible con labels humanos.
- [ ] Excluir numero original de pregunta de metadata visible.
- [ ] Excluir subtopic de metadata visible por defecto.
- [ ] Excluir IDs, rutas, hashes y nombres internos del modelo visible.
- [ ] Ejecutar tests del modelo publico.

## T009 - Tests De Layout A4 Dos Columnas

- [ ] Agregar test que fija A4 vertical.
- [ ] Agregar test que pregunta normal usa una columna.
- [ ] Agregar test que pregunta ancha usa ambas columnas.
- [ ] Agregar test que pregunta muy alta usa ambas columnas o pagina completa.
- [ ] Agregar test que pregunta excepcionalmente grande usa pagina completa.
- [ ] Agregar test que el flujo llena izquierda, luego derecha, luego nueva
  pagina.
- [ ] Agregar test que conserva aspect ratio.
- [ ] Agregar test que no corta una pregunta entre paginas.

## T010 - Implementar Layout Engine

- [ ] Definir parametros de pagina A4 vertical.
- [ ] Definir margenes, separacion de columnas y area util.
- [ ] Medir dimensiones de imagenes antes de renderizar.
- [ ] Clasificar preguntas como `single_column`, `double_column` o `full_page`.
- [ ] Implementar flujo izquierda, derecha y nueva pagina.
- [ ] Impedir corte de pregunta entre paginas.
- [ ] Conservar aspect ratio al escalar.
- [ ] Evitar escalas ilegibles segun umbral configurado.
- [ ] Ejecutar tests de layout.

## T011 - Tests De Portada Publica

- [ ] Agregar test que portada incluye `AdmiLab`.
- [ ] Agregar test que portada incluye `AdmiLab.pe`.
- [ ] Agregar test que portada incluye universidad.
- [ ] Agregar test que portada incluye tipo de examen.
- [ ] Agregar test que portada incluye cursos.
- [ ] Agregar test que portada incluye resumen de temas o rangos.
- [ ] Agregar test que portada incluye numero de preguntas.
- [ ] Agregar test que portada incluye fecha.
- [ ] Agregar test que portada incluye alias cuando exista.
- [ ] Agregar test que portada incluye codigo o `generation_id`.
- [ ] Agregar test que portada incluye mensaje de producto.
- [ ] Agregar test que portada incluye bloque de novedades o comunicacion.

## T012 - Implementar Portada Publica

- [ ] Renderizar portada A4 vertical de una columna.
- [ ] Aplicar identidad AdmiLab sobria.
- [ ] Usar paleta negro, gris y verde academico controlado.
- [ ] Mostrar `AdmiLab.pe`.
- [ ] Mostrar resumen de examen sin saturar.
- [ ] Mostrar alias solo cuando exista.
- [ ] Insertar mensaje editable de portada.
- [ ] Insertar bloque de novedades o comunicacion.
- [ ] Insertar frase motivacional opcional.
- [ ] Ejecutar tests de portada.

## T013 - Tests De PDF Principal

- [ ] Agregar test que genera PDF principal.
- [ ] Agregar test que PDF principal no incluye clave de respuestas.
- [ ] Agregar test que PDF principal no incluye soluciones.
- [ ] Agregar test que PDF principal no incluye marca de agua.
- [ ] Agregar test que PDF principal no incluye numero original.
- [ ] Agregar test que PDF principal no embebe clave aunque exista
  `include_answer_key`.
- [ ] Agregar test que PDF principal no incluye rutas internas.
- [ ] Agregar test que PDF principal no incluye IDs internos.
- [ ] Agregar test que metadata visible usa numeracion local.

## T014 - Implementar PDF Principal Imprimible

- [ ] Integrar portada publica.
- [ ] Integrar layout de preguntas en dos columnas.
- [ ] Renderizar encabezado liviano por pregunta.
- [ ] Renderizar linea fina o separacion visual ligera.
- [ ] Mantener imagen completa como fuente principal.
- [ ] Remover clave del PDF principal si el builder anterior la incluia.
- [ ] Ignorar `include_answer_key` para el PDF principal publico.
- [ ] Asegurar que no se muestren soluciones.
- [ ] Asegurar que no se muestre marca de agua.
- [ ] Ejecutar tests del PDF principal.

## T015 - Tests De PDF Separado De Clave

- [ ] Agregar test que siempre se genera PDF de clave.
- [ ] Agregar test que PDF de clave comparte `generation_id`.
- [ ] Agregar test que PDF de clave usa misma numeracion local.
- [ ] Agregar test que PDF de clave no incluye soluciones.
- [ ] Agregar test que respuesta faltante se muestra como `sin clave`.
- [ ] Agregar test que PDF de clave no incluye rutas internas.
- [ ] Agregar test que PDF de clave no incluye IDs internos.

## T016 - Implementar PDF Separado De Clave

- [ ] Crear builder o modo de builder para clave.
- [ ] Renderizar encabezado sobrio con AdmiLab, universidad, examen, fecha y
  codigo.
- [ ] Renderizar tabla de respuestas por numeracion local.
- [ ] Mostrar `sin clave` cuando falte respuesta correcta.
- [ ] Guardar PDF de clave como archivo separado.
- [ ] Asegurar que el PDF principal no contiene la clave.
- [ ] Ejecutar tests de PDF de clave.

## T017 - Tests De Manifest

- [ ] Agregar test que manifest incluye `main_pdf_path`.
- [ ] Agregar test que manifest incluye `answer_key_pdf_path`.
- [ ] Agregar test que `output_pdf_path` sigue apuntando al PDF principal.
- [ ] Agregar test que manifest incluye nombres publicos de ambos PDFs.
- [ ] Agregar test que manifest incluye fuente del mensaje de portada.
- [ ] Agregar test que manifest incluye frase motivacional seleccionada.
- [ ] Agregar test que manifest incluye `layout_version`.
- [ ] Agregar test que manifest conserva IDs internos solo de forma interna.
- [ ] Agregar test que manifest permite vincular PDF principal y clave por
  `generation_id`.

## T018 - Actualizar Manifest Y Salida

- [ ] Escribir PDF principal con nombre publico.
- [ ] Escribir PDF de clave con nombre publico.
- [ ] Registrar rutas de ambos PDFs.
- [ ] Mantener `output_pdf_path` como alias compatible del PDF principal.
- [ ] Registrar nombres publicos de ambos PDFs.
- [ ] Registrar contenido editorial usado.
- [ ] Registrar warnings de contenido editable.
- [ ] Registrar `layout_version`.
- [ ] Mantener trazabilidad interna de preguntas seleccionadas.
- [ ] Ejecutar tests de manifest.

## T019 - Tests De Workbench Para PDFs Publicos

- [ ] Agregar test que el reporte de Workbench reconoce PDF principal.
- [ ] Agregar test que el reporte de Workbench reconoce PDF de clave.
- [ ] Agregar test que Workbench expone ambos nombres publicos.
- [ ] Agregar test que no presenta la clave como embebida en el PDF principal.
- [ ] Agregar test que conserva compatibilidad con `output_pdf_path` como PDF
  principal.

## T020 - Implementar Workbench Para PDFs Publicos

- [ ] Actualizar renderer de reporte para mostrar descarga del PDF principal.
- [ ] Actualizar renderer de reporte para mostrar descarga del PDF de clave.
- [ ] Mostrar nombres publicos cuando el reporte los incluya.
- [ ] Mantener fallback para reportes antiguos con solo `output_pdf_path`.
- [ ] Evitar texto que sugiera que la clave va dentro del PDF principal.
- [ ] Ejecutar tests de Workbench.

## T021 - Tests End-To-End De PDF Publico

- [ ] Crear fixtures con banco temporal suficiente para un perfil completo.
- [ ] Generar PDF principal y PDF de clave.
- [ ] Verificar que ambos archivos existen.
- [ ] Verificar que ambos PDFs se pueden abrir.
- [ ] Verificar que comparten `generation_id`.
- [ ] Verificar que la numeracion del PDF principal coincide con la clave.
- [ ] Verificar que el PDF principal no contiene respuestas.
- [ ] Verificar que no aparecen rutas ni IDs internos en texto extraible.
- [ ] Verificar que el manifest queda en `data/generated/<generation_id>/`.

## T022 - Implementar PDF Publico Dinamico

- [ ] Generar PDF principal publico en `generate_dynamic_exam_pdf`.
- [ ] Generar PDF de clave separado en `generate_dynamic_exam_pdf`.
- [ ] Mantener `output_pdf_path` como alias del PDF principal.
- [ ] Registrar rutas y nombres publicos de ambos PDFs en reporte y manifest.
- [ ] Registrar contenido editorial, frase motivacional y version de layout.
- [ ] Conservar `availability_snapshot` y contexto dinamico del perfil.
- [ ] Evitar clave y watermark en el PDF principal publico.
- [ ] Ejecutar tests end-to-end dinamicos.

## T023 - Verificacion Manual

- [ ] Ejecutar la generacion desde Workbench o flujo local existente.
- [ ] Generar un perfil completo UNI disponible.
- [ ] Abrir PDF principal.
- [ ] Confirmar A4 vertical.
- [ ] Confirmar portada sobria y clara.
- [ ] Confirmar identidad AdmiLab visible.
- [ ] Confirmar `AdmiLab.pe` visible.
- [ ] Confirmar preguntas en dos columnas.
- [ ] Confirmar que preguntas grandes no se cortan.
- [ ] Confirmar metadata por pregunta legible.
- [ ] Confirmar que no aparece numero original de pregunta.
- [ ] Confirmar que no aparecen rutas ni IDs internos.
- [ ] Abrir PDF de clave.
- [ ] Confirmar que la clave usa la misma numeracion.
- [ ] Confirmar que el PDF principal no contiene la clave.
- [ ] Confirmar nombres de archivo publicables.

## T023 - Cierre De Feature

- [ ] Ejecutar suite de tests relevante.
- [ ] Revisar `git diff`.
- [ ] Confirmar que no se agrego Telegram, pagos, creditos, landing page,
  soluciones, marca de agua ni anti-extraccion fuerte.
- [ ] Confirmar que los archivos editables de contenido quedan versionados.
- [ ] Confirmar que la documentacion de spec sigue alineada con el producto.
- [ ] Preparar commits siguiendo `1 task completada = 1 commit`.
