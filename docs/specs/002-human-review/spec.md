# 002-human-review - Spec

## Objetivo

Construir la segunda capacidad formal del MVP de AdmiLab: una interfaz interna de
revision humana para candidatos importados por `001-import-chatgpt-package`.

La feature debe permitir que un revisor humano inspeccione cada pregunta candidata,
vea la imagen completa y la metadata sugerida, corrija los campos necesarios y
decida si la pregunta queda `approved`, `rejected` o `needs_fix`.

Esta spec no construye el banco SQLite aprobado ni genera simulacros PDF. Solo
prepara artefactos revisados para una spec futura.

## Por Que Existe

AdmiLab es un motor de generacion de simulacros personalizados por temas. Para que
ese motor sea confiable, el banco de preguntas no puede construirse a partir de
clasificaciones aceptadas automaticamente.

La spec 001 deja preguntas como candidatos `pending`:

```txt
paquete ChatGPT ZIP
-> importacion en AdmiLab
-> data/candidates/<import_id>/candidates.json
-> imagenes de candidatos
```

La spec 002 cubre el paso humano obligatorio:

```txt
candidato pending
-> revision humana interna en Streamlit
-> artefacto revisado
-> approved / rejected / needs_fix
-> banco aprobado futuro
```

La revision humana es una etapa central del producto. No es una formalidad ni una
pantalla decorativa.

## Usuarios

- Revisor humano interno: inspecciona preguntas importadas, corrige metadata y
  decide el estado de revision.
- Operador interno: necesita saber que importaciones tienen preguntas pendientes,
  revisadas, rechazadas o con correcciones necesarias.
- Desarrollador del MVP: necesita un contrato claro para que `003-question-bank`
  consuma solo preguntas revisadas y aprobadas.

## Historias De Usuario

- Como revisor humano, quiero ver la imagen completa de una pregunta para validar
  que el recorte contiene enunciado, formulas, graficos, tablas, diagramas y
  alternativas.
- Como revisor humano, quiero ver la metadata sugerida por ChatGPT y las
  advertencias de importacion para entender que debo revisar con mas cuidado.
- Como revisor humano, quiero editar curso, tema, subtema, dificultad y respuesta
  correcta para corregir la clasificacion antes de aprobar.
- Como revisor humano, quiero editar notas internas para registrar dudas,
  decisiones o razones de rechazo.
- Como revisor humano, quiero reemplazar una imagen incorrecta y conservar
  trazabilidad entre la imagen original y la imagen vigente.
- Como revisor humano, quiero aprobar, rechazar o marcar una pregunta como
  `needs_fix` sin que esa decision construya automaticamente el banco final.
- Como desarrollador, quiero que las opciones de curso, tema y subtema vengan de
  `taxonomy/uni.yaml` para evitar taxonomia inventada.

## Entrada Esperada

La feature trabaja sobre candidatos creados por la spec 001:

```txt
data/
  candidates/
    <import_id>/
      candidates.json
      images/
        <image_sha256>_<original_name>
```

`candidates.json` contiene registros con `review_status: pending`. La imagen
indicada por `image_path` sigue siendo la fuente principal de la pregunta.

## Flujo Principal

1. El operador abre la interfaz interna de Streamlit.
2. El sistema lista importaciones disponibles desde `data/candidates/`.
3. El operador selecciona un `import_id`.
4. El sistema carga `candidates.json` y sus imagenes.
5. El sistema carga `taxonomy/uni.yaml` para poblar opciones y validar campos.
6. El revisor selecciona una pregunta pendiente o revisada.
7. El sistema muestra la imagen completa, metadata sugerida, advertencias y flags.
8. El revisor edita campos revisables.
9. El revisor puede reemplazar la imagen si el recorte importado no sirve.
10. El revisor registra notas internas cuando sea necesario.
11. El revisor guarda la revision con uno de los estados validos.
12. El sistema persiste el resultado en `data/reviewed/<import_id>/`.

## Estados Validos

Los estados de revision validos son:

```txt
pending
approved
rejected
needs_fix
```

Reglas:

- `pending`: importada pero aun no revisada.
- `approved`: revisada por una persona y lista para que una spec futura la
  incorpore al banco aprobado.
- `rejected`: no debe usarse para simulacros.
- `needs_fix`: requiere correccion antes de poder aprobarse.

Ninguna pregunta puede pasar a `approved` sin una accion explicita del revisor.

## Campos Editables

La interfaz debe permitir editar como minimo:

- `course`
- `topic`
- `subtopic`
- `difficulty`
- `correct_answer`
- `review_notes`

Tambien debe permitir reemplazar la imagen vigente con trazabilidad.

La spec puede mostrar campos auxiliares como `statement`, `alternatives`,
`solution`, `classification_reason`, `classification_confidence`,
`extraction_confidence`, `validation_errors` y `validation_warnings`, pero la
imagen completa sigue siendo la fuente principal de verdad.

## Validaciones De Revision

- `course`, `topic` y `subtopic` deben validarse contra `taxonomy/uni.yaml`.
- `difficulty` debe usar niveles definidos en `taxonomy/uni.yaml`.
- `review_status` debe ser uno de los estados validos.
- Para aprobar una pregunta, `course`, `topic`, `subtopic`, `difficulty` e imagen
  vigente deben estar presentes y ser validos.
- `correct_answer` puede quedar `null` si no se conoce, pero esa ausencia debe
  quedar visible para que una spec futura pueda filtrar por disponibilidad de
  clave de respuestas.
- Si la clasificacion no encaja en la taxonomia, la pregunta debe quedar
  `pending` o `needs_fix`, no `approved`.
- Si la imagen falta, no abre o fue reemplazada por un archivo invalido, la
  pregunta no puede aprobarse.
- Si `license_status` es dudoso, la interfaz debe hacerlo visible; la spec no
  resuelve el analisis legal.

## Reemplazo De Imagen

Cuando el revisor reemplaza una imagen, el sistema debe conservar trazabilidad:

```txt
original_image_path
current_image_path
replacement_reason
updated_at
```

La imagen original importada no debe eliminarse automaticamente. El reemplazo debe
copiarse a un directorio controlado dentro de `data/reviewed/<import_id>/images/`.

## Salida Esperada

La feature debe escribir artefactos revisados separados de los candidatos
importados:

```txt
data/
  reviewed/
    <import_id>/
      reviewed_candidates.json
      review_report.json
      images/
        <review_image_sha256>_<original_name>
```

`reviewed_candidates.json` puede contener preguntas `pending`, `approved`,
`rejected` y `needs_fix`. Que una pregunta tenga `review_status: approved` en este
archivo significa que fue revisada por una persona, no que ya fue insertada en el
banco final.

## Alcance

Incluye:

- Interfaz interna inicial en Streamlit.
- Listado de importaciones con candidatos.
- Carga de `data/candidates/<import_id>/candidates.json`.
- Visualizacion de imagen completa de la pregunta.
- Visualizacion de metadata sugerida, flags, errores y warnings.
- Edicion de curso, tema, subtema, dificultad, respuesta correcta y notas.
- Opciones y validaciones desde `taxonomy/uni.yaml`.
- Reemplazo de imagen con trazabilidad.
- Guardado de decisiones de revision en filesystem.
- Reporte simple del avance de revision.
- Tests para validaciones y persistencia critica.

## Fuera De Alcance

No incluye:

- Importar paquetes ZIP.
- Extraer preguntas desde PDF.
- OCR o reconstruccion textual de preguntas.
- Construir el banco SQLite aprobado.
- Copiar preguntas a `data/approved/`.
- Generar simulacros PDF.
- Seleccionar preguntas para estudiantes.
- Telegram bot.
- Creditos, pagos o limites comerciales.
- Funciones B2B.
- Frontend complejo distinto a Streamlit.
- LMS, CRM, academia virtual o app de quizzes.

## Criterios De Aceptacion

- Dado un `import_id` con candidatos, la interfaz lista sus preguntas y permite
  abrir cada una.
- Dado un candidato, la interfaz muestra la imagen completa indicada por
  `image_path`.
- Dado un candidato, la interfaz muestra metadata sugerida, flags, errores y
  warnings de importacion.
- Dado un candidato `pending`, el revisor puede editar curso, tema, subtema,
  dificultad, respuesta correcta y notas.
- Dada `taxonomy/uni.yaml`, las opciones de curso, tema, subtema y dificultad se
  derivan de esa taxonomia.
- Dado un valor fuera de taxonomia, el sistema impide aprobar la pregunta y
  muestra el problema de validacion.
- Dado un archivo de imagen de reemplazo valido, el sistema lo copia a
  `data/reviewed/<import_id>/images/` y registra trazabilidad.
- Dado un archivo de imagen de reemplazo invalido, el sistema no lo usa como
  imagen vigente y reporta el error.
- Dado que el revisor aprueba una pregunta, el registro persistido queda con
  `review_status: approved`, `reviewed_at` y `reviewed_by`.
- Dado que una pregunta aprobada no tiene `correct_answer`, el registro conserva
  `correct_answer: null` y deja visible esa condicion para filtros futuros.
- Dado que el revisor rechaza una pregunta, el registro persistido queda con
  `review_status: rejected` y notas o razon de revision cuando aplique.
- Dado que el revisor marca `needs_fix`, la pregunta queda separada de las
  aprobadas y no se considera lista para banco.
- Ningun candidato cambia a `approved` sin accion explicita del revisor.
- Ningun dato se escribe en `data/approved/`.
- Ningun simulacro PDF puede generarse desde esta feature.
