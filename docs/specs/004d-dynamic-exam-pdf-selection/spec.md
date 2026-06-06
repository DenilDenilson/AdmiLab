# 004d-dynamic-exam-pdf-selection - Spec

## Objetivo

Mejorar la generacion local de simulacros PDF en el Workbench interno de AdmiLab
para que deje de ser un formulario plano de filtros y se convierta en un flujo
dinamico por pasos basado en perfiles de examen.

La feature debe permitir construir examenes personalizados por temas usando:

```txt
universidad
-> tipo de examen
-> cursos y cuotas del perfil
-> todos los temas o rango de topics por curso
   o rango de subtopics en cursos compuestos como Humanidades
-> disponibilidad agregada
-> generacion PDF aleatoria
```

AdmiLab sigue siendo:

> Un motor de generacion de simulacros personalizados por temas.

Esta spec no implementa Telegram, creditos, pagos, B2B, LMS, CRM, app movil,
cuestionarios online ni un frontend publico. Tampoco permite elegir IDs exactos
de preguntas ni descargar listados completos del banco.

## Por Que Existe

La spec `004-exam-pdf-generation` creo el generador local de PDFs desde filtros
simples. La spec `004c-workbench-review-ux` agrego filtros multiples utiles para
operacion interna.

Para que AdmiLab se acerque mas a examenes reales de admision, el operador no
debe armar manualmente combinaciones planas de filtros. Debe elegir una
universidad, un tipo de examen y luego ajustar temas por curso dentro de cuotas
conocidas.

El producto real no es mostrar el banco. El producto real es convertir el banco
aprobado en practica precisa y trazable:

```txt
perfil de examen
-> seleccion por cuotas y rangos de topics
-> PDF personalizado
```

## Usuarios

- Operador interno: genera PDFs locales con estructura cercana a examenes reales.
- Responsable del banco: valida si hay suficientes preguntas por curso y topic.
- Desarrollador del MVP: necesita contratos claros para perfiles, orden de
  topics, disponibilidad, seleccion por cuotas y UI Streamlit.
- Estudiante futuro: recibira un PDF, pero aun no interactua directamente con
  esta spec.

## Historias De Usuario

- Como operador, quiero seleccionar primero la universidad para ver solo examenes
  disponibles para esa universidad.
- Como operador, quiero elegir el tipo de examen ordinario UNI: aptitud
  academica, matematica o ciencias.
- Como operador, quiero que cada tipo de examen cargue automaticamente cursos y
  cuotas.
- Como operador, quiero elegir por cada curso todos los temas o un rango desde un
  topic hasta otro usando el orden natural de la taxonomia.
- Como operador, quiero ver disponibilidad por curso y por topic antes de generar
  para saber si el banco alcanza.
- Como operador, quiero generar un PDF aleatorio que respete cuotas, filtros y
  solo use preguntas `approved` y `active`.
- Como responsable del producto, quiero que el PDF o su metadata visible conserve
  trazabilidad de examen, fuente, universidad, anio, periodo, curso, topic y
  numero original cuando exista.
- Como operador, quiero poder imprimir una hoja final de respuestas.
- Como responsable del banco, quiero preparar un perfil futuro para Callao con
  cuotas configurables o manuales hasta completar 100 preguntas.

## Alcance

Incluye:

- Nuevo contrato de perfiles de examen en `taxonomy/exam_profiles.yaml`.
- Uso de `order` en cada topic de la taxonomia para definir el orden natural.
- Uso de `order` en subtopics cuando un curso use topics como areas internas,
  como `humanidades` en UNI.
- Validacion de perfiles de examen contra taxonomia existente.
- Validacion de que los topics relevantes tengan `order` unico por curso.
- Wizard Streamlit dependiente del paso anterior:
  - universidad;
  - tipo de examen;
  - cursos y cuotas;
  - seleccion de temas por curso;
  - disponibilidad agregada;
  - generar PDF.
- Perfil obligatorio para UNI con tres tipos de examen ordinario:
  - `aptitud_academica`;
  - `matematica`;
  - `ciencias`.
- Soporte futuro para Callao con un examen ordinario de 100 preguntas y cuotas
  configurables o manuales.
- Selector de preguntas por cuotas del perfil.
- Disponibilidad por curso y por topic, usando los mismos filtros que la
  generacion.
- Generacion aleatoria sin duplicados desde preguntas `approved` y `active`.
- Hoja final de respuestas imprimible cuando se solicite o el flujo lo active.
- Trazabilidad visible en PDF o metadata visible del examen.
- Tests unitarios e integracion para perfiles, orden, wizard, disponibilidad,
  selector, trazabilidad y reglas anti-extraccion.

## Fuera De Alcance

No incluye:

- Redisenar el formato visual fino del PDF.
- Crear un frontend publico para estudiantes.
- Crear quiz online o resolver preguntas dentro de la app.
- Telegram bot.
- Creditos, pagos o limites comerciales.
- B2B.
- LMS, CRM, academia virtual, asistencia, notas o gestion de alumnos.
- Permitir elegir preguntas por IDs exactos.
- Exportar o listar el banco completo.
- Cambiar el flujo de importacion ZIP.
- Aprobar automaticamente preguntas importadas.
- Inventar taxonomia fuera de archivos versionados.

## Perfiles De Examen

Debe crearse o usarse:

```txt
taxonomy/exam_profiles.yaml
```

Este archivo define examenes por universidad, tipos de examen, cursos incluidos y
cuotas. No define el orden natural de topics. El orden natural vive en la
taxonomia de cada universidad mediante un campo `order` en cada topic.

Estructura conceptual recomendada:

```yaml
universities:
  uni:
    exams:
      aptitud_academica:
        label: "Aptitud academica"
        mode: fixed_quotas
        courses:
          - course: razonamiento_matematico
            quota: 25
          - course: razonamiento_verbal
            quota: 25
          - course: humanidades
            allocation: topic_quotas
            topics:
              - topic: comunicacion_y_lengua
                quota: 5
              - topic: literatura
                quota: 5
      matematica:
        label: "Matematica"
        mode: fixed_quotas
        courses:
          - course: aritmetica
            quota: 10
          - course: algebra
            quota: 10
          - course: geometria
            quota: 10
          - course: trigonometria
            quota: 10
      ciencias:
        label: "Ciencias"
        mode: fixed_quotas
        courses:
          - course: fisica
            quota: 20
          - course: quimica
            quota: 20
  callao:
    exams:
      ordinario:
        label: "Ordinario"
        total_questions: 100
        mode: configurable_quotas
```

Reglas:

- Cada `university` debe existir en la taxonomia del proyecto.
- Cada `course` del perfil debe existir en la taxonomia de esa universidad.
- Si un curso se reparte por topics, cada `topic` debe existir bajo ese
  `course`.
- Para `humanidades`, los `topics` representan areas internas o cursos
  especificos de humanidades, y los `subtopics` representan los temas
  seleccionables dentro de cada area.
- Cada cuota fija debe ser un entero positivo.
- Un perfil con `fixed_quotas` debe tener cuotas completas y no depender de
  entrada manual para el total.
- Un perfil con `topic_quotas` dentro de un curso debe cubrir cada topic
  declarado sin compensar automaticamente faltantes con otros topics.
- Un perfil con `configurable_quotas` puede permitir cuotas manuales o
  configurables en UI, pero debe validar que sumen `total_questions`.
- `exam_profiles.yaml` no debe introducir topics, subtopics ni cursos nuevos.
- Si una cuota oficial aun no se conoce, el perfil debe marcarlo explicitamente
  como configurable, pendiente o manual, no inventar una distribucion oficial.

## Orden Natural De Topics

La seleccion por rango usa el campo `order` de cada topic en la taxonomia de la
universidad, por ejemplo en `taxonomy/uni.yaml`.

Caso especial UNI Humanidades:

- `humanidades` es un curso real del banco.
- Sus `topics` son areas internas como Comunicacion, Literatura, Historia,
  Geografia, Economia, Filosofia, Logica, Psicologia e Ingles.
- Sus `subtopics` son los temas que el operador podra seleccionar por rango.
- En este caso, el rango desde/hasta debe usar el `order` de los subtopics
  dentro del topic de Humanidades elegido.

Reglas:

- Cada topic seleccionable por rango debe tener `order`.
- El `order` debe ser unico dentro de cada curso.
- El `order` debe ser comparable numericamente.
- La UI debe mostrar topics en orden ascendente.
- `desde topic` y `hasta topic` deben pertenecer al mismo curso.
- Si `desde.order > hasta.order`, la UI debe bloquear o corregir la seleccion
  antes de generar.
- Si un curso no tiene todos sus topics ordenados, la UI debe mostrar error claro
  y no permitir rango para ese curso hasta corregir la taxonomia.
- El perfil de examen no debe duplicar ni sobreescribir este orden.

## Flujo UNI Obligatorio

1. El operador selecciona universidad `uni`.
2. La UI habilita tres tipos de examen ordinario:
   - `aptitud_academica`;
   - `matematica`;
   - `ciencias`.
3. Cada tipo carga cursos y cuotas:
   - aptitud academica: 25 razonamiento matematico, 25 razonamiento verbal y
     cuotas de humanidades por topic cuando el perfil lo configure, por ejemplo
     5 preguntas por cada topic especifico de `humanidades`;
   - matematica: 10 aritmetica, 10 algebra, 10 geometria, 10 trigonometria;
   - ciencias: 20 fisica, 20 quimica.
4. Por cada curso incluido, el operador selecciona:
   - `todos los temas`; o
   - rango `desde topic` / `hasta topic`.
5. La UI muestra disponibilidad por curso y por topic durante el proceso.
6. El sistema valida que cada cuota pueda cubrirse con preguntas `approved` y
   `active`.
7. El sistema genera un PDF aleatorio respetando cuotas, universidad, tipo de
   examen, cursos, rangos de topics, filtros adicionales permitidos y reglas
   anti-extraccion.

## Flujo Callao Futuro

1. El operador selecciona universidad Callao.
2. La UI muestra un unico examen ordinario de 100 preguntas.
3. Por cada curso incluido o configurado, el operador selecciona todos los temas
   o rango `desde topic` / `hasta topic`.
4. Si las cuotas por curso aun no se conocen, el perfil puede usar cuotas
   configurables o manuales hasta completar 100.
5. La generacion debe validar que la suma de cuotas sea exactamente 100 antes de
   consultar el banco.

Esta spec puede dejar Callao preparado por contrato aunque la primera
implementacion se enfoque en UNI.

## Disponibilidad

La UI debe mostrar conteos agregados, no filas del banco.

Conteos minimos:

- disponibilidad total del examen seleccionado;
- disponibilidad por curso frente a la cuota requerida;
- disponibilidad por topic dentro del rango o seleccion del curso;
- warnings cuando una cuota no pueda cubrirse;
- warnings cuando una pregunta no tenga respuesta si se pide hoja de respuestas.

Reglas:

- Los conteos deben usar los mismos filtros que la generacion.
- Los conteos solo consideran `review_status: approved`.
- Los conteos solo consideran `bank_status: active`.
- No deben contar preguntas con `license_status: restricted`.
- No deben mostrar `bank_question_id`, rutas internas ni listados completos.
- Si no alcanza la disponibilidad de algun curso, la UI debe bloquear la
  generacion o mostrar error antes de crear PDF.

## Seleccion De Preguntas

La seleccion debe respetar cuotas por curso del perfil.

Reglas:

- Seleccionar sin duplicados dentro del mismo PDF.
- Aplicar siempre universidad y tipo de examen.
- Aplicar siempre cursos del perfil.
- Aplicar rangos de topics por curso usando `order`.
- Aplicar solo preguntas `approved` y `active`.
- Excluir preguntas `license_status: restricted`.
- Fallar con mensaje claro si un curso no cubre su cuota.
- No permitir que la solicitud publica o UI interna elija IDs exactos.
- Permitir `random_seed` solo para depuracion interna, no como mecanismo publico
  para reconstruir el banco.
- Registrar seleccion en manifest interno como en specs 004 anteriores.
- Si una cuota esta definida por topic, no compensar automaticamente un topic
  insuficiente con preguntas de otro topic del mismo curso.

## Contenido Y Trazabilidad Del PDF

El formato visual fino del PDF queda fuera de alcance. Aun asi, el PDF o metadata
visible del examen debe incluir trazabilidad suficiente para revision humana.

Como minimo, por examen:

- nombre o codigo de examen;
- universidad;
- tipo de examen;
- fecha de generacion;
- `generation_id`;
- filtros principales;
- marca de agua o alias cuando aplique.

Como minimo, por pregunta o en una tabla visible asociada:

- fuente o examen de origen cuando exista;
- universidad;
- anio;
- periodo;
- curso;
- topic;
- numero original si existe.

Reglas:

- No mostrar IDs internos del banco.
- No mostrar rutas internas.
- No reemplazar la imagen por texto OCR.
- La imagen recortada sigue siendo la representacion principal de la pregunta.
- La hoja final debe poder imprimir respuestas.
- Si una respuesta falta y se incluye hoja de respuestas, debe mostrarse como
  `sin clave` o equivalente claro.

## Reglas Anti-Extraccion Del Banco

- No agregar selector por `bank_question_id`.
- No aceptar `bank_question_id`, `bank_question_ids`, `question_ids` ni
  `selected_questions` en requests construidos por UI.
- No listar preguntas individuales como resultado de disponibilidad.
- No permitir descargas masivas.
- No exponer rutas internas ni IDs de banco en PDF.
- Mantener limite razonable de preguntas por examen.
- Registrar cada generacion en manifest interno.
- Usar seleccion aleatoria dentro de los filtros y cuotas.
- No permitir que un usuario reconstruya el banco completo mediante rangos
  demasiado amplios sin limites operativos.

## Criterios De Aceptacion

- Dado `taxonomy/exam_profiles.yaml`, la validacion confirma que universidades,
  examenes, cursos, modos y cuotas son coherentes con la taxonomia.
- Dado un curso con topics sin `order`, el selector por rango reporta error claro
  y no genera PDF.
- Dado universidad `uni`, la UI muestra `aptitud_academica`, `matematica` y
  `ciencias`.
- Dado examen UNI matematica, la UI carga cuotas 10/10/10/10 para aritmetica,
  algebra, geometria y trigonometria.
- Dado examen UNI ciencias, la UI carga cuotas 20/20 para fisica y quimica.
- Dado un curso incluido, la UI permite todos los temas o rango desde/hasta
  topic en orden taxonomico.
- Dado un rango por curso, la disponibilidad y la generacion usan exactamente
  los topics dentro del rango.
- Dado un curso con disponibilidad menor a su cuota, la generacion falla antes de
  crear un PDF exitoso.
- Dado un banco suficiente, el PDF generado respeta cuotas por curso y solo usa
  preguntas `approved` y `active`.
- Dado que se solicita hoja de respuestas, el PDF agrega una hoja final
  imprimible.
- Dado el PDF generado, se puede ver trazabilidad de examen, fuente,
  universidad, anio, periodo, curso, topic y numero original cuando existan.
- Dado un intento de pasar IDs exactos, la validacion lo rechaza.
- La feature no implementa Telegram, creditos, pagos, B2B, LMS, CRM ni quiz
  online.
