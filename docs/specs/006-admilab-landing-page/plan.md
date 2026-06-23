# 006-admilab-landing-page - Plan

## Enfoque General

Convertir el formulario minimo de `005-admilab-api` en una landing publica
inicial, manteniendo una arquitectura conservadora.

El flujo de implementacion recomendado es:

```txt
FastAPI /
-> HTML/CSS/JS estatico o render simple
-> GET /api/catalog
-> seleccion academica en navegador
-> POST /api/codes/encode
-> preview/resumen
-> CTA o placeholder de Telegram
```

La landing debe usar la API como fuente de verdad. No debe reimplementar
taxonomia, perfiles, validacion de codigos ni generacion de PDFs.

## Arquitectura Propuesta

Mantener el modulo existente:

```txt
src/admilab/public_site/
```

Archivos posibles:

```txt
src/admilab/public_site/form.py
src/admilab/public_site/templates/
src/admilab/public_site/static/
```

La implementacion final puede quedarse en un solo renderer Python si el resultado
permanece claro y testeable. Si el HTML/CSS/JS crece, separar plantillas y
assets estaticos es preferible a crear un framework frontend.

No mover codigo de API sin necesidad. La ruta `/` puede seguir en
`src/admilab/api/app.py` y delegar el HTML a `admilab.public_site`.

## Dependencias

No agregar dependencias frontend.

Stack recomendado:

```txt
HTML
CSS
JavaScript nativo
FastAPI
```

Solo considerar una dependencia nueva si:

- resuelve una limitacion concreta;
- evita complejidad real;
- queda documentada en esta spec o en una decision posterior;
- no convierte la landing en una app frontend pesada.

## Paso 1 - Preparacion

Confirmar antes de editar codigo:

- rama de trabajo esperada `006-AdmiLab-landing-page`;
- `005-admilab-api` implementado como base;
- `/` sirve actualmente un formulario minimo;
- `GET /api/catalog` funciona;
- `POST /api/codes/encode` funciona;
- `GET /api/codes/{code}/preview` funciona o se degrada de forma limpia;
- no se implementara Telegram, pagos, login, admin, dashboard ni generacion de
  PDFs desde navegador en esta spec.

## Paso 2 - Contrato De Frontend Publico

Definir el contrato que la landing espera consumir:

```txt
GET /api/catalog
POST /api/codes/encode
GET /api/codes/{code}/preview
```

Validar que el frontend solo construye payloads con campos academicos:

```txt
university
exam_type
course_selections
course
mode
from_topic
to_topic
topics
```

Campos prohibidos desde el formulario:

```txt
user_id
credits
generation_id
bank_question_id
bank_question_ids
question_ids
selected_questions
service_token
```

## Paso 3 - Contenido Y Copy

Definir copy inicial dentro del renderer o en una estructura pequena que pueda
probarse.

Bloques minimos:

- marca `AdmiLab`;
- propuesta de valor;
- explicacion breve de como funciona;
- aclaracion de codigo academico;
- CTA hacia Telegram o placeholder local;
- contacto u observaciones simples si aplica.

Reglas:

- el copy debe ser sobrio;
- no debe prometer ingreso ni puntajes;
- no debe vender el banco completo;
- no debe presentar el codigo como cupon;
- si menciona creditos gratis, debe aclarar que la landing no consume creditos.

## Paso 4 - Layout Visual

Construir una pagina simple con dos zonas principales:

```txt
encabezado / propuesta de valor
formulario academico y resultado
```

Recomendaciones:

- marca visible en el primer viewport;
- formulario como experiencia central;
- ancho maximo legible;
- mobile primero;
- desktop con jerarquia clara;
- evitar decoracion pesada;
- evitar cards anidadas;
- mantener paleta clara con verde academico controlado.

Estados visuales:

- cargando catalogo;
- error al cargar catalogo;
- catalogo sin universidades o examenes;
- formulario listo;
- generando codigo;
- codigo generado;
- error de validacion o API.

## Paso 5 - Formulario Academico

El formulario debe renderizarse desde el catalogo.

Comportamiento:

1. Cargar catalogo al abrir la pagina.
2. Poblar universidades.
3. Al seleccionar universidad, poblar examenes disponibles.
4. Al seleccionar examen, renderizar cursos y cuotas.
5. Para cada curso, permitir modo de seleccion.
6. Para `all_topics`, no enviar rango.
7. Para `topic_range`, enviar `from_topic` y `to_topic`.
8. Para `explicit_topics`, mostrar una lista desplegable multiseleccion con
   checkboxes por topic y enviar `topics` con los IDs seleccionados.
9. Resetear selecciones incompatibles al cambiar universidad o examen.
10. Rechazar envio si faltan selecciones requeridas o si un curso en
   `explicit_topics` no tiene ningun topic seleccionado.
11. Cubrir con test que un codigo generado con `explicit_topics` puede
    convertirse a request dinamico y mantiene solo los topics elegidos.
12. Mostrar un resumen compacto de la seleccion explicita para que el usuario
    sepa cuantos temas marco antes de generar el codigo.

La landing no debe mostrar preguntas individuales ni IDs de banco.

## Paso 6 - Codigo Y Preview

Al enviar:

1. Construir payload publico.
2. Llamar `POST /api/codes/encode`.
3. Mostrar el codigo.
4. Permitir copiar el codigo.
5. Si la respuesta trae `preview_url`, cargar preview.
6. Si no hay preview disponible, mostrar resumen local desde la seleccion.
7. Mostrar warnings de preview de forma sobria.

La UI debe explicar que el codigo:

- representa una seleccion academica;
- no consume creditos;
- no es cupon;
- se usara despues en Telegram o canal de entrega.

## Paso 7 - CTA Telegram / Placeholder

Agregar CTA preparado para Telegram sin implementar el bot.

Opciones:

- si existe una URL configurable de Telegram, mostrar boton/enlace;
- si no existe, mostrar placeholder local como "Copia este codigo y guardalo
  para el bot de Telegram".

La landing no debe simular generacion real ni prometer que el bot ya esta listo
si no lo esta.

## Paso 8 - Contacto U Observaciones

Agregar un bloque simple de contacto u observaciones solo si mantiene el alcance
liviano.

Opciones permitidas:

- mailto;
- texto de contacto;
- enlace externo configurable;
- nota breve para reportar problemas.

No crear bandeja de soporte, login, CRM ni dashboard.

Si se usa `POST /api/feedback`, confirmar si el endpoint esta protegido por
token. Si requiere token de servicio, no llamarlo desde el navegador.

## Paso 9 - Tests

Priorizar tests que no dependan de un navegador real:

- render HTML contiene marca, copy central y formulario;
- HTML no contiene tokens de servicio;
- HTML/JS referencia solo endpoints publicos permitidos;
- JS construye payload sin campos prohibidos;
- cambios de universidad/examen resetean estado dependiente si la logica se
  extrae a helpers testeables;
- estados de error y catalogo vacio estan presentes;
- flujo catalogo -> encode -> preview queda cubierto con tests de contrato o
  snapshots.

Si se agregan assets estaticos, testear que la app los sirva correctamente o que
las rutas renderizadas existan.

## Paso 10 - Documentacion Y Verificacion Manual

Actualizar documentacion publica o de desarrollo con:

```txt
PYTHONPATH=src venv/bin/uvicorn admilab.api.app:app --reload
```

Checklist manual:

- abrir `http://127.0.0.1:8000/`;
- confirmar marca y propuesta de valor;
- cargar catalogo;
- seleccionar UNI y un tipo de examen;
- seleccionar todos los temas o rango;
- generar codigo;
- copiar codigo;
- revisar preview/resumen;
- confirmar que no se genera PDF desde la landing;
- confirmar que la consola del navegador no muestra errores.

## Seguridad MVP

Revisar antes de cerrar:

- no hay token de servicio en HTML o JS;
- no se llaman endpoints protegidos;
- no se exponen rutas internas;
- no se exponen preguntas individuales;
- no se exponen IDs exactos de banco;
- no se almacenan datos personales sensibles;
- errores de API no imprimen trazas internas.

## Cierre

La spec se considera lista cuando:

- `/` sirve una landing publica sobria;
- el formulario genera codigos academicos desde catalogo real;
- el usuario entiende que el codigo se usara en Telegram despues;
- no hay generacion de PDFs desde navegador;
- no hay llamadas a endpoints protegidos;
- existen tests relevantes;
- la documentacion local permite revisar la landing.
