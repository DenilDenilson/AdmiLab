# 006-admilab-landing-page - Spec

## Objetivo

Crear la primera landing page publica de AdmiLab como cara visible del producto:
sobria, minimalista, academica y enfocada en explicar una idea simple.

```txt
estudiante elige universidad, examen, cursos y temas
-> AdmiLab genera un codigo academico compacto
-> el codigo se usara despues en Telegram para pedir el simulacro PDF
```

La landing debe mejorar la pagina minima creada en `005-admilab-api` sin cambiar
el alcance de la API ni convertir el navegador en un canal de generacion de PDFs.

Esta spec no implementa Telegram. La landing prepara el camino para Telegram,
pero por ahora solo genera y muestra codigos academicos desde endpoints publicos
seguros.

## Por Que Existe

AdmiLab necesita una primera cara publica para explicar que el producto no es un
LMS, no es un quiz online y no es una academia virtual.

El mensaje central debe ser:

> AdmiLab genera simulacros personalizados por temas.

La landing permite validar la propuesta con estudiantes antes de construir
pagos, dashboard, autenticacion completa o marketing avanzado. Tambien permite
probar el contrato publico de `GET /api/catalog` y `POST /api/codes/encode`
desde una experiencia real de seleccion academica.

## Usuarios

- Estudiante preuniversitario: entiende rapidamente que puede armar una practica
  por temas y obtener un codigo academico para pedirla despues.
- Operador de producto: puede compartir una pagina publica simple durante la
  validacion temprana de AdmiLab.
- Desarrollador del MVP: mantiene una frontera clara entre landing publica,
  API publica segura y generacion protegida de PDFs.

## Historias De Usuario

- Como estudiante, quiero entender en pocos segundos que AdmiLab genera
  simulacros personalizados por temas.
- Como estudiante, quiero elegir universidad, tipo de examen, cursos y temas
  desde un formulario claro.
- Como estudiante, quiero obtener un codigo corto que represente mi seleccion
  academica.
- Como estudiante, quiero ver un resumen legible de lo que seleccione antes de
  enviar el codigo a otro canal.
- Como estudiante, quiero saber que el codigo no es un cupon ni un pago.
- Como operador, quiero mostrar una invitacion clara hacia Telegram cuando el bot
  exista, o un placeholder local mientras no exista.
- Como desarrollador, quiero que la landing solo consuma endpoints publicos
  seguros y no llame endpoints protegidos desde el navegador.

## Decisiones

- Stack:
  - HTML;
  - CSS;
  - JavaScript sin framework pesado;
  - servido por FastAPI desde el repositorio actual.
- La landing vive en el mismo proceso FastAPI durante el MVP.
- La ruta publica principal es `/`.
- La landing consume:
  - `GET /api/catalog`;
  - `POST /api/codes/encode`;
  - `GET /api/codes/{code}/preview` si aplica para resumen.
- La landing no consume desde el navegador:
  - `POST /api/users`;
  - `GET /api/users/{user_id}/credits`;
  - `POST /api/generations/from-code`;
  - endpoints de descarga de PDFs;
  - cualquier endpoint protegido por token de servicio.
- El codigo academico compacto no es cupon, permiso, validacion de pago ni
  estado de uso.
- El codigo academico solo representa selecciones academicas.
- Telegram queda fuera de esta spec.
- Pagos, autenticacion completa, admin, dashboard y landing final de marketing
  quedan fuera de esta spec.
- No se agrega framework frontend pesado salvo que una limitacion concreta del
  MVP lo justifique y quede documentada.

## Alcance

Incluye:

- Landing publica inicial en `/`.
- Identidad visual clara de AdmiLab.
- Tono sobrio, minimalista y academico.
- Copy inicial de propuesta de valor.
- Seccion breve de como funciona.
- Formulario publico para seleccionar:
  - universidad;
  - tipo de examen;
  - cursos derivados del catalogo;
  - modo por curso;
  - todos los temas;
  - rango desde/hasta;
  - temas especificos mediante una lista desplegable multiseleccion con
    checkboxes por curso.
- Generacion de codigo academico con `POST /api/codes/encode`.
- Preview o resumen legible del codigo cuando este disponible.
- CTA hacia Telegram cuando exista, o placeholder local mientras no exista.
- Mencion de creditos gratis de bienvenida solo si el copy aclara que se usan en
  el canal de generacion futuro o confiable, no en la landing.
- Contacto u observaciones simples cuando aplique, sin crear un sistema de
  soporte complejo.
- Estados de carga, error, catalogo vacio y codigo generado.
- Layout responsive para mobile y desktop.
- Accesibilidad basica:
  - labels reales;
  - foco visible;
  - contraste suficiente;
  - mensajes de error legibles;
  - formulario navegable con teclado.
- Tests de render, contrato de endpoints consumidos y comportamiento principal
  del formulario.
- Documentacion local para levantar y revisar la landing.

## Fuera De Alcance

No incluye:

- Telegram bot.
- Webhook de Telegram.
- Generacion de PDFs desde navegador.
- Creacion de usuarios publicos desde la landing.
- Consulta de creditos desde la landing.
- Pagos reales.
- Pasarela de pago.
- Cupones.
- Login web.
- Autenticacion completa.
- Admin panel.
- Dashboard.
- Landing final de marketing.
- A/B testing.
- CMS.
- Framework frontend pesado.
- App movil.
- LMS, CRM, aula virtual o quiz online.
- Exponer preguntas individuales.
- Exponer IDs exactos de preguntas.
- Exponer rutas internas, hashes o datos del banco.

## Flujo Publico Esperado

```txt
Usuario abre /
-> landing carga GET /api/catalog
-> usuario lee propuesta de valor
-> usuario elige universidad y tipo de examen
-> landing muestra cursos, cuotas y temas disponibles
-> usuario ajusta selecciones por curso
-> landing envia POST /api/codes/encode
-> API devuelve codigo academico compacto
-> landing muestra codigo y resumen
-> landing indica que el codigo se enviara al futuro bot de Telegram
```

Si existe preview:

```txt
codigo generado
-> landing consulta GET /api/codes/{code}/preview
-> landing muestra resumen academico legible
```

## Mensaje Y Copy Inicial

La landing debe comunicar con pocas palabras:

- AdmiLab genera simulacros personalizados por temas.
- El estudiante elige lo que ya estudio.
- El sistema crea un codigo academico compacto.
- Ese codigo servira para pedir el PDF por Telegram cuando el canal este
  disponible.
- AdmiLab no es un quiz online; el entregable principal es un PDF de practica.

Copy base sugerido:

```txt
AdmiLab
Simulacros personalizados por temas para admision.

Elige universidad, tipo de examen y temas que ya estudiaste. AdmiLab genera un
codigo academico compacto para preparar tu simulacro en PDF desde el canal de
entrega.
```

Seccion "Como funciona":

```txt
1. Elige tu universidad y examen.
2. Selecciona cursos y temas.
3. Copia tu codigo academico.
4. Usalo en Telegram cuando el bot este disponible.
```

Si se mencionan creditos gratis:

```txt
Los nuevos usuarios tendran creditos de bienvenida para generar simulacros en el
canal de entrega. El codigo de esta pagina no consume creditos.
```

El copy no debe prometer ingreso, puntajes, disponibilidad ilimitada ni uso
comercial de preguntas sin revision legal.

## Identidad Visual

La identidad debe ser:

- sobria;
- academica;
- minimalista;
- clara;
- usable en mobile.

Reglas:

- Usar `AdmiLab` como marca principal visible en el primer viewport.
- Evitar aspecto de academia generica, dashboard administrativo o landing
  exageradamente comercial.
- Evitar ilustraciones decorativas innecesarias.
- Usar una paleta controlada con fondo claro, texto oscuro, grises y verde
  academico.
- No imitar visualmente examenes oficiales ni instituciones educativas.
- No llenar la pagina de cards decorativas.
- El formulario debe sentirse como la experiencia central, no como un bloque
  secundario.

## Formulario Academico

El formulario debe derivar sus opciones desde `GET /api/catalog`.

Debe permitir:

- seleccionar universidad disponible;
- seleccionar tipo de examen disponible para esa universidad;
- ver cursos y cuotas derivadas del examen;
- elegir modo por curso:
  - todos los temas;
  - rango desde/hasta;
  - temas especificos mediante lista desplegable multiseleccion con checkboxes;
- generar codigo academico;
- copiar codigo;
- ver resumen o preview.

Reglas:

- No inventar universidades, examenes, cursos, temas ni subtemas en el frontend.
- Si el catalogo esta vacio o falla, mostrar error claro y accion de reintento.
- Al cambiar universidad, resetear examen y selecciones incompatibles.
- Al cambiar examen, resetear cursos y temas incompatibles.
- Si el usuario elige temas especificos en un curso, mostrar una lista
  desplegable/multiselect que contenga un checkbox por cada topic disponible de
  ese curso.
- La lista de temas especificos debe permitir marcar varios topics sin cerrar o
  perder la seleccion de los ya marcados.
- La UI debe mostrar un resumen compacto de los topics marcados, por ejemplo
  `3 temas seleccionados` o los nombres si son pocos.
- Si el usuario elige temas especificos, enviar `mode: explicit_topics` y
  `topics: [...]` con los IDs seleccionados.
- No permitir generar codigo con `explicit_topics` si no hay al menos un topic
  seleccionado para ese curso.
- No permitir enviar payloads con IDs exactos de preguntas.
- No mostrar conteos o detalles que faciliten reconstruir el banco.
- No generar PDFs ni reservar creditos.

## Codigo Academico

El codigo mostrado debe ser tratado como selector academico.

La landing debe explicar:

- representa universidad, examen y temas seleccionados;
- puede copiarse y compartirse;
- no es cupon;
- no consume credito;
- no garantiza generacion si luego no hay disponibilidad o creditos;
- no contiene usuario ni permiso.

La UI debe incluir una accion clara para copiar el codigo y, cuando aplique, una
accion para abrir Telegram o mostrar instrucciones temporales.

## Seguridad Publica

La landing debe mantener una superficie publica limitada.

Reglas:

- Consumir solo endpoints publicos seguros.
- No incluir tokens de servicio en HTML, JS, cookies ni almacenamiento local.
- No llamar endpoints protegidos desde el navegador.
- No exponer rutas internas.
- No exponer IDs del banco ni preguntas individuales.
- No permitir descargas masivas.
- No registrar datos personales sensibles.
- No presentar el codigo academico como autorizacion de generacion.

## Criterios De Aceptacion

- La ruta `/` muestra una landing publica con marca `AdmiLab` visible.
- La propuesta de valor comunica simulacros personalizados por temas.
- La pagina aclara que AdmiLab no es quiz online y que el entregable es PDF.
- La landing carga catalogo desde `GET /api/catalog`.
- El formulario permite seleccionar universidad, examen, cursos y temas desde el
  catalogo.
- El formulario genera un codigo con `POST /api/codes/encode`.
- La pagina muestra el codigo academico y un resumen legible.
- La pagina permite copiar el codigo.
- El codigo se presenta como seleccion academica, no como cupon ni validacion.
- Una seleccion con temas especificos genera un codigo que el generador puede
  convertir a request dinamico conservando solo esos topics seleccionados.
- La landing no llama endpoints protegidos desde el navegador.
- La landing no genera PDFs desde el navegador.
- La landing no expone preguntas, IDs de banco, rutas internas ni hashes.
- La pagina tiene estados claros de carga, error y catalogo vacio.
- La pagina es usable en mobile y desktop.
- La pagina conserva foco visible, labels y contraste suficiente.
- Existen tests relevantes del render y del flujo catalogo -> encode -> preview.
- La documentacion explica como levantar y revisar la landing localmente.
