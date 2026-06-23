# 004e-improvement-pdf - Spec

## Objetivo

Convertir el PDF generado por AdmiLab en un entregable publico, imprimible y
presentable para estudiantes, manteniendo el foco del producto:

```txt
banco aprobado
-> seleccion por perfil completo
-> simulacro PDF imprimible
```

La spec `004d-dynamic-exam-pdf-selection` dejo funcional el selector dinamico y
la generacion PDF. Esta spec mejora la experiencia del PDF como producto final:
portada clara, identidad AdmiLab sobria, paginas A4 verticales, preguntas en dos
columnas y clave de respuestas en PDF separado.

Esta spec no cambia la seleccion de preguntas ni la logica de perfiles. El
trabajo se concentra en presentacion, estructura de salida, nombres de archivos,
contenido editable y reglas visibles del PDF.

## Por Que Existe

El PDF actual cumple la funcion tecnica de demostrar que AdmiLab puede generar
simulacros desde el banco aprobado, pero todavia se siente como un artefacto
interno.

Para que AdmiLab pueda validar su valor con estudiantes y operadores, el PDF debe
sentirse como el producto entregable:

- facil de imprimir;
- sobrio y legible;
- claramente identificado como AdmiLab;
- sin parecer un examen oficial;
- sin exponer IDs, rutas ni metadata interna;
- vinculado a una clave separada mediante el mismo codigo de generacion.

El resultado debe ayudar a vender la capacidad de generar practica precisa por
temas, no un listado masivo de preguntas.

## Usuarios

- Estudiante: recibe un simulacro imprimible, entiende que fue generado por
  AdmiLab y puede resolverlo sin distracciones tecnicas.
- Operador interno: genera PDFs publicables desde perfiles completos y puede
  revisar rapidamente portada, preguntas y clave.
- Responsable de producto: controla el tono de portada, novedades y frases
  motivacionales sin tocar codigo.
- Desarrollador del MVP: implementa un layout PDF predecible, testeable y
  separado de la seleccion dinamica ya existente.

## Historias De Usuario

- Como estudiante, quiero recibir un PDF A4 vertical que pueda imprimir sin
  ajustes raros.
- Como estudiante, quiero ver preguntas ordenadas con numeracion local `1, 2,
  3...` para empatar con la clave de respuestas.
- Como estudiante, quiero que cada pregunta conserve su imagen completa y su
  proporcion original.
- Como estudiante, quiero recibir la clave de respuestas en un PDF separado para
  no verla mientras resuelvo el simulacro.
- Como operador, quiero que el PDF principal muestre portada, identidad AdmiLab,
  resumen del simulacro y codigo de generacion.
- Como operador, quiero que cada pregunta muestre metadata limpia como
  `1. Aritmetica · Conjuntos · UNI 2023-I`.
- Como responsable de producto, quiero editar el mensaje de portada y frases
  motivacionales desde archivos de contenido.
- Como desarrollador, quiero que ambos PDFs compartan `generation_id` y queden
  registrados en el manifest interno.

## Alcance

Incluye:

- PDF principal pensado para impresion.
- Tamano A4 vertical siempre.
- Preguntas en dos columnas.
- Layout tipo flujo:
  - llenar columna izquierda;
  - luego columna derecha;
  - luego nueva pagina.
- Conservacion del aspect ratio de cada pregunta.
- Preguntas normales ocupando una columna.
- Preguntas muy grandes, muy anchas o muy altas ocupando ambas columnas o una
  pagina completa segun reglas definidas.
- Separacion visual ligera por pregunta:
  - numero AdmiLab;
  - metadata visible;
  - linea fina.
- Numeracion local AdmiLab `1, 2, 3...`.
- Metadata visible por pregunta en formato humano.
- Ocultar numero original de pregunta en el PDF principal.
- Mostrar topic como tema visible, pero no mostrar subtopic por defecto para no
  saturar la linea de pregunta.
- Ocultar rutas, IDs internos, metadata tecnica y topic ids crudos.
- Clave de respuestas siempre en PDF separado.
- Vincular PDF principal y PDF de clave por el mismo `generation_id`.
- El PDF principal nunca debe embeber la clave, incluso si un request antiguo
  trae `include_answer_key`.
- Identidad AdmiLab clara, visible, sobria y minimalista.
- Paleta sobria: negro, gris y verde academico controlado.
- Portada de una columna con contenido editorial editable.
- Archivo editable de mensaje de portada:
  `content/pdf_cover_message.md`.
- Archivo editable de frases motivacionales:
  `content/pdf_motivational_phrases.yaml`.
- Seleccion random de frase motivacional reproducible con seed o
  `generation_id`.
- Nombres de archivo publicables con fecha y sufijo corto del `generation_id`.
- Manifest interno actualizado para registrar ambos PDFs y contenido usado.
- Tests y verificacion manual del layout publico.

## Fuera De Alcance

No incluye:

- Cambiar perfiles de examen ni cuotas de `004d`.
- Practicas de cantidad variable; por ahora solo perfiles completos.
- Soluciones explicadas, ahora o a futuro dentro de esta linea de producto.
- Marca de agua.
- Anti-extraccion fuerte dentro del PDF.
- Telegram bot.
- Pagos.
- Creditos.
- Landing page real.
- Limitacion comercial de generaciones.
- App movil.
- LMS, CRM, aula virtual o quiz online.
- Imitar visualmente examenes oficiales.
- Mostrar numero original de pregunta.
- Mostrar rutas internas, IDs de banco, hashes, nombres crudos de imagen,
  topic ids o subtopic ids.

## Flujo Principal

1. El operador genera un simulacro desde el flujo dinamico existente de `004d`.
2. El sistema selecciona preguntas aprobadas y activas segun el perfil completo.
3. El sistema crea un `generation_id`.
4. El sistema arma el PDF principal con portada y preguntas.
5. El sistema arma un PDF separado de clave de respuestas.
6. Ambos PDFs usan el mismo `generation_id`.
7. El sistema escribe manifest interno con rutas de salida, nombres publicos,
   contenido editorial usado y preguntas seleccionadas.
8. El operador puede abrir e imprimir el PDF principal sin depender de
   informacion interna.

## PDF Principal

El PDF principal debe ser el documento que recibe el estudiante para resolver.

Reglas:

- Formato A4 vertical.
- Margenes consistentes para impresion domestica.
- Portada en una columna.
- Cuerpo de preguntas en dos columnas.
- Las preguntas se insertan como imagenes completas.
- Cada imagen conserva aspect ratio.
- El texto OCR o transcripcion auxiliar no reemplaza la imagen.
- No incluye clave de respuestas.
- No incluye soluciones.
- No incluye marca de agua por ahora.
- No usa elementos visuales que imiten una institucion oficial.

## Portada

La portada debe ser sobria, clara y de una columna. Debe incluir:

- universidad;
- tipo de examen;
- cursos;
- tema o rango resumido sin saturar;
- numero de preguntas;
- fecha de generacion;
- alias cuando exista;
- codigo o `generation_id`;
- web `AdmiLab.pe`;
- mensaje humano de producto;
- bloque de novedades o comunicacion;
- frase motivacional opcional seleccionada de forma reproducible.

El mensaje humano de producto debe vivir en:

```txt
content/pdf_cover_message.md
```

El archivo debe permitir que el responsable de producto ajuste el texto sin
editar codigo. La implementacion debe definir un fallback sobrio si el archivo no
existe o esta vacio, pero debe reportar warning interno.

## Frases Motivacionales

Las frases motivacionales deben vivir en:

```txt
content/pdf_motivational_phrases.yaml
```

Reglas:

- El archivo contiene una lista editable de frases cortas.
- La frase seleccionada debe ser random pero reproducible con `generation_id` o
  seed de generacion.
- Si el archivo no existe, esta vacio o es invalido, el PDF debe generarse sin
  frase y registrar warning interno.
- Las frases no deben prometer resultados de admision.
- Las frases deben mantener tono humano, sobrio y academico.

## Layout De Preguntas

El cuerpo del PDF debe usar dos columnas en A4 vertical.

Reglas:

- El flujo llena primero la columna izquierda.
- Luego llena la columna derecha.
- Luego crea una nueva pagina y repite.
- Cada pregunta normal ocupa una columna.
- Cada pregunta muestra encabezado liviano con numero y metadata.
- Una linea fina separa encabezado e imagen o separa bloques de pregunta.
- Si una pregunta no cabe razonablemente en una columna, puede ocupar ambas
  columnas.
- Si una pregunta es demasiado alta o compleja para dos columnas, puede ocupar
  una pagina completa.
- La decision de columna, doble columna o pagina completa debe ser determinista
  para una misma imagen y configuracion.
- Nunca se debe deformar la imagen.
- Nunca se debe cortar una pregunta entre paginas.
- No se debe reducir una imagen hasta volverla ilegible solo para forzarla en
  una columna.

## Metadata Visible Por Pregunta

Formato objetivo:

```txt
1. Aritmetica · Conjuntos · UNI 2023-I
```

Reglas:

- El primer numero es la numeracion local AdmiLab.
- La numeracion empieza en `1` y sigue el orden del simulacro.
- La clave usa la misma numeracion.
- Debe usarse nombre humano de curso y topic cuando exista.
- El subtopic queda fuera del encabezado publico por defecto; puede quedar en
  manifest interno o en una spec futura si se decide mostrarlo.
- La universidad debe mostrarse como etiqueta humana.
- El anio y periodo se muestran solo cuando existan.
- No se muestra el numero original de pregunta.
- No se muestran IDs internos, topic ids crudos, rutas, hashes ni nombres de
  archivo internos.
- Si falta metadata no critica, el encabezado debe degradar de forma limpia sin
  mostrar `None`, `null` ni placeholders tecnicos.

## PDF De Clave

La clave de respuestas siempre debe generarse como PDF separado.

Reglas:

- Usa el mismo `generation_id` que el PDF principal.
- Usa la misma numeracion local AdmiLab.
- No incluye soluciones.
- No incluye imagenes de preguntas salvo que una decision futura lo redefina en
  otra spec.
- Debe ser imprimible y sobria.
- Puede incluir portada breve o encabezado con:
  - AdmiLab;
  - universidad;
  - tipo de examen;
  - fecha;
  - codigo.
- Si una pregunta no tiene respuesta correcta, debe mostrarse como `sin clave` o
  texto equivalente definido por producto.

## Nombres De Archivo

Los archivos generados deben tener nombres publicables, claros y sin IDs largos.

Ejemplos:

```txt
AdmiLab_UNI_Matematica_2026-06-06_8836cd.pdf
AdmiLab_UNI_Matematica_Clave_2026-06-06_8836cd.pdf
```

Reglas:

- Incluir `AdmiLab`.
- Incluir universidad en formato humano corto.
- Incluir tipo de examen o area principal en formato seguro para archivo.
- Incluir fecha `YYYY-MM-DD`.
- Incluir sufijo corto del `generation_id`.
- El PDF de clave debe incluir `Clave`.
- Evitar espacios, tildes y caracteres inseguros en nombres de archivo.
- No exponer IDs internos de banco ni rutas.

## Identidad Visual

AdmiLab debe verse claro sin parecer examen oficial.

Reglas:

- Marca `AdmiLab` visible en portada y encabezados/pies discretos.
- Web `AdmiLab.pe` visible en portada.
- Paleta sobria:
  - negro;
  - grises;
  - verde academico controlado.
- Tipografia legible para impresion.
- Uso moderado de lineas finas y separadores.
- No usar escudos, sellos, composiciones o lenguaje que sugieran documento
  oficial de una universidad.

## Manifest Interno

El manifest debe registrar informacion interna suficiente para trazabilidad sin
exponerla en el PDF visible.

Debe incluir o actualizar:

```txt
generation_id
created_at
exam_profile
university
exam_type
alias
question_count_selected
main_pdf_path
answer_key_pdf_path
main_pdf_public_filename
answer_key_pdf_public_filename
output_pdf_path
cover_message_source
motivational_phrase_source
motivational_phrase_selected
layout_version
selected_questions[]
warnings[]
errors[]
status
```

Cada pregunta puede conservar internamente IDs y rutas necesarias para auditoria,
pero esos datos no deben aparecer en PDFs publicos.

Compatibilidad:

- `output_pdf_path` debe seguir apuntando al PDF principal para no romper flujos
  existentes.
- La clave separada debe registrarse adicionalmente como `answer_key_pdf_path`.
- Workbench debe mostrar descarga para ambos archivos cuando existan.

## Criterios De Aceptacion

- El PDF principal se genera en A4 vertical.
- El cuerpo usa dos columnas con flujo izquierda, derecha y nueva pagina.
- Las imagenes conservan aspect ratio.
- Preguntas normales ocupan una columna.
- Preguntas grandes pueden ocupar ambas columnas o pagina completa sin cortarse.
- Cada pregunta muestra numero AdmiLab, metadata humana y separacion ligera.
- La numeracion visible empieza en `1` y coincide con la clave.
- El PDF principal no muestra clave de respuestas.
- La clave se genera siempre como PDF separado.
- Ambos PDFs comparten `generation_id`.
- El PDF principal no muestra numero original de pregunta.
- El PDF principal no embebe clave de respuestas aunque exista
  `include_answer_key` en requests antiguos.
- Ningun PDF publico muestra rutas, IDs internos, hashes ni topic ids crudos.
- La portada incluye universidad, tipo de examen, cursos, resumen de temas,
  numero de preguntas, fecha, alias cuando exista, codigo, `AdmiLab.pe`,
  mensaje de producto y bloque de novedades/comunicacion.
- El mensaje de portada se carga desde `content/pdf_cover_message.md` cuando
  existe.
- La frase motivacional se carga desde `content/pdf_motivational_phrases.yaml`
  y se selecciona de forma reproducible.
- Los nombres de archivo siguen el formato publicable definido.
- El manifest registra ambos PDFs y el contenido editorial usado.
- No se implementan soluciones, marca de agua, Telegram, pagos, creditos,
  landing page real ni limitaciones comerciales en esta spec.
