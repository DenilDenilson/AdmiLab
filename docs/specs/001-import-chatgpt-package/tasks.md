# 001-import-chatgpt-package - Tasks

## Preparacion

- [ ] Confirmar estructura base del repo y mantener el alcance en importacion ZIP.
- [ ] Crear paquete Python minimo bajo `src/admilab/` si aun no existe.
- [ ] Agregar configuracion minima de dependencias solo si es necesaria para
  ejecutar tests e importador.
- [ ] Definir fixtures de prueba con ZIPs pequenos en `tests/fixtures/`.

## Modelos Y Reportes

- [ ] Definir estructuras para `ImportReport`, `QuestionImportResult` y
  `CandidateRecord`.
- [ ] Definir severidades de validacion: `error` y `warning`.
- [ ] Definir estados de resultado por pregunta: `imported`, `invalid`,
  `skipped`.
- [ ] Escribir tests de serializacion del reporte a JSON.

## Seguridad Del ZIP

- [ ] Implementar validacion de archivo ZIP legible.
- [ ] Rechazar rutas absolutas dentro del ZIP.
- [ ] Rechazar rutas con `..` dentro del ZIP.
- [ ] Rechazar rutas que salgan del directorio destino tras normalizacion.
- [ ] Agregar tests con rutas peligrosas como `../x.png`, `/tmp/x.png` y
  `images/../../x.png`.

## Validacion De `questions.json`

- [ ] Implementar lectura de `questions.json` desde la raiz del ZIP.
- [ ] Reportar error de paquete si falta `questions.json`.
- [ ] Reportar error de paquete si `questions.json` no es JSON valido.
- [ ] Validar presencia de `package_version`, `document` y `questions`.
- [ ] Validar que `questions` sea una lista no vacia.
- [ ] Validar que `external_id` sea requerido y unico por paquete.
- [ ] Validar que `image_filename` sea requerido.
- [ ] Agregar tests para JSON faltante, JSON invalido y preguntas duplicadas.

## Validacion De Imagenes

- [ ] Confirmar que cada `image_filename` exista en el ZIP.
- [ ] Abrir cada imagen con Pillow para verificar que sea valida.
- [ ] Calcular SHA-256 de cada imagen valida.
- [ ] Marcar como invalida la pregunta con imagen faltante.
- [ ] Marcar como invalida la pregunta con imagen corrupta.
- [ ] Agregar tests para imagen valida, faltante y corrupta.

## Validacion De Taxonomia

- [ ] Implementar carga opcional de `taxonomy/uni.yaml`.
- [ ] Si `taxonomy/uni.yaml` no existe, registrar warning sin inventar categorias.
- [ ] Si existe, validar `course`, `topic` y `subtopic` contra la taxonomia.
- [ ] Registrar warning/flag cuando una clasificacion no exista en la taxonomia.
- [ ] Agregar tests para taxonomia ausente, clasificacion valida e invalida.

## Creacion De Candidatos

- [ ] Construir `candidate_id` estable dentro de la importacion.
- [ ] Forzar `review_status: pending` en todos los candidatos.
- [ ] Registrar warning si la entrada trae `review_status` distinto de `pending`.
- [ ] Copiar imagenes validas a `data/candidates/<import_id>/images/`.
- [ ] Escribir `data/candidates/<import_id>/candidates.json`.
- [ ] Confirmar que no se escriba nada en `data/approved/`.
- [ ] Agregar test donde la entrada trae `review_status: approved` y la salida
  queda `pending`.

## Almacenamiento De Importacion

- [ ] Copiar ZIP original a `data/imports/packages/<import_id>.zip`.
- [ ] Copiar `questions.json` a `data/imports/extracted/<import_id>/`.
- [ ] Copiar `source.pdf` y `notes.md` si existen.
- [ ] Escribir `import_report.json` en `data/imports/extracted/<import_id>/`.
- [ ] Agregar tests de layout de salida con importacion valida.

## Orquestador

- [ ] Implementar funcion principal `import_chatgpt_package(zip_path)`.
- [ ] Asegurar que errores de una pregunta no destruyan necesariamente todo el
  paquete.
- [ ] Asegurar que errores de paquete si detengan la importacion cuando no haya
  base confiable para continuar.
- [ ] Devolver el reporte como objeto y escribirlo como JSON.
- [ ] Agregar test de importacion parcialmente exitosa.

## CLI Local Opcional

- [ ] Agregar comando local minimo para importar un ZIP desde terminal.
- [ ] Imprimir resumen de importacion: total, importadas, invalidas, errores y
  warnings.
- [ ] Devolver codigo de salida distinto de cero solo ante error de paquete.
- [ ] Documentar el comando cuando exista implementacion real.

## Pruebas De Integracion

- [ ] Importar ZIP valido con dos preguntas.
- [ ] Importar ZIP con una pregunta valida y una imagen faltante.
- [ ] Importar ZIP con ruta peligrosa.
- [ ] Importar ZIP con imagen corrupta.
- [ ] Importar ZIP con clasificacion fuera de taxonomia.
- [ ] Importar ZIP con `review_status: approved` en la entrada.
- [ ] Verificar que todos los candidatos creados queden `pending`.
- [ ] Verificar que el reporte tenga conteos correctos.

## Cierre De La Feature

- [ ] Revisar que no se haya implementado revision humana, banco aprobado, PDF,
  Telegram, creditos, pagos ni B2B.
- [ ] Revisar que no se haya creado dependencia pesada sin justificacion.
- [ ] Ejecutar tests relevantes.
- [ ] Actualizar documentacion solo si la estructura real difiere del plan.
- [ ] Preparar commit pequeno y enfocado en `001-import-chatgpt-package`.
