# 004c-workbench-review-ux - Spec

## Objetivo

Mejorar la experiencia operativa del Workbench interno de AdmiLab despues de una
prueba manual real, sin cambiar la vision del producto ni abrir frentes nuevos.

Esta spec ajusta dos zonas del MVP:

```txt
revision humana en Workbench
-> menos friccion para revisar candidatos uno por uno

generacion local de PDF
-> filtros multiples utiles sin exponer el banco ni elegir IDs exactos
```

AdmiLab sigue siendo:

> Un motor de generacion de simulacros personalizados por temas.

La revision humana sigue siendo obligatoria. Nada importado desde ZIP entra
automaticamente al banco aprobado.

## Por Que Existe

La spec `004b-internal-streamlit-workbench` integro el pipeline local en una sola
consola Streamlit. La prueba manual dejo mejoras pequenas pero importantes:

- navegar entre preguntas con botones siguiente/anterior;
- evitar elegir dificultad manualmente cuando casi siempre sera `intermedio`;
- reducir dependencia del mouse durante revision sin meter dependencias pesadas;
- permitir aprobar preguntas sin subtema cuando la taxonomia no lo requiere en la
  practica;
- generar PDFs con filtros multiples, como varias universidades, cursos o temas.

La spec 004c no crea una nueva feature grande. Pule el flujo interno para que
revisar y generar PDFs locales sea menos torpe.

## Usuarios

- Revisor humano interno: revisa muchas preguntas seguidas y necesita avanzar,
  retroceder, guardar y aprobar con menos friccion.
- Operador interno: genera PDFs locales de prueba desde el banco aprobado usando
  combinaciones reales de filtros.
- Desarrollador del MVP: necesita contratos claros para tocar validadores,
  queries y UI sin romper specs anteriores.

## Historias De Usuario

- Como revisor, quiero botones `Anterior` y `Siguiente` para moverme entre
  preguntas sin volver siempre al selector.
- Como revisor, quiero que la dificultad arranque en `intermedio` cuando el
  candidato no tenga una dificultad valida, para no repetir la misma seleccion.
- Como revisor, quiero una forma comoda de operar revision con teclado dentro de
  Streamlit, sin depender de hotkeys globales del navegador.
- Como revisor, quiero aprobar una pregunta con curso, tema y dificultad aunque
  no tenga subtema, cuando el subtema no aplica.
- Como operador, quiero generar un PDF filtrando por varias universidades, varios
  cursos y varios temas.
- Como operador, quiero dejar un filtro vacio para que signifique "todas las
  opciones disponibles" de ese filtro.
- Como responsable del banco, quiero que los filtros multiples sigan sin permitir
  elegir IDs exactos ni exportar el banco completo.

## Alcance

Incluye:

- Navegacion anterior/siguiente en la vista de revision embebida en Workbench.
- Persistencia del indice actual de revision por `import_id` en `st.session_state`.
- Dificultad por defecto `intermedio` cuando el candidato no trae dificultad o
  trae un valor fuera de taxonomia.
- Alternativa MVP para atajos de revision sin dependencia pesada:
  - controles visibles de navegacion;
  - un comando corto dentro de la UI, por ejemplo `n`, `p`, `a`, `r`, `f`, `g`;
  - ejecucion del comando mediante input/formulario normal de Streamlit.
- Subtopic opcional en revision, banco y generacion.
- Ajuste de validadores para que `subtopic` vacio sea valido, pero un `subtopic`
  informado siga validandose contra la taxonomia.
- Ajuste del schema SQLite inicial o migracion local controlada para permitir
  `subtopic NULL`.
- Filtros multiples en generacion PDF para `university`, `course` y `topic` como
  minimo.
- Filtros `subtopic` y `difficulty` opcionales; pueden seguir siendo escalares o
  volverse multiples si resulta simple y consistente.
- Semantica de filtro vacio: no restringe ese campo.
- Tests unitarios de validadores, filtros, request building y queries.
- Verificacion manual del Workbench con un banco local.

## Fuera De Alcance

No incluye:

- Telegram bot.
- Creditos, pagos o limites comerciales.
- B2B.
- LMS, CRM, academia virtual o cuestionarios online.
- Nueva app publica para estudiantes.
- Dependencias pesadas de hotkeys o componentes frontend complejos.
- Hotkeys globales que intercepten navegador, sistema operativo o foco fuera de
  la UI.
- Elegir preguntas por `bank_question_id`, `question_ids` o listas exactas.
- Exportar el banco completo.
- Descargar preguntas individuales como paquete.
- Cambiar el flujo de importacion ZIP.
- Aprobar automaticamente candidatos importados.

## Reglas De Revision UX

### Navegacion

La vista de revision debe permitir:

- mantener el selector actual de pregunta;
- agregar botones `Anterior` y `Siguiente`;
- deshabilitar `Anterior` en la primera pregunta;
- deshabilitar `Siguiente` en la ultima pregunta;
- mantener el indice actual por `import_id`;
- conservar el comportamiento de guardado existente.

Si se guarda una pregunta, la UI puede quedarse en la pregunta actual o avanzar
automaticamente solo si el usuario lo pidio mediante un comando/boton explicito.

### Dificultad Por Defecto

Cuando se renderiza el formulario de revision:

- si `candidate.difficulty` existe y esta en la taxonomia, se usa ese valor;
- si no existe, y `intermedio` existe en `difficulty_levels`, se selecciona
  `intermedio`;
- si `intermedio` no existe en la taxonomia, se mantiene seleccion vacia;
- si el candidato trae un valor fuera de taxonomia, se muestra warning como hoy y
  se ofrece `intermedio` como seleccion util si existe.

Este default no aprueba nada por si solo. Solo afecta el valor inicial del control
antes de guardar.

### Atajos MVP

No se debe agregar una dependencia pesada para hotkeys.

Como MVP, Streamlit puede ofrecer un control interno de comando corto:

```txt
n -> siguiente
p -> anterior
a -> aprobar
r -> rechazar
f -> needs_fix
g -> guardar pending
```

Reglas:

- El comando debe ejecutarse solo desde un input o formulario visible dentro de la
  vista de revision.
- No debe interceptar teclas globales del navegador.
- No debe depender de JavaScript custom complejo.
- Si Streamlit no permite una experiencia suficientemente limpia, los botones de
  navegacion y decision son aceptables para cerrar el MVP, dejando hotkeys reales
  fuera de alcance.

## Reglas De Subtopic Opcional

`subtopic` deja de ser obligatorio para aprobar y sincronizar al banco.

Reglas:

- `course`, `topic` y `difficulty` siguen siendo obligatorios para aprobar.
- `subtopic` puede ser `null` o cadena vacia normalizada a `None`.
- Si `subtopic` esta vacio, no debe bloquear `approved`.
- Si `subtopic` tiene valor, debe existir en la taxonomia para ese `course` y
  `topic`.
- Las preguntas sin subtema pueden entrar al banco aprobado si cumplen las demas
  reglas.
- Las queries y filtros deben tratar `subtopic` vacio como "sin restriccion"
  cuando viene desde filtros.
- La importacion de paquetes puede seguir reportando advertencias de clasificacion
  incompleta, pero no debe impedir que la revision humana apruebe luego sin
  subtema.

Zonas probables de impacto:

- `src/admilab/review/review_validator.py`
- `src/admilab/bank/bank_validator.py`
- `src/admilab/bank/repository.py`
- `src/admilab/bank/bank_importer.py`
- `src/admilab/bank/queries.py`
- `src/admilab/exams/*`
- tests existentes de review, bank y exams

## Reglas De Filtros Multiples Para PDF

La generacion local de PDF debe aceptar multiples valores para estos filtros:

```txt
university
course
topic
```

Como minimo, la UI debe usar multiselect para esos campos.

Semantica:

- lista vacia significa "todas las opciones disponibles";
- lista con valores significa `IN (...)`;
- valores desconocidos no deben crear preguntas ni saltarse validaciones;
- el conteo de disponibilidad debe usar la misma semantica que la generacion;
- el generador sigue seleccionando aleatoriamente desde el conjunto filtrado.

Filtros opcionales:

```txt
subtopic
difficulty
source_name
question_year
exam_period
has_correct_answer
```

`subtopic` y `difficulty` pueden implementarse como opcionales escalares o
multiples. Si se vuelven multiples, deben seguir las mismas reglas de lista vacia.

Reglas anti-extraccion:

- No agregar selector por IDs exactos.
- No aceptar `bank_question_id`, `bank_question_ids`, `question_ids` ni
  `selected_questions` en requests construidos por UI.
- No listar el banco completo como resultado de filtros.
- Mostrar conteos agregados, no filas completas.
- El PDF y manifest interno no deben exponer rutas internas en el contenido del
  PDF visible.

## Contrato De Datos Esperado

Para filtros multiples, los contratos internos pueden aceptar:

```txt
None
str
list[str]
tuple[str, ...]
set[str]
```

Normalizacion recomendada:

- `None`, `""` y `[]` significan sin filtro;
- strings no vacios significan un solo valor;
- colecciones se limpian quitando blancos y duplicados;
- una coleccion vacia tras limpieza significa sin filtro.

El cambio debe mantener compatibilidad con llamadas existentes que usan strings.

## Criterios De Aceptacion

- Dado un import con varias preguntas, la vista de revision permite avanzar y
  retroceder con botones sin perder el `import_id`.
- Dado un candidato sin dificultad, el formulario muestra `intermedio` por
  defecto cuando existe en la taxonomia.
- Dado un candidato con curso, tema y dificultad validos pero sin subtopic,
  `validate_review` permite aprobarlo.
- Dado ese candidato aprobado sin subtopic, la sincronizacion al banco no falla
  por `subtopic_missing`.
- Dado un banco nuevo o migrado, una pregunta aprobada sin subtopic puede quedar
  activa.
- Dado un filtro de PDF con varias universidades, cursos o temas, el conteo y la
  generacion usan todas las opciones seleccionadas.
- Dado un multiselect vacio, la generacion no restringe ese filtro.
- Dado un filtro sin suficientes preguntas, el generador reporta error y no
  presenta un PDF incompleto como exitoso.
- Dado un intento de enviar IDs exactos, la validacion lo rechaza como antes.
- La feature no implementa Telegram, creditos, pagos, B2B, LMS ni CRM.
