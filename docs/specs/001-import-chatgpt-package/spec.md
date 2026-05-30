# 001-import-chatgpt-package - Spec

## Objetivo

Construir la primera capacidad formal del MVP de AdmiLab: importar un paquete ZIP
generado externamente por ChatGPT con imagenes recortadas de preguntas y metadata
sugerida en `questions.json`.

El resultado de la importacion debe ser un conjunto de candidatos en estado
`pending`, junto con un reporte claro de errores y advertencias. Esta feature no
aprueba preguntas, no construye el banco final y no genera simulacros PDF.

## Por Que Existe

AdmiLab es un motor de generacion de simulacros personalizados en PDF para
admision universitaria, empezando por UNI en Peru. El banco aprobado es el insumo,
pero el producto real es la capacidad de convertir ese banco revisado en practica
precisa por temas.

Para llegar a ese banco, el MVP parte de paquetes preparados fuera de AdmiLab:

```txt
PDF fuente
-> ChatGPT externo extrae imagenes y sugiere clasificacion
-> ZIP con images/ + questions.json
-> AdmiLab importa candidatos pending
-> revision humana futura
-> banco approved futuro
-> PDF local futuro
```

Esta feature cubre solo el paso de importacion.

## Usuarios

- Operador interno: carga paquetes ZIP recibidos desde el flujo externo de
  preparacion con ChatGPT.
- Revisor humano futuro: necesitara candidatos importados con imagen completa,
  metadata sugerida, advertencias y trazabilidad.
- Desarrollador del MVP: necesita una base confiable y testeable antes de crear
  la revision humana, el banco aprobado y la generacion PDF local.

## Historias De Usuario

- Como operador interno, quiero importar un ZIP con `images/` y `questions.json`
  para convertir preguntas extraidas en candidatos revisables.
- Como operador interno, quiero ver un reporte de preguntas validas e invalidas
  para corregir el paquete sin perder contexto.
- Como revisor futuro, quiero que toda pregunta importada quede en `pending` para
  asegurar que ninguna clasificacion sugerida se apruebe automaticamente.
- Como desarrollador, quiero que el importador rechace rutas peligrosas y datos
  inconsistentes para evitar corrupcion de datos o escrituras fuera del proyecto.
- Como desarrollador, quiero hashes de imagen para soportar trazabilidad y futura
  deteccion de duplicados.

## Entrada Esperada

El importador debe recibir un archivo ZIP con esta estructura minima:

```txt
package.zip
  images/
    q001.png
    q002.png
  questions.json
```

Archivos opcionales permitidos:

```txt
source.pdf
notes.md
```

No se requiere soportar RAR en el MVP.

## Contrato Minimo De `questions.json`

`questions.json` debe contener:

```txt
package_version
document
questions[]
```

Campos esperados en `document`:

```txt
source_name
source_type
university
license_status
notes
```

Campos esperados por pregunta:

```txt
external_id
question_number
question_year
exam_period
image_filename
course
topic
subtopic
difficulty
correct_answer
statement
alternatives
solution
extraction_confidence
classification_confidence
classification_reason
review_status
flags
```

La imagen recortada completa es la fuente principal de verdad. `statement`,
`alternatives`, `solution` y cualquier OCR son auxiliares.

## Flujo Principal

1. El operador entrega una ruta local a un ZIP.
2. El sistema valida que el archivo sea un ZIP legible.
3. El sistema inspecciona todas las rutas internas del ZIP y rechaza rutas
   peligrosas.
4. El sistema lee y valida `questions.json`.
5. El sistema valida cada pregunta de forma independiente.
6. El sistema verifica que cada `image_filename` exista dentro del ZIP.
7. El sistema abre cada imagen con Pillow para confirmar que sea una imagen
   valida.
8. El sistema calcula hash SHA-256 de cada imagen valida.
9. El sistema valida clasificacion contra `taxonomy/uni.yaml` cuando exista.
10. El sistema copia artefactos validos a almacenamiento interno.
11. El sistema crea candidatos con `review_status: pending`.
12. El sistema genera un reporte de importacion con resumen, errores y warnings.

## Flujos Alternos Y Errores

- Si el ZIP no se puede abrir, la importacion falla sin crear candidatos.
- Si falta `questions.json`, la importacion falla sin crear candidatos.
- Si `questions.json` no es JSON valido, la importacion falla sin crear
  candidatos.
- Si una pregunta referencia una imagen inexistente, esa pregunta queda invalida
  en el reporte.
- Si una imagen no puede abrirse, esa pregunta queda invalida en el reporte.
- Si una pregunta trae `review_status` distinto de `pending`, el importador no
  debe aprobarla; debe forzar `pending` o rechazar esa metadata segun la decision
  del plan tecnico.
- Si una clasificacion no existe en la taxonomia, la pregunta puede importarse
  como candidata pending con advertencia, pero la clasificacion no debe tratarse
  como validada.
- Si `taxonomy/uni.yaml` aun no existe, el sistema no debe inventar categorias;
  debe registrar que la validacion taxonomica esta pendiente o no disponible.

## Alcance

Incluye:

- Validacion de ZIP.
- Proteccion contra rutas peligrosas dentro del ZIP.
- Lectura y validacion de `questions.json`.
- Validacion de existencia y apertura de imagenes.
- Calculo de hash de imagen.
- Validacion taxonomica contra `taxonomy/uni.yaml` cuando exista.
- Creacion de candidatos `pending`.
- Copia de artefactos a estructura interna.
- Reporte claro de importacion.
- Tests unitarios e integracion para los casos criticos.

## Fuera De Alcance

No incluye:

- Extraer preguntas directamente desde PDFs.
- Recortar imagenes dentro de AdmiLab.
- OCR o reconstruccion textual de preguntas.
- Interfaz Streamlit de revision humana.
- Aprobar, rechazar o corregir preguntas.
- Banco SQLite de preguntas aprobadas.
- Generacion de simulacros PDF.
- Telegram bot.
- Creditos, pagos, B2B o marca institucional.
- App movil, frontend complejo, LMS, CRM o app de quizzes.

## Criterios De Aceptacion

- Dado un ZIP valido con dos preguntas e imagenes legibles, el importador crea dos
  candidatos con `review_status: pending`.
- Dado un ZIP con `review_status: approved` en `questions.json`, ninguna pregunta
  queda aprobada tras la importacion.
- Dado un ZIP con una ruta como `../secret.png` o una ruta absoluta, el sistema la
  reporta como peligrosa y no extrae ese archivo.
- Dado un `image_filename` inexistente, la pregunta afectada queda marcada como
  invalida en el reporte sin destruir necesariamente toda la importacion.
- Dada una imagen corrupta o no soportada, la pregunta afectada queda invalida en
  el reporte.
- Dada una clasificacion fuera de `taxonomy/uni.yaml`, el sistema registra warning
  y no la considera validada.
- Dado que `taxonomy/uni.yaml` no existe, el sistema no inventa taxonomia y deja
  constancia explicita en el reporte.
- El reporte final incluye conteos de preguntas recibidas, validas, invalidas,
  importadas, errores y warnings.
- Ningun simulacro puede generarse desde esta feature.
- Ningun dato se escribe en `data/approved/`.
