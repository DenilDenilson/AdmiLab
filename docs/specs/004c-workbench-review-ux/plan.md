# 004c-workbench-review-ux - Plan

## Enfoque General

Implementar mejoras pequenas sobre el Workbench existente, manteniendo la logica
central en `review`, `bank` y `exams`.

La regla de trabajo es:

```txt
primero contratos puros
-> luego UI Streamlit
-> luego verificacion manual del flujo local
```

No se debe resolver esto con un frontend complejo ni con componentes de hotkeys
pesados. La prioridad es quitar friccion real sin desviar el MVP.

## Archivos Probables

Revision:

```txt
src/admilab/review/app.py
src/admilab/review/review_validator.py
```

Banco:

```txt
src/admilab/bank/models.py
src/admilab/bank/bank_validator.py
src/admilab/bank/repository.py
src/admilab/bank/bank_importer.py
src/admilab/bank/queries.py
```

Examenes:

```txt
src/admilab/exams/models.py
src/admilab/exams/request_validator.py
src/admilab/exams/selector.py
src/admilab/exams/generator.py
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

La implementacion final puede tocar menos archivos si se encuentra una solucion
mas simple, pero debe revisar manualmente todos los puntos anteriores porque hoy
`subtopic` y filtros escalares atraviesan varias capas.

## Paso 1 - Revisar Estado Actual

Confirmar antes de editar:

- rama actual `004c-workbench-review-ux`;
- Workbench 004b funciona como base;
- `review_validator.py` exige `subtopic`;
- `bank_validator.py`, schema SQLite y `bank_importer.py` exigen `subtopic`;
- `BankQuestionFilters` y `ExamGenerationRequest` son escalares;
- `workbench/app.py` usa selectores simples para PDF.

## Paso 2 - Subtopic Opcional En Revision

Cambiar `review_validator.py`:

- sacar `subtopic` de campos obligatorios para `approved`;
- mantener `course`, `topic` y `difficulty` como obligatorios;
- si `subtopic` esta vacio, no emitir error bloqueante;
- si `subtopic` tiene valor, validarlo contra taxonomia;
- conservar warnings utiles para estados no aprobados.

Agregar tests:

- approved sin subtopic valido;
- approved con subtopic desconocido invalido;
- approved sin course/topic/difficulty sigue invalido.

## Paso 3 - Subtopic Opcional En Banco

Cambiar `bank_validator.py`:

- no bloquear importacion aprobada por `subtopic` vacio;
- validar `subtopic` solo si tiene valor;
- mantener errores para course/topic/difficulty faltantes.

Cambiar `repository.py`:

- permitir `subtopic` nullable en schema nuevo;
- definir una estrategia para bancos SQLite existentes:
  - si no hay migraciones aun, documentar y crear migracion simple local;
  - no borrar datos;
  - no recrear el banco automaticamente perdiendo informacion.

Cambiar `bank_importer.py`:

- guardar `subtopic` con `_optional_text`;
- no llamar `_required_text` para `subtopic`;
- mantener `source_payload_json` con el candidato original.

Agregar tests:

- sync de approved sin subtopic crea o actualiza pregunta activa;
- sync con subtopic desconocido falla;
- schema permite `NULL` en `subtopic`.

## Paso 4 - Queries Con Filtros Multiples

Extender `BankQuestionFilters` y `bank/queries.py` sin romper strings actuales.

Normalizacion recomendada:

```txt
None -> sin filtro
"" -> sin filtro
[] -> sin filtro
"uni" -> filtro exacto
["uni", "unmsm"] -> filtro IN
```

Implementacion:

- agregar helper para normalizar filtros escalares o multiples;
- actualizar `_where_clause` para generar `column = ?` o `column IN (?, ...)`;
- seguir usando parametros SQL, no interpolar valores;
- mantener `limit` y `offset` fuera de filtros multiples;
- actualizar `get_bank_filter_options` para aceptar filtros multiples al calcular
  opciones dependientes.

Tests:

- count con filtro scalar conserva comportamiento;
- count con lista usa OR/IN;
- lista vacia equivale a sin filtro;
- valores duplicados o blancos se limpian.

## Paso 5 - Examenes Con Filtros Multiples

Actualizar modelos y validacion de examenes para aceptar multiples en:

```txt
university
course
topic
```

Opciones:

- mantener tipos flexibles en dicts y normalizar antes de crear filtros de banco;
- o ajustar dataclasses para aceptar `str | list[str] | None`.

Reglas:

- `university` deja de ser obligatoria como string unica si se permite lista
  vacia para "todas";
- si se quiere conservar una restriccion minima anti-extraccion, la restriccion
  debe ser `question_count` y no IDs exactos;
- `validate_exam_generation_request` debe seguir rechazando campos exactos;
- `list_exam_candidate_questions` debe pasar listas normalizadas al banco.

Tests:

- request con varias universidades valida;
- request con universidades vacias significa todas;
- campos prohibidos siguen rechazados;
- selector elige desde pool filtrado por multiples cursos/temas.

## Paso 6 - Workbench PDF Multiselect

Cambiar `workbench/app.py`:

- usar `st.multiselect` para `Universidad`, `Curso` y `Tema`;
- lista vacia debe pasar `None` o `[]` segun contrato elegido, pero con semantica
  de sin restriccion;
- cargar opciones dependientes usando los filtros ya seleccionados;
- mostrar conteo agregado de disponibles;
- no mostrar filas del banco.

Cambiar `workbench/actions.py`:

- permitir listas en `build_exam_request_from_form`;
- limpiar listas vacias y duplicados;
- mantener whitelist de campos;
- confirmar que no se agregan IDs exactos al request.

Tests:

- form con multiselect construye request con listas limpias;
- form con listas vacias no restringe;
- intento de campos no whitelisted queda fuera.

## Paso 7 - Navegacion De Revision

Cambiar `review/app.py`:

- guardar indice actual en `st.session_state` con key por `import_id`;
- mantener selectbox como selector principal;
- agregar botones `Anterior` y `Siguiente`;
- al hacer click, actualizar indice y rerun;
- no permitir indices fuera de rango;
- si cambia el `import_id`, resetear o acotar el indice.

Detalle sugerido:

```txt
review_index_<import_id>
```

El selector debe reflejar el indice actual para que no haya dos fuentes de verdad
visualmente contradictorias.

## Paso 8 - Default De Dificultad

Cambiar el helper de seleccion de taxonomia o agregar uno especifico para
dificultad:

- detectar si `candidate.difficulty` existe en opciones;
- si no existe, buscar opcion con id `intermedio`;
- si existe, usarla como default;
- si no existe, dejar vacio.

No mutar el candidato hasta que el usuario guarde.

Tests unitarios si se extrae helper puro:

- current valido gana;
- current vacio usa `intermedio`;
- current invalido usa `intermedio` y UI mantiene warning;
- sin `intermedio` queda vacio.

## Paso 9 - Comando Corto MVP

Implementar solo si queda simple en Streamlit.

Opcion recomendada:

- input corto `Comando`;
- boton `Ejecutar`;
- comandos:
  - `n`: siguiente;
  - `p`: anterior;
  - `a`: aprobar;
  - `r`: rechazar;
  - `f`: needs_fix;
  - `g`: guardar pending.

Reglas:

- no usar hotkeys globales;
- no agregar dependencia;
- no ejecutar comandos destructivos;
- comandos de decision deben reutilizar el mismo flujo de validacion/guardado que
  los botones existentes;
- si se complica, cerrar MVP con botones de navegacion y dejar comandos/hotkeys
  documentados fuera de alcance.

## Paso 10 - Pruebas Y Verificacion

Ejecutar tests relevantes, por ejemplo:

```txt
pytest tests -q
```

Si el set completo es lento o falla por entorno, ejecutar tests enfocados de:

- review validator;
- bank validator/importer/queries;
- exam request validator/selector;
- workbench actions.

Verificacion manual:

1. Ejecutar Workbench.
2. Abrir una importacion candidata.
3. Navegar anterior/siguiente.
4. Confirmar default `intermedio`.
5. Aprobar una pregunta sin subtopic.
6. Sincronizar al banco.
7. Generar PDF con multiples universidades/cursos/temas.
8. Confirmar que filtros vacios significan todas las opciones.
9. Confirmar que no hay selector por IDs exactos ni listado completo del banco.

## Riesgos

- SQLite existente con `subtopic TEXT NOT NULL` puede requerir migracion. No
  resolver borrando el banco.
- Cambiar `university` de obligatorio escalar a multiple/vacio puede romper
  tests de 004 si no se mantiene compatibilidad.
- `get_bank_filter_options` con filtros dependientes multiples puede producir
  opciones inesperadas si no se normaliza de forma uniforme.
- Comandos de teclado pueden duplicar logica de submit. Evitarlo: deben llamar al
  mismo flujo que los botones.
- Manifest interno de examenes puede contener IDs por trazabilidad interna; eso
  no debe convertirse en UI o PDF visible ni en mecanismo de seleccion.
