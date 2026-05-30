# 003-question-bank - Spec

## Objetivo

Construir la tercera capacidad formal del MVP de AdmiLab: un banco inicial de
preguntas aprobadas en SQLite.

La feature debe consumir solo preguntas con revision humana `approved` desde:

```txt
data/reviewed/<import_id>/reviewed_candidates.json
```

Una pregunta `approved` en `reviewed_candidates.json` significa que fue revisada
por una persona y esta lista para entrar al banco. Aun asi, la entrada al banco
debe ocurrir mediante una accion explicita de importacion o actualizacion. La
revision humana no escribe automaticamente en SQLite.

Esta spec no genera simulacros PDF, no crea selector para estudiantes y no
implementa Telegram, creditos, pagos ni B2B.

## Por Que Existe

AdmiLab necesita separar tres etapas:

```txt
ZIP ChatGPT
-> candidatos pending
-> revision humana
-> banco aprobado
-> PDF local futuro
```

Las specs anteriores preparan candidatos y decisiones humanas. Esta spec convierte
las preguntas aprobadas en un banco consultable, filtrable y estable para que una
spec futura pueda seleccionar preguntas y generar simulacros PDF.

El banco no debe ser una carpeta de JSON sueltos ni una aceptacion automatica de
metadata sugerida por ChatGPT. Debe ser una base local, auditable y actualizable,
con trazabilidad hacia la importacion, la revision humana, la imagen vigente y la
fuente legal.

## Usuarios

- Operador interno: promueve revisiones aprobadas al banco inicial.
- Revisor humano interno: necesita que sus decisiones aprobadas sean consumidas
  sin mezclar preguntas pendientes, rechazadas o con correcciones pendientes.
- Desarrollador del MVP: necesita una API simple para consultar preguntas
  aprobadas por universidad, curso, tema, subtema, dificultad y metadata de
  fuente.
- Generador PDF futuro: necesitara consultar solo preguntas activas del banco,
  no candidatos ni revisiones incompletas.

## Historias De Usuario

- Como operador interno, quiero importar preguntas `approved` desde una revision
  humana para construir el banco inicial sin tocar candidatos pendientes.
- Como operador interno, quiero que las preguntas `pending`, `rejected` y
  `needs_fix` se omitan y queden reportadas.
- Como operador interno, quiero poder ejecutar la importacion mas de una vez sin
  duplicar preguntas.
- Como operador interno, quiero que una pregunta antes aprobada pueda
  actualizarse si la revision cambia y vuelvo a sincronizar explicitamente.
- Como desarrollador, quiero consultar el banco por universidad, curso, tema,
  subtema, dificultad, fuente, anio, periodo y disponibilidad de respuesta.
- Como desarrollador, quiero que cada pregunta conserve trazabilidad hacia
  `import_id`, `candidate_id`, `external_id`, fuente, imagen original, imagen
  vigente, revisor y timestamps.
- Como responsable del producto, quiero conservar `license_status` y metadata de
  fuente para no tratar material dudoso como listo para uso comercial.

## Entrada Esperada

La feature consume artefactos de la spec 002:

```txt
data/
  reviewed/
    <import_id>/
      reviewed_candidates.json
      review_report.json
      images/
        <review_image_sha256>_<original_name>
```

Tambien puede necesitar imagenes originales en:

```txt
data/
  candidates/
    <import_id>/
      images/
        <image_sha256>_<original_name>
```

`reviewed_candidates.json` puede contener preguntas con estados:

```txt
pending
approved
rejected
needs_fix
```

Solo `approved` puede entrar al banco usable.

## Salida Esperada

La salida principal sera un SQLite local:

```txt
data/
  approved/
    question_bank.sqlite
    images/
      <image_sha256>_<safe_name>
    imports/
      <bank_import_id>.json
```

Reglas:

- `question_bank.sqlite` contiene registros activos e historicos auditables del
  banco.
- Las consultas usables por specs futuras deben devolver solo preguntas activas y
  aprobadas.
- Las imagenes vigentes aprobadas deben copiarse a `data/approved/images/` para
  que el banco no dependa de editar archivos de candidatos o revision.
- El banco debe preservar la ruta de imagen original y la ruta de imagen vigente
  usada al momento de importar al banco.
- `data/reviewed/` y `data/candidates/` no deben modificarse durante esta spec.

## Flujo Principal

1. El operador elige un `import_id` revisado o una ruta a
   `reviewed_candidates.json`.
2. El sistema abre o crea `data/approved/question_bank.sqlite`.
3. El sistema inicializa el schema si aun no existe.
4. El sistema lee los registros revisados.
5. El sistema separa preguntas `approved` de preguntas no aprobadas.
6. El sistema valida que cada pregunta aprobada tenga datos minimos de banco.
7. El sistema valida taxonomia contra `taxonomy/uni.yaml`.
8. El sistema valida que la imagen vigente exista y pueda abrirse.
9. El sistema copia la imagen vigente a `data/approved/images/`.
10. El sistema inserta o actualiza cada pregunta aprobada en SQLite.
11. El sistema desactiva registros previamente bancados del mismo `import_id`
    que ya no esten aprobados en la revision actual.
12. El sistema escribe un reporte de importacion del banco.

## Reglas De Banco

- Solo se importan registros con `review_status: approved`.
- `pending`, `rejected` y `needs_fix` se omiten y se reportan.
- Una pregunta aprobada debe tener `reviewed_at` y `reviewed_by`.
- `course`, `topic` y `subtopic` deben existir en la taxonomia.
- `difficulty` debe pertenecer a los niveles definidos por la taxonomia.
- `correct_answer` puede ser `null`; el banco debe permitir filtrar por
  disponibilidad de respuesta.
- La imagen completa sigue siendo la representacion principal de la pregunta.
- `statement`, `alternatives` y `solution` son auxiliares.
- No se deben inventar cursos, temas ni subtemas.
- No se deben borrar artefactos de candidatos o revision.
- Reejecutar la importacion debe ser idempotente.
- Si una pregunta previamente activa deja de estar `approved`, no se debe usar en
  consultas activas del banco.

## Trazabilidad Minima

Cada pregunta del banco debe conservar como minimo:

```txt
id
bank_question_id
import_id
candidate_id
external_id
source_name
source_type
source_path
source_url
institution
university
question_number
question_year
exam_period
course
topic
subtopic
difficulty
correct_answer
has_correct_answer
bank_image_path
original_image_path
review_current_image_path
image_sha256
statement
alternatives
solution
review_status
bank_status
reviewed_at
reviewed_by
license_status
legal_notes
created_at
updated_at
synced_at
```

`bank_question_id` debe ser estable para evitar duplicados. Para el MVP puede
derivarse de `import_id` y `candidate_id`.

## Filtros Requeridos

El banco debe permitir filtrar preguntas activas por:

- universidad;
- curso;
- tema;
- subtema;
- dificultad;
- fuente;
- anio;
- periodo;
- disponibilidad de respuesta correcta.

Tambien debe poder devolver conteos por estos filtros para que una spec futura
sepa cuantas preguntas existen antes de generar un simulacro.

## Manejo Legal

La feature debe conservar `license_status` y notas legales disponibles.

Estados esperados:

```txt
unknown
own
authorized
public_reference
needs_review
restricted
```

Reglas:

- Si `license_status` falta, la pregunta puede rechazarse para banco o importarse
  con error segun la validacion definida en el plan, pero nunca debe tratarse como
  autorizada implicitamente.
- `restricted` no debe importarse como pregunta activa usable sin una decision
  manual explicita futura.
- `unknown` y `needs_review` deben quedar visibles para que el uso comercial
  futuro pueda filtrarlos o bloquearlos.
- Esta spec no resuelve licencias ni permisos comerciales.

## Alcance

Incluye:

- Crear paquete de banco de preguntas aprobado.
- Crear o migrar SQLite local inicial.
- Leer revisiones humanas desde `data/reviewed/`.
- Importar solo preguntas `approved`.
- Omitir y reportar estados no aprobados.
- Validar campos requeridos, imagen vigente y taxonomia.
- Copiar imagen vigente aprobada a `data/approved/images/`.
- Insertar y actualizar registros del banco de forma idempotente.
- Desactivar registros previamente bancados que ya no esten aprobados tras una
  sincronizacion explicita.
- Consultar preguntas por filtros internos.
- Generar reporte de importacion del banco.
- Tests unitarios e integracion para schema, sync, filtros y reglas de exclusion.

## Fuera De Alcance

No incluye:

- Importar paquetes ZIP.
- Revisar preguntas en Streamlit.
- Aprobar automaticamente preguntas.
- Generar simulacros PDF.
- Seleccionar preguntas para estudiantes.
- Exponer el banco completo a usuarios finales.
- Telegram bot.
- Creditos, pagos o limites comerciales.
- B2B.
- App movil.
- LMS, CRM, academia virtual o app de quizzes.
- PostgreSQL, FastAPI, microservicios o frontend complejo.

## Criterios De Aceptacion

- Dado un `reviewed_candidates.json` con dos preguntas `approved`, el sistema crea
  o actualiza dos preguntas activas en SQLite.
- Dado un archivo revisado con preguntas `pending`, `rejected` y `needs_fix`, esas
  preguntas no aparecen como activas en el banco.
- Dada una pregunta aprobada sin imagen vigente valida, la pregunta no se importa
  y queda reportada con error.
- Dada una pregunta aprobada con taxonomia invalida, la pregunta no se importa y
  queda reportada con error.
- Dada una pregunta aprobada sin `correct_answer`, el banco la conserva con
  `correct_answer: null` y `has_correct_answer: false`.
- Dado que se ejecuta la importacion dos veces sobre la misma revision, no se
  duplican preguntas.
- Dado que una pregunta previamente aprobada cambia a `rejected` y se sincroniza
  el mismo `import_id`, la pregunta deja de aparecer en consultas activas.
- Dado un filtro por universidad, curso, tema, subtema, dificultad, fuente, anio,
  periodo o disponibilidad de respuesta, el banco devuelve solo preguntas activas
  que cumplen el filtro.
- Dada una pregunta con `license_status: unknown` o `needs_review`, ese estado se
  conserva y queda disponible para filtros o bloqueos futuros.
- Ningun dato se escribe en `data/candidates/` ni se modifica en
  `data/reviewed/`.
- Ningun simulacro PDF puede generarse desde esta feature.
