# AdmiLab

**AdmiLab** es una plataforma para generar simulacros personalizados de admisión universitaria a partir de un banco de preguntas clasificado por universidad, curso, tema, subtema y dificultad.

El objetivo inicial es ayudar a estudiantes preuniversitarios —empezando por Perú, especialmente UNI a practicar exactamente los temas que ya estudiaron mediante simulacros en PDF generados automáticamente.

> El producto central no es un LMS, no es un CRM educativo y no es una academia virtual genérica.  
> El producto central es un motor de generación de simulacros personalizados por temas.

---

## Visión

Los estudiantes que se preparan para exámenes de admisión suelen tener acceso a muchos PDFs, solucionarios, libros y exámenes pasados, pero el material está disperso, desordenado y no siempre se adapta a su avance real.

AdmiLab busca resolver ese problema permitiendo que el estudiante diga:

> “Ya estudié cinemática, dinámica, funciones y enlace químico. Genérame un simulacro con preguntas de esos temas.”

Y el sistema genere un PDF listo para practicar.

---

## Problema

En la preparación preuniversitaria tradicional:

- El material está en PDFs grandes y difíciles de filtrar.
- Los estudiantes practican exámenes completos aunque todavía no hayan estudiado todos los temas.
- Es difícil encontrar preguntas de admisión específicas por tema.
- Los bancos de preguntas suelen estar desordenados o sin metadata útil.

---

## Propuesta

AdmiLab propone construir un sistema que permita desde:

Tratamiento previo manual:
-> Desde pdf fuente ChatGPT externo extrae imágenes y sugiere clasificación en un zip

El sistema: 
1. ZIP con images/ + questions.json
2. AdmiLab importa paquete
3. Revisión humana en Streamlit
4. Banco aprobado
5. Generación de simulacros PDF
6. Entrega por Telegram

La extracción y clasificación existe por IA, pero ocurren antes de entrar a AdmiLab como paquete curado.

---


## Producto para estudiantes

El estudiante podrá:

- Elegir universidad objetivo.
- Elegir cursos.
- Elegir temas y subtemas.
- Elegir número de preguntas.
- Elegir si desea solucionario.
- Generar un PDF personalizado.
- Recibir el PDF por Telegram.

Ejemplo de uso:

~~~txt
Universidad: UNI
Cursos: Física, Álgebra, Química
Temas:
  - Física: Cinemática, Dinámica
  - Álgebra: Funciones
  - Química: Enlace químico
Cantidad: 30 preguntas
Formato: PDF con clave de respuestas
~~~

Resultado:

~~~txt
Simulacro personalizado en PDF
~~~

---

## Producto para profesores o academias

En una etapa posterior, AdmiLab también podrá servir como herramienta para profesores y academias.

La propuesta B2B no es vender un CRM educativo, sino una herramienta de producción académica:

> “Genera prácticas, separatas y simulacros personalizados por tema en minutos.”

Funciones posibles:

- Banco de preguntas privado.
- Generación de separatas.
- Generación de simulacros.
- Variantes A/B/C.
- Solucionario separado.
- PDFs con logo de la academia.
- Marca de agua institucional.
- Filtros por curso, tema, subtema y dificultad.

---

## Modelo de monetización

### Créditos

El usuario compra créditos para generar PDFs.

~~~txt
S/ 1  → 1 AdmiCrédito → 1 simulacro
~~~

### B2B

Academias pagan por usar el motor de generación de PDFs con banco propio o marca personalizada.

Pagan un monto por salón y cantidad de simulacros generados

~~~txt
S/ 500  → 1 Salón → 3 simulacros x día
~~~

---

## Paquete De Importación

AdmiLab debe importar paquetes ZIP generados externamente.

Estructura esperada:

```txt
package.zip
  images/
    q001.png
    q002.png
    q003.png
  questions.json
```

Opcionalmente:

```txt
  source.pdf
  notes.md
```

No se recomienda RAR para el MVP. ZIP es preferible porque Python lo soporta de forma nativa.

---

## Contrato De questions.json

Ejemplo mínimo:

```json
{
  "package_version": "1.0",
  "document": {
    "source_name": "SO_UNI_FQ_26-II.pdf",
    "source_type": "exam_pdf",
    "university": "uni",
    "license_status": "needs_review",
    "notes": null
  },
  "questions": [
    {
      "external_id": "q001",
      "question_number": 1,
      "question_year": "2020",
      "exam_period": "ii",
      "image_filename": "images/q001.png",
      "course": "fisica",
      "topic": "electrodinamica",
      "subtopic": "energia_electrica",
      "difficulty": "medium",
      "correct_answer": "D",
      "statement": null,
      "alternatives": null,
      "solution": null,
      "extraction_confidence": 0.95,
      "classification_confidence": 0.82,
      "classification_reason": "La pregunta usa potencia, tiempo y costo por kWh.",
      "review_status": "pending",
      "flags": []
    }
  ]
}
```

Reglas:

- `image_filename` debe apuntar a una imagen existente dentro del ZIP.
- Cada imagen debe contener la pregunta completa.
- Toda pregunta importada entra como `review_status: pending`.
- La IA no debe aprobar preguntas automáticamente.
- `course`, `topic` y `subtopic` deben venir de `taxonomy/uni.yaml`.
- Si la IA no está segura, debe usar `null` y agregar un flag.
- `correct_answer` puede ser `null` si no se conoce.
- `statement`, `alternatives` y `solution` son auxiliares; la fuente principal de la pregunta es la imagen.

---

## Prompt Base Para ChatGPT

```txt
Te entregaré un PDF de preguntas de admisión UNI.

Necesito que extraigas todas las preguntas como imágenes, no como texto. Cada imagen debe contener la pregunta completa: número, enunciado, fórmulas, gráficos, tablas, diagramas, alternativas y cualquier marca visual necesaria.

Entrégame un archivo ZIP con esta estructura:

images/
  q001.png
  q002.png
  ...
questions.json

Reglas para las imágenes:
- Una imagen por pregunta.
- No reconstruyas ni redibujes la pregunta.
- Recorta desde el PDF original.
- No cortes alternativas.
- Si una pregunta continúa en otra columna o página, une los fragmentos en una sola imagen.
- Mantén el orden original de las preguntas.

Reglas para questions.json:
- Debe tener un objeto document y una lista questions.
- Cada pregunta debe referenciar su imagen con image_filename.
- Usa únicamente cursos, temas y subtemas de la taxonomía de la universidad que corresponda, te daré el archivo.
- Si no estás seguro de una categoría, usa null y agrega flags.
- Todas las preguntas deben quedar con review_status: "pending".
- No apruebes ninguna pregunta automáticamente.

Campos por pregunta:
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

Devuélveme el ZIP listo para importarlo en mi aplicación.
```

Junto con el prompt se debe entregar la taxonomía relevante desde `taxonomy/uni.yaml`.

---

## Flujo Interno De AdmiLab

### 1. Importar paquete

El usuario carga un ZIP en AdmiLab.

El importador debe:

- validar estructura del ZIP;
- leer `questions.json`;
- validar schema;
- verificar que las imágenes existan;
- validar valores contra la taxonomía;
- copiar imágenes a almacenamiento interno;
- crear candidatos `pending`;
- registrar fuente, paquete y fecha de importación;
- reportar errores sin perder información.

### 2. Revisión humana

Streamlit será la primera interfaz interna.

El revisor debe poder:

- ver la imagen completa de la pregunta;
- editar curso, tema, subtema y dificultad;
- editar respuesta correcta;
- editar notas;
- reemplazar la imagen por una nueva en casos extremos;
- marcar `approved`, `rejected` o `needs_fix`;
- guardar historial mínimo de cambios.

### 3. Banco aprobado

Solo preguntas `approved` entran al banco usable para simulacros.

El banco debe permitir filtrar por:

- universidad;
- curso;
- tema;
- subtema;
- dificultad;
- fuente;
- estado legal;
- disponibilidad de respuesta correcta.

Sincronización local actual:

```bash
PYTHONPATH=src python -m admilab.bank.bank_importer <import_id>
```

Opciones útiles:

```bash
PYTHONPATH=src python -m admilab.bank.bank_importer <import_id> \
  --data-dir data \
  --taxonomy-path taxonomy/uni.yaml \
  --db-path data/approved/question_bank.sqlite
```

El comando lee `data/reviewed/<import_id>/reviewed_candidates.json`, importa
solo preguntas `approved`, copia imágenes vigentes a `data/approved/images/`,
actualiza `data/approved/question_bank.sqlite` y escribe un reporte en
`data/approved/imports/`.

### 4. Generación de simulacros PDF

El usuario elige filtros y cantidad.

AdmiLab selecciona preguntas aprobadas y genera un PDF con:

- preguntas como imágenes;
- código único de generación;
- fecha;
- marca de agua;
- alias o identificador del usuario cuando aplique;
- clave de respuestas si corresponde.

Generación local actual:

```bash
PYTHONPATH=src python -m admilab.exams.generator \
  --university UNI \
  --course matematica \
  --topic algebra \
  --count 20 \
  --db-path data/approved/question_bank.sqlite \
  --output-dir data/generated \
  --include-answer-key
```

El comando consulta solo preguntas `approved` y `active`, excluye preguntas
`restricted`, genera `exam.pdf` y escribe `manifest.json` en
`data/generated/<generation_id>/`. El PDF no muestra rutas internas ni IDs del
banco; el manifest conserva esa trazabilidad para auditoría interna.

### 5. Telegram

Telegram será el canal público inicial.

Flujo esperado:

```txt
/start
-> elegir universidad
-> elegir cursos
-> elegir temas
-> elegir cantidad
-> confirmar generación
-> descontar crédito
-> recibir PDF
```

### 6. Créditos

Modelo inicial:

```txt
S/ 1 -> 1 AdmiCrédito -> 1 simulacro
```

Cada generación debe registrarse y consumir crédito.

---

## Estructura De Datos Propuesta

```txt
data/
  raw/
  imports/
    packages/
    extracted/
  candidates/
  reviewed/
  approved/
  generated/
```

Significado:

- `raw/`: PDFs originales.
- `imports/packages/`: ZIPs recibidos desde ChatGPT.
- `imports/extracted/`: contenido extraído de cada ZIP.
- `candidates/`: preguntas importadas todavía no aprobadas.
- `reviewed/`: preguntas revisadas o corregidas.
- `approved/`: banco aprobado.
- `generated/`: simulacros PDF generados.

---

## Stack Inicial

```txt
Python
Streamlit
SQLite
Pillow
PyYAML
PyMuPDF para generar PDFs
Telegram Bot API
```

---

## Roadmap

### 001-import-chatgpt-package

- Importar ZIP.
- Validar `questions.json`.
- Copiar imágenes.
- Crear candidatos `pending`.
- Generar reporte de importación.

### 002-human-review

- UI Streamlit para revisar candidatos.
- Editar metadata.
- Reemplazar imagen.
- Aprobar, rechazar o marcar `needs_fix`.

### 003-question-bank

- Persistir preguntas aprobadas en SQLite.
- Consultar por filtros.
- Evitar duplicados.
- Preservar fuente.

### 004-exam-pdf-generation

- Seleccionar preguntas aprobadas.
- Generar PDF personalizado.
- Agregar marca de agua, código único y clave.

### 005-telegram-bot

- Flujo de pedido por Telegram.
- Entrega de PDF.
- Historial de generación.

### 006-credits-system

- Créditos.
- Consumo por simulacro.
- Registro de pagos manuales iniciales.

---

## Reglas De Calidad

- No aprobar preguntas automáticamente.
- No generar simulacros con preguntas `pending`.
- No usar categorías fuera de la taxonomía.
- No depender del texto OCR como verdad final.
- La imagen recortada es la representación principal de la pregunta.
- Preservar fuente y licencia.
- Permitir reemplazo manual de imagen.
- Registrar cada importación.
- Registrar cada generación de PDF.
- No exponer el banco completo al usuario final.

---


## Desarrollo guiado por especificaciones

Este proyecto se desarrollará manualmente con un enfoque inspirado en Spec Driven Development.

Cada feature importante debe tener:

~~~txt
spec.md   → qué debe hacer
plan.md   → cómo se implementará
tasks.md  → tareas pequeñas ejecutables
~~~

Regla:

> No implementar features grandes sin especificación previa.

Ejemplo de flujo:

~~~txt
1. Escribir spec.md
2. Revisar alcance
3. Escribir plan.md
4. Dividir en tasks.md
5. Implementar tarea pequeña
6. Probar
7. Hacer commit
8. Continuar
~~~

---

---

## Filosofía del producto

AdmiLab no busca reemplazar el estudio.

Busca hacer que la práctica sea más precisa.

El estudiante no necesita más PDFs desordenados.  
Necesita practicar lo que ya estudió, con preguntas filtradas, organizadas y cercanas al nivel real de admisión.

La meta es convertir un banco de preguntas en una herramienta de entrenamiento personalizada.

## Licencia

Pendiente de definir.
