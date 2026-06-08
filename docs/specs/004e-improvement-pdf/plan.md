# 004e-improvement-pdf - Plan

## Enfoque General

Implementar una capa de presentacion publica sobre la generacion dinamica ya
existente, sin reescribir la seleccion de preguntas de `004d`.

El flujo recomendado es:

```txt
request dinamico existente
-> seleccion de preguntas aprobadas
-> modelo de documento publico
-> layout A4 de dos columnas
-> PDF principal
-> PDF separado de clave
-> manifest actualizado
```

La logica de layout debe estar fuera de Streamlit para poder probar decisiones
como columna simple, doble columna, pagina completa, nombres de archivo y
metadata visible.

## Archivos Probables

Examenes y PDF:

```txt
src/admilab/exams/pdf_builder.py
src/admilab/exams/generator.py
src/admilab/exams/manifest.py
src/admilab/exams/models.py
```

Nuevos modulos posibles:

```txt
src/admilab/exams/pdf_layout.py
src/admilab/exams/pdf_public_document.py
src/admilab/exams/pdf_content.py
src/admilab/exams/pdf_filenames.py
src/admilab/exams/answer_key_pdf.py
```

Contenido editable:

```txt
content/pdf_cover_message.md
content/pdf_motivational_phrases.yaml
```

Tests:

```txt
tests/
```

La implementacion final puede usar menos archivos si la estructura actual ofrece
puntos naturales de extension. No se debe mover codigo masivamente para cerrar
esta spec.

## Paso 1 - Revisar Base 004d

Confirmar antes de editar codigo:

- rama de trabajo esperada `004e-improvement-pdf`;
- `004d-dynamic-exam-pdf-selection` disponible como base;
- selector dinamico funciona con perfiles completos;
- generador actual produce PDF y manifest;
- generador actual no modifica el banco SQLite;
- imagenes seleccionadas se validan antes o durante el render;
- no se implementara Telegram, pagos, creditos, landing page real, marca de agua
  ni anti-extraccion fuerte en esta spec.

## Paso 2 - Modelo De Documento Publico

Crear un modelo interno que represente lo necesario para renderizar PDFs publicos
sin depender directamente de filas del banco o estructuras crudas del selector.

Conceptos sugeridos:

```txt
PublicExamDocument
PublicExamQuestion
PublicExamCover
PublicAnswerKeyDocument
PublicAnswerKeyItem
PdfOutputNames
PdfLayoutDecision
```

`PublicExamQuestion` debe incluir:

```txt
position
display_metadata
course_label
topic_label
subtopic_label
university_label
question_year
exam_period
image_path
correct_answer
layout_mode
```

Reglas:

- `position` es la numeracion AdmiLab visible.
- `display_metadata` se construye desde labels humanos.
- IDs internos, rutas y hashes quedan fuera del modelo visible o marcados solo
  para auditoria interna.
- El numero original de pregunta no se incluye en metadata visible.
- `subtopic_label` puede conservarse para manifest o futuras variantes, pero no
  se muestra por defecto en el encabezado publico.
- El modelo de clave usa la misma `position`.

## Paso 3 - Contenido Editable

Agregar soporte para:

```txt
content/pdf_cover_message.md
content/pdf_motivational_phrases.yaml
```

`pdf_cover_message.md`:

- contiene texto editable para la portada;
- debe admitir Markdown simple o texto plano segun lo soporte el builder;
- no debe romper la generacion si falta;
- debe tener fallback sobrio;
- debe registrar warning si falta, esta vacio o no se puede leer.

`pdf_motivational_phrases.yaml`:

- contiene una lista editable de frases;
- formato recomendado:

```yaml
phrases:
  - "Entrena con calma: una pregunta a la vez tambien suma."
  - "La constancia vuelve familiar lo dificil."
```

Reglas:

- cargar solo frases no vacias;
- ignorar entradas invalidas con warning;
- seleccionar una frase de forma reproducible usando `generation_id` o seed;
- si no hay frases validas, generar el PDF sin frase;
- no prometer ingreso, puntajes ni resultados garantizados.

## Paso 4 - Portada

Construir una portada A4 vertical de una columna.

Contenido:

```txt
AdmiLab
AdmiLab.pe
universidad
tipo de examen
cursos
tema/rango resumido
numero de preguntas
fecha de generacion
alias
codigo/generation_id
mensaje humano de producto
bloque de novedades/comunicacion
frase motivacional opcional
```

Reglas:

- mantener jerarquia visual sobria;
- usar negro/gris y verde academico controlado;
- no parecer examen oficial;
- evitar saturar portada con todos los topics si el perfil es grande;
- resumir rangos o temas de forma legible;
- si no hay alias, omitir la linea o mostrar un texto neutro acordado;
- incluir codigo completo o codigo corto segun decision visual, pero conservar
  `generation_id` completo en manifest.

## Paso 5 - Layout Engine A4 Dos Columnas

Crear una capa determinista que decida como ubicar cada pregunta.

Parametros base:

```txt
page_size: A4 vertical
columns: 2
margins
column_gap
question_header_height
question_separator_height
min_readable_scale
large_width_threshold
large_height_threshold
full_page_threshold
```

Algoritmo conceptual:

1. Medir la imagen original.
2. Calcular escala para una columna.
3. Clasificar pregunta:
   - `single_column`;
   - `double_column`;
   - `full_page`.
4. Para `single_column`, intentar colocar en la columna actual.
5. Si no cabe, pasar a la siguiente columna.
6. Si no cabe en ninguna columna de la pagina actual, crear pagina nueva.
7. Para `double_column`, colocar en el proximo bloque de ancho completo
   disponible; si no cabe, crear pagina nueva.
8. Para `full_page`, crear pagina dedicada.
9. Nunca cortar una pregunta entre paginas.
10. Nunca deformar la imagen.

Reglas:

- llenar columna izquierda antes que derecha;
- el orden de preguntas no cambia;
- la decision debe ser reproducible para una misma imagen;
- no reducir por debajo de escala minima legible configurada;
- preguntas normales deben ocupar una columna;
- preguntas anchas o muy altas pueden ocupar ambas columnas;
- preguntas excepcionalmente grandes pueden ocupar una pagina completa.

## Paso 6 - Encabezado Y Metadata Por Pregunta

Construir metadata visible como texto humano.

Formato objetivo:

```txt
1. Aritmetica · Conjuntos · UNI 2023-I
```

Reglas:

- usar `position` como numeracion local;
- no usar `question_number` original;
- usar labels humanos de taxonomia cuando existan;
- por defecto no mostrar subtopic en el encabezado publico;
- mostrar anio y periodo cuando existan;
- omitir campos faltantes sin mostrar placeholders tecnicos;
- sanitizar texto para evitar rutas, IDs internos o valores crudos.

## Paso 7 - PDF Principal

Actualizar el builder para renderizar:

```txt
portada
paginas de preguntas
encabezado/pie discreto cuando aplique
```

Reglas:

- el PDF principal no incluye clave;
- el PDF principal no embebe clave aunque un request antiguo traiga
  `include_answer_key`;
- el PDF principal no incluye soluciones;
- el PDF principal no incluye marca de agua;
- el PDF principal no muestra numero original;
- el PDF principal no muestra IDs, rutas, hashes ni nombres internos;
- la identidad AdmiLab debe ser visible y sobria.

## Paso 8 - PDF Separado De Clave

Crear un builder o modo de builder para la clave.

Contenido minimo:

```txt
AdmiLab
universidad
tipo de examen
fecha
codigo/generation_id
tabla de respuestas por position
```

Reglas:

- siempre generar archivo separado de clave;
- usar el mismo `generation_id`;
- usar la misma numeracion local;
- no incluir soluciones;
- si falta `correct_answer`, mostrar `sin clave`;
- no mostrar IDs internos ni rutas;
- nombre de archivo incluye `Clave`.

## Paso 9 - Nombres De Archivo Y Salida

Generar nombres publicos bonitos, seguros y reproducibles.

Formato:

```txt
AdmiLab_<Universidad>_<Examen>_<YYYY-MM-DD>_<suffix>.pdf
AdmiLab_<Universidad>_<Examen>_Clave_<YYYY-MM-DD>_<suffix>.pdf
```

Ejemplo:

```txt
AdmiLab_UNI_Matematica_2026-06-06_8836cd.pdf
AdmiLab_UNI_Matematica_Clave_2026-06-06_8836cd.pdf
```

Reglas:

- `suffix` sale de los primeros caracteres seguros del `generation_id`;
- remover tildes o normalizar texto para filesystem;
- reemplazar espacios por `_`;
- evitar caracteres inseguros;
- conservar tambien rutas internas reales en manifest.

Salida esperada:

```txt
data/generated/<generation_id>/
  <main_public_filename>.pdf
  <answer_key_public_filename>.pdf
  manifest.json
```

Si se mantiene compatibilidad con nombres anteriores como `exam.pdf`, debe ser
decision explicita de implementacion y quedar registrada en manifest.

## Paso 10 - Manifest

Extender el manifest sin exponer datos internos en PDFs.

Campos recomendados:

```txt
generation_id
created_at
layout_version
main_pdf_path
answer_key_pdf_path
main_pdf_public_filename
answer_key_pdf_public_filename
output_pdf_path
cover_message_source
cover_message_status
motivational_phrase_source
motivational_phrase_selected
motivational_phrase_index
selected_questions[]
warnings[]
errors[]
status
```

Reglas:

- `selected_questions[]` puede conservar `bank_question_id` y rutas internas
  porque el manifest es interno;
- el manifest debe permitir auditar que la clave corresponde al PDF principal;
- `output_pdf_path` debe seguir apuntando al PDF principal para compatibilidad;
- registrar warnings de contenido editable faltante o invalido;
- registrar version de layout para futuras migraciones.

## Paso 11 - Workbench Y Descargas

Actualizar la capa de Workbench solo lo necesario para consumir el nuevo reporte
sin convertir esta spec en frontend publico.

Reglas:

- Mostrar descarga del PDF principal.
- Mostrar descarga del PDF de clave cuando exista.
- El texto visible debe nombrar ambos archivos de forma clara.
- No volver a mostrar una opcion que sugiera clave embebida dentro del PDF
  principal.
- Si se conserva temporalmente `include_answer_key` por compatibilidad interna,
  debe quedar ignorado por el builder publico y no debe cambiar el resultado
  principal.

## Paso 12 - Tests Automatizados

Cubrir como minimo:

- nombres de archivo;
- carga de mensaje de portada;
- carga de frases motivacionales;
- seleccion reproducible de frase;
- metadata visible sin IDs ni rutas;
- numeracion local;
- PDF principal sin clave;
- PDF de clave separado;
- ambos PDFs con mismo `generation_id`;
- manifest con ambos outputs;
- Workbench expone ambos archivos para descarga cuando el reporte los trae;
- decisiones de layout para columna simple, doble columna y pagina completa;
- no deformar aspect ratio;
- no cortar preguntas entre paginas cuando sea verificable por estructura.

Los tests no deben depender de un banco real grande. Usar fixtures temporales con
imagenes pequenas y casos sinteticos para tamanos extremos.

## Paso 13 - Verificacion Manual

Generar al menos un perfil completo UNI disponible, abrir ambos PDFs y confirmar:

- A4 vertical;
- portada sobria;
- identidad AdmiLab visible;
- preguntas en dos columnas;
- encabezados de metadata legibles;
- numeracion coincide con clave;
- PDF principal no tiene respuestas;
- clave separada tiene respuestas;
- no aparecen rutas ni IDs internos;
- nombres de archivo son presentables;
- impresion o vista previa no corta preguntas de forma evidente.

## Restricciones

- No cambiar reglas de seleccion de preguntas de `004d` salvo adaptacion minima
  para construir el documento publico.
- No usar preguntas `pending`, `rejected`, `needs_fix`, inactivas o con licencia
  restringida.
- No introducir soluciones.
- No introducir marca de agua.
- No introducir Telegram, pagos, creditos ni limites comerciales.
- No mostrar numero original de pregunta.
- No exponer banco completo ni listados de preguntas.
- No introducir frameworks pesados para frontend.
- Justificar cualquier dependencia nueva de PDF o layout antes de agregarla.
