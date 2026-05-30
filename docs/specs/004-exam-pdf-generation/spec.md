# 004-exam-pdf-generation - Spec

## Objetivo

Construir la cuarta capacidad formal del MVP de AdmiLab: generar simulacros PDF
locales a partir del banco aprobado.

La feature debe consumir solo preguntas activas y aprobadas desde:

```txt
data/approved/question_bank.sqlite
```

Las preguntas deben venir del flujo ya revisado:

```txt
ZIP ChatGPT
-> candidatos pending
-> revision humana
-> banco approved active
-> simulacro PDF local
```

Esta spec no implementa Telegram, creditos, pagos, B2B, LMS, CRM, app movil ni
frontend complejo. Tampoco permite que un usuario final elija IDs exactos de
preguntas o descargue listados completos del banco.

## Por Que Existe

AdmiLab no vende un banco de preguntas como archivo descargable. AdmiLab vende la
capacidad de convertir un banco aprobado en practica personalizada por temas.

Las specs anteriores construyen la materia prima:

- `001-import-chatgpt-package`: importa paquetes ZIP externos.
- `002-human-review`: permite revision humana.
- `003-question-bank`: guarda preguntas aprobadas en SQLite.

Esta spec convierte ese banco aprobado en el primer producto tangible del MVP:

```txt
un conjunto de filtros -> seleccion de preguntas approved -> PDF local
```

El resultado debe ser simple, auditable y suficiente para probar el valor central
antes de construir Telegram, creditos o monetizacion.

## Usuarios

- Operador interno: genera PDFs locales para probar el banco y validar el flujo.
- Estudiante futuro: recibira un simulacro personalizado, pero aun no interactua
  directamente con esta spec.
- Desarrollador del MVP: necesita una API simple para generar PDFs desde filtros
  sin acoplarse a Telegram ni pagos.
- Responsable del producto: necesita trazabilidad para saber que filtros y que
  preguntas fueron usadas en cada simulacro generado.

## Historias De Usuario

- Como operador interno, quiero generar un PDF local indicando universidad,
  curso, tema, subtema, dificultad y cantidad de preguntas.
- Como operador interno, quiero que el generador use solo preguntas con
  `review_status: approved` y `bank_status: active`.
- Como operador interno, quiero recibir un error claro si no hay suficientes
  preguntas para los filtros pedidos.
- Como operador interno, quiero que cada PDF tenga un codigo unico de generacion
  para poder rastrearlo.
- Como operador interno, quiero incluir una marca de agua o alias cuando aplique.
- Como operador interno, quiero decidir si el PDF incluye clave de respuestas.
- Como desarrollador, quiero que la seleccion quede registrada en un manifest
  interno con filtros, preguntas seleccionadas y fecha de generacion.
- Como responsable del producto, quiero evitar que esta feature exponga el banco
  completo o permita reconstruirlo facilmente.

## Entrada Esperada

La feature consume artefactos de la spec 003:

```txt
data/
  approved/
    question_bank.sqlite
    images/
      <image_sha256>_<safe_name>
```

La entrada operativa sera una solicitud local de generacion con campos como:

```txt
university
course
topic
subtopic
difficulty
question_count
include_answer_key
alias
watermark_text
random_seed
```

Reglas:

- `university` y `question_count` son obligatorios.
- `course`, `topic`, `subtopic` y `difficulty` pueden ser filtros opcionales,
  segun el caso de uso.
- `include_answer_key` controla si se agrega una hoja de respuestas al PDF.
- `alias` y `watermark_text` son opcionales, pero el PDF siempre debe tener un
  codigo unico de generacion.
- `random_seed` puede usarse para reproducibilidad interna, pero no debe
  convertirse en una forma publica de elegir preguntas exactas.

## Salida Esperada

La salida principal sera un PDF local:

```txt
data/
  generated/
    <generation_id>/
      exam.pdf
      manifest.json
```

Reglas:

- `exam.pdf` contiene preguntas seleccionadas como imagenes.
- `manifest.json` contiene trazabilidad interna de la generacion.
- El PDF no debe exponer rutas internas del sistema.
- El PDF no debe exponer IDs internos de banco al usuario final.
- El manifest puede conservar IDs internos porque es un artefacto interno.
- No se debe modificar `data/approved/question_bank.sqlite` durante la
  generacion del PDF.

## Flujo Principal

1. El operador ejecuta una generacion local con filtros y cantidad.
2. El sistema valida la solicitud.
3. El sistema consulta el banco aprobado con filtros.
4. El sistema cuenta cuantas preguntas activas estan disponibles.
5. El sistema falla con mensaje claro si no hay suficientes preguntas.
6. El sistema selecciona preguntas de forma aleatoria o reproducible mediante
   seed interno.
7. El sistema valida que cada imagen seleccionada exista y pueda abrirse.
8. El sistema compone un PDF con portada simple, preguntas como imagenes,
   codigo unico, fecha y marca de agua.
9. Si `include_answer_key` esta activo, el sistema agrega una seccion de clave de
   respuestas.
10. El sistema escribe `manifest.json` con filtros, seed, preguntas
    seleccionadas, paths de salida y warnings.
11. El sistema devuelve un reporte de generacion.

## Reglas De Seleccion

- Solo se pueden seleccionar preguntas `review_status: approved`.
- Solo se pueden seleccionar preguntas `bank_status: active`.
- La seleccion debe partir de filtros, no de IDs exactos dados por el usuario
  final.
- La cantidad pedida no puede exceder la disponibilidad de los filtros.
- La seleccion debe evitar duplicados dentro del mismo PDF.
- Si hay `random_seed`, la seleccion debe ser reproducible para depuracion.
- Si no hay `random_seed`, la seleccion puede usar aleatoriedad local.
- No se debe usar una pregunta sin imagen valida.
- No se debe seleccionar una pregunta con `license_status: restricted` si alguna
  quedara activa por error en el banco.

## Contenido Del PDF

El PDF debe incluir como minimo:

- portada simple con nombre del simulacro;
- universidad;
- filtros principales usados;
- cantidad de preguntas;
- codigo unico de generacion;
- fecha de generacion;
- alias o marca de agua cuando aplique;
- preguntas seleccionadas como imagenes completas;
- numeracion local del simulacro;
- clave de respuestas si fue solicitada.

La imagen sigue siendo la representacion principal de cada pregunta. El texto OCR
o metadata auxiliar no debe reemplazar la imagen.

## Manifest Interno

Cada generacion debe escribir:

```txt
generation_id
created_at
request
filters
question_count_requested
question_count_available
question_count_selected
random_seed
include_answer_key
watermark_text
alias
output_pdf_path
selected_questions[]
warnings[]
errors[]
status
```

Cada elemento de `selected_questions[]` debe incluir internamente:

```txt
position
bank_question_id
source_name
university
course
topic
subtopic
difficulty
question_year
exam_period
has_correct_answer
correct_answer
bank_image_path
image_sha256
```

El manifest es para auditoria interna. No debe ser entregado como producto al
estudiante.

## Reglas Anti-Extraccion Del Banco

Aunque esta spec es local e interna, debe preparar el camino para proteger el
banco:

- no permitir seleccionar preguntas por IDs exactos desde una interfaz publica;
- no generar listados completos del banco;
- usar cantidades razonables por simulacro;
- registrar cada generacion;
- incluir codigo unico en el PDF;
- permitir marca de agua o alias;
- no exponer rutas internas ni IDs de banco en el PDF;
- mantener seleccion aleatoria dentro de los filtros.

## Criterios De Aceptacion

- Dado un banco SQLite con preguntas aprobadas y activas, el sistema genera un
  PDF local con la cantidad solicitada.
- Dado un filtro sin suficientes preguntas, el sistema falla sin crear un PDF
  incompleto.
- Dado un banco con preguntas inactivas o no aprobadas, esas preguntas no se
  seleccionan.
- Dado `include_answer_key: false`, el PDF no incluye clave de respuestas.
- Dado `include_answer_key: true`, el PDF incluye una seccion de respuestas
  usando solo claves disponibles.
- Dado un `random_seed`, dos ejecuciones con los mismos filtros pueden producir
  la misma seleccion.
- Cada generacion crea `manifest.json`.
- Cada PDF contiene codigo unico y fecha de generacion.
- El PDF no muestra rutas internas ni IDs de banco.
- La feature no implementa Telegram, creditos, pagos, B2B ni selector publico.

## Fuera De Alcance

- Bot de Telegram.
- Sistema de creditos o pagos.
- Entrega al estudiante.
- Panel web o frontend complejo.
- B2B, logos institucionales avanzados o variantes por salon.
- Resolucion online de preguntas.
- Analiticas de uso.
- Deteccion avanzada de duplicados.
- Seleccion adaptativa por rendimiento del estudiante.
- Generacion de solucionarios desarrollados.
