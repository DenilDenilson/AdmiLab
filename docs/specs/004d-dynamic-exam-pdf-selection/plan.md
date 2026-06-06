# 004d-dynamic-exam-pdf-selection - Plan

## Enfoque General

Implementar una capa de perfiles de examen sobre la generacion local existente,
manteniendo la logica central testeable fuera de Streamlit.

El enfoque recomendado es:

```txt
validar taxonomia y perfiles
-> construir seleccion estructurada por universidad/examen
-> calcular disponibilidad agregada
-> seleccionar preguntas por cuotas
-> renderizar el wizard en Workbench
-> generar PDF con trazabilidad y hoja de respuestas
```

La UI Streamlit debe ser una capa fina. Las decisiones importantes deben vivir en
modelos, validadores, servicios de disponibilidad y selector para poder probarlas
sin navegador.

## Archivos Probables

Taxonomia:

```txt
taxonomy/uni.yaml
taxonomy/exam_profiles.yaml
```

Examenes:

```txt
src/admilab/exams/models.py
src/admilab/exams/request_validator.py
src/admilab/exams/selector.py
src/admilab/exams/generator.py
src/admilab/exams/manifest.py
src/admilab/exams/pdf_builder.py
```

Nuevos modulos posibles:

```txt
src/admilab/exams/profiles.py
src/admilab/exams/profile_validator.py
src/admilab/exams/topic_ranges.py
src/admilab/exams/availability.py
src/admilab/exams/quota_selector.py
```

Banco y queries:

```txt
src/admilab/bank/queries.py
src/admilab/bank/models.py
```

Workbench:

```txt
src/admilab/workbench/app.py
src/admilab/workbench/actions.py
```

Tests:

```txt
tests/
```

La implementacion final puede tocar menos archivos si la estructura actual ya
tiene puntos naturales de extension. No se debe mover codigo masivamente para
cerrar esta spec.

## Paso 1 - Revisar Estado Actual

Confirmar antes de editar:

- rama de trabajo `004d-dynamic-exam-pdf-selection`;
- specs 004, 004b y 004c implementadas o claramente disponibles como base;
- generacion local de PDF funciona con filtros actuales;
- Workbench tiene vista de generacion PDF;
- queries del banco permiten contar preguntas aprobadas y activas;
- taxonomia actual puede representar `order` por topic;
- taxonomia puede representar `order` por subtopic en cursos compuestos como
  `humanidades`;
- no se implementara Telegram, creditos, pagos, B2B, LMS ni CRM.

## Paso 2 - Contrato De `exam_profiles.yaml`

Crear o actualizar `taxonomy/exam_profiles.yaml` con estructura versionada y
validable.

Contrato recomendado:

```yaml
version: 1
universities:
  uni:
    label: "UNI"
    exams:
      matematica:
        label: "Matematica"
        exam_kind: "ordinario"
        mode: "fixed_quotas"
        courses:
          - course: "aritmetica"
            quota: 10
          - course: "humanidades"
            allocation: "topic_quotas"
            topics:
              - topic: "comunicacion_y_lengua"
                quota: 5
```

Reglas de validacion:

- `version` obligatorio.
- `universities` obligatorio.
- cada universidad debe existir en taxonomia.
- cada examen debe tener `label`, `exam_kind`, `mode`.
- `mode` valido:
  - `fixed_quotas`.
- `fixed_quotas` requiere lista de cursos con cuota positiva.
- una entrada de curso puede usar cuota directa por curso o cuotas por topic;
- cuotas por topic requieren que cada topic exista bajo ese curso;
- cada curso referenciado debe existir en taxonomia.
- no se aceptan courses o topics inventados desde el perfil.

### Decision T015 - Perfil UNI Real

Validacion contra `taxonomy/uni.yaml`:

- `aptitud_academica` usa cuotas directas de 25 preguntas para
  `razonamiento_matematico` y 25 para `razonamiento_verbal`.
- `humanidades` se mantiene como curso real con `allocation: topic_quotas`; no
  se modelan sus areas como cursos independientes.
- Las cuotas de `humanidades` quedan en 5 preguntas por topic para
  `comunicacion_y_lengua`, `literatura`, `historia_del_peru`,
  `historia_del_mundo`, `geografia_y_desarrollo_nacional`, `economia`,
  `filosofia`, `logica`, `psicologia` e `ingles`.
- En `humanidades`, los topics son areas internas y los subtopics son los temas
  seleccionables por rango; el orden vive en `taxonomy/uni.yaml`, no en
  `taxonomy/exam_profiles.yaml`.
- `matematica` usa `aritmetica`, `algebra`, `geometria` y `trigonometria`, con
  10 preguntas por curso.
- `ciencias` usa `fisica` y `quimica`, con 20 preguntas por curso.
- No quedan cuotas de `humanidades` pendientes por falta de taxonomia o decision
  de producto para este perfil.

## Paso 3 - Orden De Topics En Taxonomia

Extender carga o validacion de taxonomia para reconocer `order` en cada topic y,
cuando aplique, en subtopics.

Reglas:

- `order` es obligatorio para topics usados en rangos.
- `order` es obligatorio para subtopics usados en rangos dentro de cursos
  compuestos como `humanidades`.
- `order` debe ser numero entero o valor comparable definido por la taxonomia.
- no puede repetirse dentro del mismo curso.
- en subtopics no puede repetirse dentro del mismo topic padre.
- topics sin `order` pueden existir solo si ese curso no usa selector por rango,
  pero el wizard debe bloquear rangos cuando falte orden.
- subtopics sin `order` pueden existir solo si ese topic no usa selector por
  rango.
- la UI ordena por `order`, no por texto visible.

Agregar helpers puros:

```txt
get_ordered_topics(university, course)
get_ordered_subtopics(university, course, topic)
build_topic_range(course, from_topic, to_topic)
build_subtopic_range(course, topic, from_subtopic, to_subtopic)
validate_topic_orders(university, courses)
validate_subtopic_orders(university, course, topic)
```

## Paso 4 - Modelos De Solicitud Dinamica

Definir modelos internos para representar la seleccion del wizard.

Conceptos:

```txt
ExamProfile
ExamCourseQuota
ExamTopicQuota
CourseTopicSelection
TopicSubtopicSelection
DynamicExamRequest
AvailabilityReport
QuotaSelectionResult
```

`CourseTopicSelection` debe soportar:

```txt
course
mode: all_topics | topic_range
from_topic
to_topic
selected_topics[]
selected_subtopics[]
quota
```

Reglas:

- el request no acepta IDs exactos de preguntas;
- el request deriva cursos y cuotas desde el perfil;
- el request puede derivar cuotas por topic dentro de un curso cuando el perfil
  lo define, especialmente para Humanidades en Aptitud Academica UNI;
- para `humanidades`, el request puede seleccionar subtopics dentro de cada
  topic de Humanidades, porque esos subtopics son los temas reales;
- los filtros por topic se calculan por curso antes de consultar el banco;
- `random_seed` se conserva solo para depuracion interna.

## Paso 5 - Disponibilidad Agregada

Crear servicio de disponibilidad que use las mismas reglas del selector.

Entrada:

```txt
university
exam_type
course selections
include_answer_key
filtros adicionales permitidos
```

Salida:

```txt
total_available
total_required
courses[]
warnings[]
errors[]
can_generate
```

Cada curso debe incluir:

```txt
course
quota
available
can_fill_quota
topics[]
```

Cada topic debe incluir:

```txt
topic
order
available
quota_required cuando aplique
```

Reglas:

- contar solo `approved` y `active`;
- excluir `license_status: restricted`;
- contar con los mismos rangos que usara la generacion;
- mostrar conteos agregados;
- no devolver filas de preguntas para renderizar en UI.

## Paso 6 - Selector Por Cuotas

Implementar selector que trabaje por curso.

Flujo:

1. Para cada curso del perfil, construir filtro con universidad, curso y topics
   seleccionados.
2. Consultar pool elegible.
3. Validar que el pool cubra la cuota.
4. Mezclar con seed interna si existe.
5. Tomar `quota` preguntas sin repeticion.
6. Unir resultados preservando estructura del examen.
7. Registrar warnings o errores por curso.

Si el perfil define cuotas por topic dentro de un curso, el selector debe repetir
la validacion y seleccion por cada topic declarado. No debe compensar un topic
insuficiente con otro topic del mismo curso salvo que una futura regla explicita
lo permita.

Reglas:

- no seleccionar pregunta duplicada;
- no compensar automaticamente una falta de preguntas en un curso usando otro
  curso;
- no seleccionar fuera del rango de topics;
- fallar antes de PDF si cualquier cuota no se cumple;
- conservar trazabilidad para manifest y PDF.

## Paso 7 - Wizard Streamlit

Cambiar la vista de generacion PDF del Workbench a pasos dependientes.

Pasos:

1. Universidad.
2. Tipo de examen.
3. Cursos y cuotas derivadas del perfil.
4. Temas por curso:
   - todos los temas;
   - rango desde/hasta topic.
5. Disponibilidad y warnings.
6. Generar PDF.

Reglas de UI:

- no mostrar campos que dependan de una seleccion aun vacia;
- al cambiar universidad, resetear examen y cursos;
- al cambiar examen, resetear selecciones de topics incompatibles;
- mostrar cuotas como informacion derivada del perfil;
- deshabilitar generacion si `can_generate` es falso;
- no mostrar listados de preguntas individuales.

## Paso 8 - PDF Y Trazabilidad Visible

Reutilizar `pdf_builder.py` cuando sea posible.

Agregar sin redisenar el PDF:

- nombre o codigo del perfil de examen;
- universidad;
- tipo de examen;
- `generation_id`;
- fecha de generacion;
- resumen de cuotas y rangos seleccionados;
- trazabilidad visible por pregunta o tabla visible asociada;
- hoja final de respuestas imprimible.

Trazabilidad por pregunta:

```txt
fuente/examen de origen
universidad
anio
periodo
curso
topic
numero original
```

No mostrar:

```txt
bank_question_id
bank_image_path
rutas internas
```

## Paso 9 - Manifest Interno

Extender manifest de generacion con datos de perfil.

Campos recomendados:

```txt
generation_id
university
exam_type
exam_profile_version
profile_mode
course_quotas[]
topic_selections[]
availability_snapshot
selected_questions[]
include_answer_key
random_seed
warnings[]
errors[]
```

`selected_questions[]` puede incluir IDs internos porque el manifest es interno.
El PDF visible no debe exponerlos.

## Paso 10 - Anti-Extraccion

Revisar que el wizard no cree un modo de exportacion masiva.

Controles:

- no aceptar selectores exactos;
- no listar preguntas individuales en disponibilidad;
- limitar total por examen al perfil;
- registrar manifest por generacion;
- mostrar solo conteos agregados;
- no permitir descargar manifest desde vista publica o futura;
- no mostrar rutas ni IDs internos en PDF.

## Validacion Manual Recomendada

Con un banco local suficiente:

1. Ejecutar Workbench.
2. Abrir generacion PDF.
3. Seleccionar `uni`.
4. Seleccionar `matematica`.
5. Elegir rango de topics para cada curso.
6. Confirmar disponibilidad por curso y topic.
7. Generar PDF.
8. Abrir PDF y confirmar cuotas 10/10/10/10.
9. Confirmar que solo aparecen preguntas `approved` y `active`.
10. Confirmar hoja final de respuestas.
11. Confirmar trazabilidad visible sin IDs internos ni rutas.

Con disponibilidad insuficiente:

1. Elegir rango estrecho.
2. Confirmar que el curso con falta queda marcado.
3. Confirmar que no se genera PDF exitoso.

## Cierre

Antes de cerrar la feature:

- ejecutar tests relevantes;
- revisar que `exam_profiles.yaml` no invente taxonomia;
- revisar que `order` vive en topics, no en perfiles;
- revisar que no se implemento Telegram, creditos, pagos, B2B, LMS ni CRM;
- revisar que no se permite elegir IDs exactos;
- preparar commits pequenos con formato
  `<type>(004d-dynamic-exam-pdf-selection/T0XX): ...`.
