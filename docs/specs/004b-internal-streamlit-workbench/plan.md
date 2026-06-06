# 004b-internal-streamlit-workbench - Plan

## Enfoque General

Implementar una consola interna Streamlit que conecte las capacidades ya
implementadas sin duplicar sus reglas de negocio.

La app debe ser deliberadamente aburrida y utilitaria:

- configura rutas locales;
- muestra estado del pipeline;
- ejecuta acciones explicitas;
- presenta reportes y errores;
- delega la logica a `imports`, `review`, `bank` y `exams`.

No debe ser una interfaz publica para estudiantes ni una capa de producto nueva.

## Arquitectura Propuesta

Estructura sugerida:

```txt
src/
  admilab/
    workbench/
      __init__.py
      app.py
      settings.py
      summaries.py
      uploads.py
      exam_form.py
```

Responsabilidades:

- `app.py`: Streamlit, navegacion, render de vistas y llamadas de orquestacion.
- `settings.py`: configuracion local de `data_dir`, `taxonomy_path`, `db_path` y
  `reviewed_by`.
- `summaries.py`: helpers pequenos para conteos y estado del pipeline usando
  APIs existentes.
- `uploads.py`: manejo seguro del ZIP subido antes de llamar al importador.
- `exam_form.py`: construccion de solicitud de examen desde controles de UI.

Si se decide no crear tantos modulos, la implementacion puede empezar con
`src/admilab/workbench/app.py` y extraer solo cuando los helpers tengan tests
claros. Lo importante es que la logica de negocio no viva en callbacks de
Streamlit.

## Dependencias

No introducir dependencias pesadas.

Dependencias existentes esperadas:

- `streamlit`
- `Pillow`
- `PyYAML`
- `PyMuPDF`
- `sqlite3` de la libreria estandar

Si `streamlit` ya esta en el proyecto por la spec 002, no agregar una nueva
dependencia para esta spec.

## Flujo Tecnico Global

1. Iniciar Streamlit:

   ```txt
   streamlit run src/admilab/workbench/app.py
   ```

2. Leer settings locales desde sidebar:
   - `data_dir`, por defecto `data`;
   - `taxonomy_path`, por defecto `taxonomy/uni.yaml`;
   - `db_path`, por defecto `data/approved/question_bank.sqlite`;
   - `reviewed_by`, por defecto usuario local o `local_reviewer`.
3. Renderizar navegacion por vistas:
   - Estado;
   - Importar ZIP;
   - Revisar;
   - Sincronizar banco;
   - Generar PDF.
4. En cada vista, llamar a las APIs existentes y mostrar resultados.
5. Nunca ejecutar acciones destructivas.

## Vista Estado

Usar APIs existentes cuando sea posible:

```txt
list_candidate_imports(data_dir)
list_reviewed_imports(data_dir)
load_candidate_import(data_dir, import_id)
load_reviewed_candidates_for_bank(data_dir, import_id)
count_bank_questions(db_path)
get_bank_filter_options(db_path)
```

Conteos sugeridos:

- importaciones candidatas;
- importaciones revisadas;
- preguntas pending;
- preguntas approved revisadas;
- preguntas activas en banco;
- generaciones PDF encontradas bajo `data/generated/`.

Reglas:

- Mostrar conteos agregados y ultimos reportes.
- No listar todos los registros de banco.
- No mostrar `bank_question_id` como selector.

## Vista Importar ZIP

Flujo:

1. El operador sube un archivo `.zip` con `st.file_uploader`.
2. `uploads.py` valida nombre y extension de forma superficial.
3. El archivo se escribe en una ubicacion controlada, por ejemplo:

   ```txt
   data/imports/packages/_workbench_uploads/<upload_id>_<safe_name>.zip
   ```

4. La vista llama:

   ```python
   import_chatgpt_package(
       uploaded_zip_path,
       data_dir=data_dir,
       taxonomy_path=taxonomy_path,
   )
   ```

5. La vista muestra `report.to_dict()` resumido:
   - `import_id`;
   - `status`;
   - total, importadas, invalidas, skipped;
   - errores y warnings.

Reglas:

- La UI no abre ni extrae el ZIP.
- La UI no valida internamente `questions.json`.
- La UI no transforma `review_status`.
- El ZIP queda en manos del importador existente.
- No se crea ningun archivo bajo `data/approved/`.

## Vista Revisar

Hay dos caminos validos:

1. Reutilizar directamente los componentes actuales de `src/admilab/review/app.py`
   si se extraen a funciones invocables.
2. Reimplementar solo el render de Streamlit, pero usando los helpers existentes
   de `admilab.review` para carga, validacion, reemplazo y persistencia.

APIs a usar:

```txt
list_candidate_imports
load_candidate_import
load_taxonomy_options
validate_review
replace_candidate_image
save_reviewed_candidates
build_review_report
```

Reglas:

- Mantener los mismos estados: `pending`, `approved`, `rejected`, `needs_fix`.
- Mantener reemplazo de imagen con trazabilidad.
- Mantener validacion de taxonomia para aprobar.
- No sincronizar al banco desde esta vista.
- Si se extraen helpers de `review/app.py`, no cambiar el contrato de datos de
  `data/reviewed/<import_id>/reviewed_candidates.json`.

## Vista Sincronizar Banco

Flujo:

1. Listar importaciones revisadas:

   ```python
   list_reviewed_imports(data_dir)
   ```

2. Para el `import_id` seleccionado, cargar resumen:

   ```python
   load_reviewed_candidates_for_bank(data_dir, import_id)
   ```

3. Mostrar conteos de aprobadas y omitidas.
4. Requerir accion explicita del operador con un boton de sincronizacion.
5. Llamar:

   ```python
   sync_reviewed_import_to_bank(
       import_id=import_id,
       data_dir=data_dir,
       taxonomy_path=taxonomy_path,
       db_path=db_path,
   )
   ```

6. Mostrar el reporte:
   - `bank_import_id`;
   - status;
   - importadas;
   - actualizadas;
   - skipped;
   - invalidas;
   - deactivadas;
   - errores y warnings.

Reglas:

- No usar preguntas no aprobadas.
- No modificar candidatos ni revisiones.
- No borrar filas de banco.
- No ocultar errores de taxonomia, licencia o imagen.

## Vista Generar PDF

Flujo:

1. Verificar que `db_path` existe.
2. Obtener opciones de filtros desde el banco activo:

   ```python
   get_bank_filter_options(filters, db_path=db_path)
   count_bank_questions(filters, db_path=db_path)
   ```

3. Construir una solicitud con campos permitidos:

   ```txt
   university
   course
   topic
   subtopic
   difficulty
   source_name
   question_year
   exam_period
   has_correct_answer
   question_count
   include_answer_key
   alias
   watermark_text
   random_seed
   output_dir
   ```

4. Validar disponibilidad antes de generar cuando sea posible.
5. Llamar:

   ```python
   generate_exam_pdf(
       request,
       db_path=db_path,
       output_dir=data_dir / "generated",
   )
   ```

6. Mostrar:
   - `generation_id`;
   - status;
   - disponibles;
   - seleccionadas;
   - errores y warnings;
   - descarga o enlace interno al PDF generado cuando el status sea `success`.

Reglas:

- La solicitud no debe incluir `bank_question_id`, `bank_question_ids`,
  `question_ids` ni `selected_questions`.
- No crear selector de IDs exactos.
- No mostrar un listado completo de preguntas candidatas.
- No escribir rutas internas en `alias` o `watermark_text`.
- Si falla la generacion, mostrar el error y no tratar el PDF como generado.

## Manejo De Errores

Cada capa ya devuelve objetos de reporte con `errors`, `warnings`, `status` y
conteos.

La consola debe:

- mostrar errores como bloqueantes;
- mostrar warnings sin ocultarlos;
- permitir inspeccionar reportes JSON internos cuando ayude al operador;
- no convertir errores en excepciones no manejadas de Streamlit;
- no reintentar automaticamente acciones que escriben datos.

## Seguridad Y Paths

Helpers recomendados:

- `safe_upload_filename(filename) -> str`
- `prepare_uploaded_zip(uploaded_file, data_dir) -> Path`
- `safe_display_path(path, data_dir) -> str`
- `build_exam_request_from_form(form_state) -> dict`

Reglas:

- El nombre de upload debe usar `Path(name).name` y caracteres seguros.
- Un `import_id` elegido por UI debe venir de listas devueltas por loaders
  existentes.
- Un `generation_id` no debe ser escrito manualmente desde la UI.
- El PDF puede descargarse desde la consola interna, pero su contenido no debe
  contener paths internos ni IDs de banco.
- No agregar botones de borrar, limpiar, resetear o regenerar masivo.

## Pruebas

Priorizar tests unitarios de helpers y tests de orquestacion con monkeypatch:

- upload seguro;
- construccion de request de examen sin campos prohibidos;
- conteos de dashboard desde fixtures;
- llamada al importador con parametros correctos;
- llamada a sync de banco con parametros correctos;
- llamada a generador PDF con filtros correctos;
- proteccion contra IDs exactos en request de examen.

Los tests visuales de Streamlit pueden ser manuales en el MVP. La logica critica
debe quedar fuera de funciones dificiles de testear.

## Verificacion Manual

Escenario recomendado:

1. Ejecutar la consola Streamlit.
2. Importar un ZIP fixture valido.
3. Confirmar que los candidatos quedan `pending`.
4. Revisar una pregunta y aprobarla manualmente.
5. Sincronizar el `import_id` al banco.
6. Confirmar conteos de banco activo.
7. Generar un PDF local con filtros.
8. Abrir el PDF y verificar:
   - contiene `generation_id`;
   - contiene imagenes de preguntas;
   - no contiene rutas internas;
   - no contiene `bank_question_id`;
   - respeta clave de respuestas opcional.

## Cierre De Feature

Antes de cerrar:

- confirmar que la consola solo orquesta APIs existentes;
- confirmar que no aprueba desde ZIP;
- confirmar que no sincroniza automaticamente tras revisar;
- confirmar que no genera desde preguntas no aprobadas;
- confirmar que no expone listados completos del banco;
- confirmar que no se implemento Telegram, creditos, pagos ni B2B;
- ejecutar tests relevantes;
- dejar la documentacion alineada si la estructura final difiere del plan.
