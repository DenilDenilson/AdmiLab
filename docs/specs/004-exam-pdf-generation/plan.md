# 004-exam-pdf-generation - Plan

## Enfoque General

Implementar un generador local de simulacros PDF sobre el banco aprobado de la
spec 003.

El enfoque MVP es simple y auditable:

- recibir filtros y cantidad;
- consultar solo preguntas activas y aprobadas del banco SQLite;
- seleccionar preguntas sin duplicados;
- componer un PDF con imagenes de preguntas;
- agregar codigo unico, fecha y marca de agua simple;
- escribir un manifest interno por generacion.

La generacion de PDF es una etapa local. No se conecta todavia con Telegram,
creditos, pagos ni una interfaz publica.

## Arquitectura Propuesta

Estructura sugerida para codigo futuro:

```txt
src/
  admilab/
    exams/
      __init__.py
      models.py
      request_validator.py
      selector.py
      pdf_builder.py
      manifest.py
      generator.py
```

Responsabilidades:

- `models.py`: define solicitud de generacion, pregunta seleccionada, resultado
  y manifest.
- `request_validator.py`: valida filtros, cantidad, flags y limites del MVP.
- `selector.py`: consulta el banco aprobado y selecciona preguntas.
- `pdf_builder.py`: compone el PDF usando imagenes y metadata.
- `manifest.py`: serializa la trazabilidad interna de la generacion.
- `generator.py`: orquesta validacion, seleccion, PDF y manifest.

La feature debe reutilizar consultas de `src/admilab/bank/` cuando existan para
evitar duplicar logica de filtros.

## Flujo Tecnico

1. Recibir una solicitud local de generacion.
2. Normalizar filtros vacios a `None`.
3. Validar `university`, `question_count`, `include_answer_key`, `alias`,
   `watermark_text` y `random_seed`.
4. Consultar el banco con filtros y defaults:

   ```txt
   review_status = approved
   bank_status = active
   ```

5. Excluir preguntas con `license_status: restricted`.
6. Verificar disponibilidad contra `question_count`.
7. Seleccionar preguntas sin repeticion.
8. Resolver y validar imagenes del banco.
9. Crear `generation_id`.
10. Crear carpeta:

   ```txt
   data/generated/<generation_id>/
   ```

11. Construir `exam.pdf`.
12. Construir `manifest.json`.
13. Devolver un reporte de generacion.

## Contrato De Entrada

Solicitud minima:

```txt
university: str
question_count: int
```

Filtros opcionales:

```txt
course: str | None
topic: str | None
subtopic: str | None
difficulty: str | None
source_name: str | None
question_year: int | None
exam_period: str | None
has_correct_answer: bool | None
```

Opciones de salida:

```txt
include_answer_key: bool
alias: str | None
watermark_text: str | None
random_seed: int | None
output_dir: str | None
```

Reglas:

- `question_count` debe ser mayor que cero.
- El MVP debe definir un limite local razonable, por ejemplo
  `max_questions_per_exam`.
- `alias` y `watermark_text` deben sanearse para no romper el PDF.
- `output_dir` por defecto debe ser `data/generated/`.
- La solicitud no debe aceptar `bank_question_id` como selector publico.

## Contrato De Salida

Reporte de generacion:

```txt
generation_id
status
started_at
finished_at
request
question_count_available
question_count_selected
output_pdf_path
manifest_path
warnings[]
errors[]
```

Estados esperados:

```txt
success
failed
```

Errores esperados:

- banco ausente;
- schema no disponible;
- filtros invalidos;
- cantidad invalida;
- preguntas insuficientes;
- imagen faltante o corrupta;
- error al escribir PDF;
- error al escribir manifest.

## Seleccion De Preguntas

La seleccion debe usar la API interna del banco o SQL parametrizado.

Reglas:

- filtrar por campos permitidos;
- aplicar siempre `active` y `approved`;
- excluir `restricted`;
- pedir mas filas de las necesarias solo si se necesita compensar imagenes
  invalidas;
- mezclar preguntas localmente con `random.Random(seed)` cuando haya seed;
- mezclar con aleatoriedad local cuando no haya seed;
- seleccionar las primeras `question_count` tras mezclar;
- conservar el orden seleccionado en el PDF y manifest.

Para el MVP no se requiere balance perfecto por dificultad, curso o tema. La
solicitud ya expresa filtros suficientemente simples.

## Composicion Del PDF

Usar PyMuPDF como motor principal de PDF.

Layout MVP:

- tamano A4 vertical;
- portada simple;
- header o footer con `generation_id`;
- fecha de generacion;
- alias o watermark si existe;
- preguntas numeradas localmente desde 1;
- imagen de pregunta escalada proporcionalmente;
- salto de pagina cuando una imagen no entra en el espacio disponible;
- pagina final de respuestas si `include_answer_key` esta activo.

La implementacion debe priorizar legibilidad:

- no recortar imagenes;
- no deformar aspect ratio;
- no sobreponer texto con imagenes;
- dejar margenes razonables;
- si una imagen es demasiado alta, escalarla para que quepa en una pagina.

## Clave De Respuestas

Si `include_answer_key` es `true`, el PDF debe agregar una seccion final:

```txt
Clave de respuestas
1. A
2. sin clave
3. D
```

Reglas:

- Si `correct_answer` es `null`, mostrar `sin clave`.
- La clave debe usar la numeracion local del PDF.
- La clave no debe mostrar IDs internos.
- Si `include_answer_key` es `false`, no escribir esta seccion.

## Manifest

Archivo:

```txt
data/generated/<generation_id>/manifest.json
```

Contenido recomendado:

```txt
generation_id
created_at
started_at
finished_at
status
request
filters
random_seed
question_count_requested
question_count_available
question_count_selected
output_pdf_path
selected_questions[]
warnings[]
errors[]
```

`selected_questions[]` puede incluir IDs internos porque el manifest no es
publico. Debe incluir suficiente informacion para reproducir y auditar la
generacion.

## Identidad De Generacion

`generation_id` debe ser unico y legible. Para el MVP:

```txt
exam_<YYYYMMDDTHHMMSSZ>_<short_random>
```

Reglas:

- Debe aparecer en el PDF.
- Debe aparecer en el manifest.
- Debe formar parte de la carpeta de salida.
- No necesita ser criptograficamente secreto en el MVP.

## Seguridad Y Anti-Extraccion

Medidas del MVP:

- no aceptar lista de IDs exactos como entrada de generacion publica;
- no exponer `bank_question_id` en el PDF;
- no escribir rutas internas en el PDF;
- limitar `question_count`;
- registrar cada generacion en manifest;
- incluir `generation_id`;
- permitir watermark con alias o texto;
- mantener seleccion aleatoria dentro de filtros.

Las reglas de creditos, limites por usuario y entrega segura quedan para specs
posteriores.

## CLI Local

Agregar un comando local minimo cuando exista implementacion:

```txt
PYTHONPATH=src venv/bin/python -m admilab.exams.generator \
  --university uni \
  --course fisica \
  --topic cinematica \
  --count 20 \
  --alias demo \
  --include-answer-key
```

El comando debe:

- imprimir resumen corto;
- devolver codigo distinto de cero si falla;
- no iniciar servidores;
- no depender de Streamlit;
- no escribir en el banco aprobado.

## Pruebas Esperadas

Unitarias:

- validacion de solicitud minima;
- rechazo de cantidad cero o negativa;
- rechazo de cantidad mayor al limite local;
- normalizacion de filtros vacios;
- seleccion reproducible con seed;
- seleccion sin duplicados;
- exclusion de `inactive`, no `approved` y `restricted`;
- manifest serializable.

Integracion:

- crear banco SQLite temporal con preguntas activas;
- generar PDF local;
- verificar que el PDF existe y tiene paginas;
- verificar que el manifest existe;
- verificar que el manifest lista las preguntas seleccionadas;
- verificar que `include_answer_key: false` no agrega pagina de clave;
- verificar que `include_answer_key: true` agrega clave;
- verificar error por preguntas insuficientes;
- verificar que el banco SQLite no se modifica.

## Dependencias

Permitidas por el stack inicial:

- Python stdlib;
- SQLite;
- Pillow;
- PyMuPDF.

No introducir frameworks pesados. No agregar ReportLab salvo justificacion futura,
porque PyMuPDF ya esta dentro del stack definido para el proyecto.

## Riesgos

- Imagenes muy altas o anchas pueden afectar legibilidad si se escalan demasiado.
- Algunos simulacros pueden quedar con pocas preguntas por filtros estrechos.
- Preguntas sin `correct_answer` generan claves incompletas.
- Watermark excesivo puede dificultar lectura si no se mantiene discreto.
- Si el banco contiene metadata legal dudosa, el PDF puede no estar listo para
  uso comercial aunque sirva para pruebas internas.

## Cierre De Feature

La feature se considera lista cuando:

- genera PDFs locales desde el banco aprobado;
- escribe manifest interno por generacion;
- usa solo preguntas activas y aprobadas;
- no modifica el banco SQLite;
- tiene tests unitarios e integracion;
- no implementa Telegram, creditos, pagos, B2B ni selector publico.
