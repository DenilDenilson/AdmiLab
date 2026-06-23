# AGENTS.md

## Proposito De Este Archivo

Este archivo define las reglas de trabajo para cualquier agente de IA, asistente
de programacion o herramienta automatizada que colabore en este proyecto.

El objetivo es mantener AdmiLab enfocado en su vision original: construir un banco
revisado de preguntas de admision y convertirlo en simulacros personalizados en PDF.

---

## Proyecto

**AdmiLab** es una plataforma para generar simulacros personalizados de admision
universitaria a partir de un banco de preguntas clasificado por universidad, curso,
tema, subtema y dificultad.

El producto inicial esta enfocado en estudiantes preuniversitarios de Peru,
empezando especialmente por admision UNI.

El usuario final podra elegir temas que ya estudio y recibir un **PDF personalizado**
con preguntas seleccionadas desde el banco aprobado.

---

## Idea Central Del Producto

AdmiLab no es un LMS.

AdmiLab no es un CRM educativo.

AdmiLab no es una academia virtual.

AdmiLab no es una app para resolver cuestionarios en linea.

AdmiLab es:

> Un motor de generacion de simulacros personalizados por temas.

Todo cambio debe ayudar a uno de estos objetivos:

1. Importar preguntas candidatas.
2. Revisar preguntas.
3. Construir el banco aprobado.
4. Generar simulacros PDF.
5. Entregar simulacros al estudiante.
6. Monetizar sin desviar el producto.

---

## Decision De Entrada Del Sistema

El MVP de AdmiLab asume que la extraccion visual inicial y la clasificacion sugerida
se obtienen mediante un paquete generado externamente con ChatGPT.

Flujo de entrada:

~~~txt
PDF fuente
-> ChatGPT externo extrae imagenes y sugiere clasificacion
-> ZIP con images/ + questions.json
-> AdmiLab importa el paquete
~~~

AdmiLab no recibe como entrada principal un PDF para segmentarlo internamente. La
entrada operativa del MVP es un ZIP curado que contiene imagenes de preguntas y
metadata sugerida.

---

## Flujo Principal Del Sistema

El sistema tiene dos flujos separados.

### Flujo Interno Para Construir El Banco

~~~txt
PDF fuente
-> paquete ChatGPT
-> importacion en AdmiLab
-> candidato pending
-> revision humana
-> pregunta approved
-> banco aprobado
~~~

### Flujo Externo Para El Cliente

~~~txt
Usuario elige universidad, cursos, temas y cantidad
-> sistema selecciona preguntas approved
-> sistema genera simulacro PDF
-> sistema registra consumo de credito
-> sistema entrega el PDF al estudiante
~~~

---

## Regla Principal De Calidad

El banco de preguntas aprobado nunca debe construirse de forma totalmente automatica.

ChatGPT puede ayudar a:

- recortar preguntas como imagenes;
- sugerir curso;
- sugerir tema;
- sugerir subtema;
- sugerir dificultad;
- sugerir respuesta correcta;
- explicar la clasificacion.

Pero toda pregunta debe entrar a AdmiLab como:

~~~txt
review_status: pending
~~~

Flujo correcto:

~~~txt
paquete ChatGPT -> candidato pending -> revision humana -> approved
~~~

Flujo prohibido:

~~~txt
paquete ChatGPT -> banco approved sin revision
~~~

---

## Paquete De Importacion

El importador debe trabajar con ZIP.

Estructura esperada:

~~~txt
package.zip
  images/
    q001.png
    q002.png
    q003.png
  questions.json
~~~

Opcional:

~~~txt
  source.pdf
  notes.md
~~~

Reglas:

- Preferir ZIP sobre RAR.
- No confiar ciegamente en `questions.json`.
- Validar que cada `image_filename` exista.
- Validar que cada imagen pueda abrirse.
- Validar que no haya rutas peligrosas dentro del ZIP.
- Registrar errores de importacion.
- Permitir reporte claro de preguntas validas e invalidas.

---

## Contrato De questions.json

`questions.json` debe contener:

~~~txt
package_version
document
questions[]
~~~

Campos esperados en `document`:

~~~txt
source_name
source_type
university
license_status
notes
~~~

Campos esperados por pregunta:

~~~txt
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
~~~

Reglas:

- `external_id` identifica la pregunta dentro del paquete.
- `question_number` conserva el numero original si existe.
- `question_year` conserva el anio de la pregunta si se conoce.
- `exam_period` conserva el periodo si se conoce.
- `image_filename` apunta a la imagen recortada dentro del ZIP.
- `review_status` debe ser `pending` al importar.
- `course`, `topic` y `subtopic` deben validarse contra taxonomia.
- `correct_answer` puede ser `null`.
- `statement`, `alternatives` y `solution` son auxiliares.
- La imagen es la fuente principal de la pregunta.

---

## Decision Sobre Las Preguntas

Muchas preguntas de admision tienen formulas, graficos, tablas, diagramas o formatos
visuales dificiles de reconstruir solo con texto.

Por eso, la representacion principal de una pregunta sera una **imagen recortada
completa**.

La imagen debe incluir:

- numero de pregunta;
- enunciado;
- formulas;
- graficos;
- tablas;
- diagramas;
- alternativas;
- cualquier elemento visual necesario para resolver la pregunta.

El texto sugerido, OCR o transcripcion parcial es auxiliar y puede servir para:

- busqueda;
- clasificacion;
- revision humana;
- generacion de indices;
- futura deteccion de duplicados.

No asumir que el texto auxiliar es la fuente final de verdad.

---

## Taxonomia

La IA no debe inventar cursos, temas ni subtemas libremente.

Toda clasificacion debe basarse en archivos de taxonomia definidos en el repositorio.

Archivo inicial esperado:

~~~txt
taxonomy/
  uni.yaml
~~~

Hasta que se agreguen más universidades

La taxonomia debe actuar como fuente de verdad para:

- cursos;
- temas;
- subtemas;
- etiquetas;
- equivalencias futuras.

Si una pregunta no encaja claramente en la taxonomia, debe quedar como dudosa y
pasar a revision humana.

Ejemplo:

~~~json
{
  "course": null,
  "topic": null,
  "subtopic": null,
  "classification_confidence": 0.35,
  "flags": ["classification_uncertain"]
}
~~~

---

## Estados De Revision

Estados validos:

~~~txt
pending
approved
rejected
needs_fix
~~~

Significado:

- `pending`: importada, pero aun no revisada.
- `approved`: revisada y lista para entrar al banco.
- `rejected`: no debe usarse.
- `needs_fix`: requiere correccion antes de aprobar.

No generar simulacros con preguntas que no esten en estado `approved`.

---

## Revision Humana

Streamlit sera la interfaz interna inicial para revision.

La herramienta de revision debe permitir como minimo:

- ver la imagen completa de la pregunta;
- ver metadata sugerida;
- editar curso;
- editar tema;
- editar subtema;
- editar dificultad;
- editar respuesta correcta;
- editar notas;
- reemplazar la imagen por una nueva;
- aprobar;
- rechazar;
- marcar como `needs_fix`.

Cuando se reemplace una imagen, se debe conservar trazabilidad:

~~~txt
original_image_path
current_image_path
replacement_reason
updated_at
~~~

La revision humana es una etapa central del producto, no una formalidad.

---

## Banco De Preguntas

Solo preguntas `approved` entran al banco usable para simulacros.

SQLite sera la base inicial.

Campos minimos recomendados:

~~~txt
id
source
university
question_year
exam_period
course
topic
subtopic
difficulty
correct_answer
image_path
statement
alternatives
solution
review_status
reviewed_at
reviewed_by
license_status
created_at
updated_at
~~~

El banco debe permitir filtrar por:

- universidad;
- curso;
- tema;
- subtema;
- dificultad;
- fuente;
- anio;
- periodo;
- disponibilidad de respuesta correcta.

---

## Generacion De Simulacros PDF

El generador de PDF debe permitir producir simulacros personalizados segun filtros:

- universidad;
- curso;
- tema;
- subtema;
- dificultad;
- cantidad de preguntas;
- disponibilidad de clave de respuestas.

El PDF generado debe incluir:

- preguntas seleccionadas como imagenes;
- codigo unico de generacion;
- marca de agua;
- informacion del usuario o alias cuando aplique;
- fecha de generacion;
- clave de respuestas si el usuario la solicita o el plan lo permite.

El PDF no debe exponer el banco completo ni rutas internas.

---

## Telegram Bot

Telegram sera usado principalmente como canal de pedido y entrega.

Flujo esperado:

~~~txt
/start
-> elegir universidad
-> elegir cursos
-> elegir temas
-> elegir cantidad de preguntas
-> confirmar generacion
-> descontar credito
-> recibir PDF
~~~

El bot no tiene que ser un sistema de cuestionarios.

La experiencia principal es:

> El usuario pide un simulacro y recibe un PDF.

---

## Creditos

Modelo inicial:

~~~txt
S/ 1 -> 1 AdmiCredito -> 1 simulacro
~~~

Reglas:

1. Un simulacro generado consume creditos.
2. Registrar cada generacion.
3. Asociar cada PDF generado a un usuario o alias.
4. Agregar marca de agua o codigo unico.
5. Evitar generacion ilimitada.
6. Evitar que el usuario reconstruya el banco completo.

---

## B2B

La linea B2B no debe convertirse en un CRM educativo.

La propuesta B2B es:

> Dar a profesores o academias un motor para generar practicas, separatas y
> simulacros personalizados por tema.

Funciones compatibles:

- banco privado;
- logo institucional;
- marca de agua institucional;
- generacion de variantes;
- PDFs para salon;
- limites diarios;
- filtros por curso, tema, subtema y dificultad.

Funciones fuera de alcance inicial:

- asistencia;
- notas;
- gestion completa de alumnos;
- aula virtual;
- tareas con seguimiento;
- mensajeria interna;
- videoclases;
- reportes academicos complejos.

---

## Datos Y Estructura

Estructura inicial recomendada:

~~~txt
data/
  raw/
  imports/
    packages/
    extracted/
  candidates/
  reviewed/
  approved/
  generated/
~~~

Significado:

- `raw/`: PDFs originales.
- `imports/packages/`: ZIPs recibidos desde ChatGPT.
- `imports/extracted/`: contenido extraido de cada ZIP.
- `candidates/`: preguntas importadas todavia no aprobadas.
- `reviewed/`: preguntas revisadas, corregidas o rechazadas.
- `approved/`: preguntas aprobadas para el banco.
- `generated/`: simulacros PDF generados.

No mezclar datos crudos con datos aprobados.

---

## Stack Inicial

~~~txt
Python
Streamlit
SQLite
Pillow
PyYAML
PyMuPDF
Telegram Bot API
~~~

No introducir frameworks pesados sin justificacion.

No migrar prematuramente a PostgreSQL, FastAPI, microservicios, frontend complejo
o app movil hasta que el MVP lo necesite.

---

## Desarrollo Guiado Por Especificaciones

Cada feature importante debe tener:

~~~txt
spec.md   -> que debe hacer
plan.md   -> como se implementara
tasks.md  -> tareas pequenas ejecutables
~~~

Flujo recomendado:

~~~txt
1. Escribir spec.md
2. Revisar alcance
3. Escribir plan.md
4. Dividir en tasks.md
5. Implementar una tarea pequena
6. Probar
7. Hacer commit
8. Continuar
~~~

No implementar features grandes sin especificacion previa.

---

## Orden Recomendado De Specs

~~~txt
001-import-chatgpt-package
002-human-review
003-question-bank
004-exam-pdf-generation
005-AdmiLab-api
006-AdmiLab-landing-page
007-telegram-bot
008-credits-system
009-b2b-generation-mode
~~~

No adelantar Telegram, creditos o B2B si todavia no existe:

~~~txt
ZIP importado -> revision humana -> banco approved -> PDF local generado
~~~

---

## Reglas Para Agentes De Implementacion

Cuando implementes codigo:

1. No hagas cambios masivos.
2. Implementa una tarea a la vez.
3. Mantén funciones pequenas.
4. Usa nombres explicitos.
5. Valida entradas externas.
6. No confies ciegamente en `questions.json`.
7. No apruebes automaticamente.
8. No inventes taxonomia.
9. No elimines datos importados sin confirmacion.
10. No cambies la estructura del proyecto sin actualizar documentacion.
11. No introduzcas dependencias nuevas sin justificarlo.
12. No construyas Telegram antes de poder generar PDF localmente.

---

## Reglas De Importacion

El importador debe:

- validar el ZIP;
- validar `questions.json`;
- validar imagenes;
- calcular hash de cada imagen;
- copiar artefactos a ubicacion interna;
- crear candidatos `pending`;
- detectar duplicados cuando sea razonable;
- generar reporte de importacion;
- preservar errores y warnings por pregunta.

Un error en una pregunta no debe destruir necesariamente todo el paquete. El
importador debe reportar que se pudo importar y que requiere correccion.

---

## Reglas Legales

No asumir que todo PDF puede usarse comercialmente.

Cada pregunta debe preservar metadata de fuente.

Campos recomendados:

~~~txt
source_name
source_type
source_path
source_url
institution
question_year
exam_period
license_status
notes
~~~

Estados posibles de licencia:

~~~txt
unknown
own
authorized
public_reference
needs_review
restricted
~~~

Si el estado legal es dudoso, no usar en produccion comercial hasta revision.

---

## Reglas Anti-Extraccion Del Banco

El sistema debe evitar que un usuario reconstruya el banco completo.

Medidas recomendadas:

- creditos;
- limites diarios;
- PDFs personalizados;
- marca de agua;
- codigo unico;
- seleccion aleatoria;
- no permitir elegir IDs exactos de preguntas;
- no exponer listados completos del banco;
- no permitir descargas masivas.

---

## Que No Hacer

No hacer esto:

- Convertir AdmiLab en LMS.
- Convertir AdmiLab en CRM.
- Crear app movil prematuramente.
- Crear frontend complejo antes del pipeline interno.
- Crear Telegram bot antes de generar PDFs localmente.
- Guardar preguntas aprobadas sin revision.
- Clasificar temas fuera de la taxonomia.
- Usar preguntas `pending` para simulacros.
- Exponer el banco completo.
- Implementar pagos antes de validar generacion de PDFs.
- Introducir arquitectura compleja sin necesidad.
- Construir features B2B genericas de gestion academica.

---

## Que Si Hacer

Si hacer esto:

- Construir el importador ZIP primero.
- Validar metadata.
- Guardar artefactos intermedios.
- Revisar manualmente.
- Permitir reemplazo de imagen.
- Usar imagenes recortadas como representacion principal.
- Clasificar con taxonomia controlada.
- Construir banco SQLite.
- Generar PDFs simples primero.
- Probar con paquetes reales.
- Mantener trazabilidad de fuente.
- Mantener el producto enfocado.
- Documentar decisiones importantes.

---

## Estado Inicial Del Proyecto

~~~txt
Etapa: proyecto nuevo basado en importacion de paquetes ChatGPT
Specs completadas: ninguna
Prioridad: 001-import-chatgpt-package
Canal publico inicial: Telegram
Formato principal de entrega: PDF
Monetizacion inicial: AdmiCreditos
Base de datos inicial: SQLite
Interfaz interna inicial: Streamlit
~~~

---

## Estilo de commits para Spec Driven Development

Este proyecto sigue un flujo de trabajo basado en **Spec Driven Development**. El trabajo debe organizarse por spec, usando una rama dedicada para cada spec y commits separados por cada task completada.

### Ramas por spec

Crea una rama por cada spec que se vaya a implementar.

La rama debe usar el nombre de la spec, en formato `kebab-case` cuando sea necesario.

Formato recomendado:

```text
spec/<nombre-de-la-spec>
```

Ejemplos:

```text
spec/authentication-flow
spec/payment-retry-policy
spec/checkout-shipping-rules
spec/user-profile-settings
```

Todo el trabajo relacionado con una spec debe realizarse dentro de su rama correspondiente. Evita mezclar cambios de múltiples specs en una misma rama.

### Granularidad de commits

Usa esta regla:

> Una task completada de la spec = un commit.

Cada commit debe representar una task completa, verificable y asociada a la especificación correspondiente. Evita incluir trabajo parcial, cambios no relacionados o múltiples tasks de la spec en un mismo commit.

Los commits temporales locales están permitidos durante el desarrollo, pero antes de abrir un PR se debe limpiar el historial con `rebase` o `squash` para que el historial final mantenga la estructura de **una task por commit**.

### Formato del mensaje de commit

Usa el siguiente formato:

```text
<tipo>(<spec>/<task-id>): <resultado completado>
```

Ejemplos:

```text
feat(auth/T-003): agregar validación de login por email
test(payments/T-007): cubrir escenarios de reintento de pago fallido
fix(checkout/T-012): evitar aplicación duplicada de descuentos
refactor(cart/T-015): extraer lógica de cálculo del total del carrito
```

### Tipos de commit recomendados

Usa estos tipos de commit:

```text
spec      cambios en la especificación
feat      implementación de una nueva funcionalidad o comportamiento
fix       corrección de un comportamiento incorrecto
test      pruebas relacionadas con una task de la spec
refactor  mejora interna sin cambiar el comportamiento
docs      cambios de documentación
chore     cambios de setup, tooling, dependencias o mantenimiento
```

### Cuerpo del commit

Cuando sea útil, incluye un cuerpo en el commit con detalles de la spec, la task, el comportamiento y la validación:

```text
<tipo>(<spec>/<task-id>): <resultado completado>

Spec: <ruta o nombre de la spec>
Task: <ID de la task>

Comportamiento:
- <comportamiento implementado o modificado>
- <caso relevante cubierto>

Validación:
- <tests agregados o actualizados>
- <comando o método usado para verificar>
```

Ejemplo:

```text
feat(checkout/T-018): calcular costo de envío por región

Spec: specs/checkout.md
Task: T-018

Comportamiento:
- Calcula el costo de envío según la región de destino
- Aplica envío gratuito cuando el subtotal supera el umbral configurado

Validación:
- Se agregaron tests unitarios para reglas de envío regional
- Se cubrió el caso límite del umbral de envío gratuito
```

### Reglas

No uses mensajes vagos como:

```text
wip
fix stuff
changes
partial implementation
```

No mezcles múltiples tasks no relacionadas en un mismo commit.

No mezcles múltiples specs en una misma rama.

No cierres una task con un commit si todavía no se puede validar el comportamiento esperado.

Antes de abrir un PR, verifica que se cumpla lo siguiente:

```text
1 spec = 1 rama
1 task completada = 1 commit
```

---

## Recordatorio Final

Antes de implementar algo, recordar:

> AdmiLab no vende "un monton de preguntas".
> AdmiLab vende la capacidad de generar simulacros personalizados por temas.

El banco de preguntas es el insumo.

El producto real es el motor que convierte ese banco en practica precisa para el
estudiante.
