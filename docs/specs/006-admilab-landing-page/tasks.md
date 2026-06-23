# 006-admilab-landing-page - Tasks

## T001 - Preparacion

- [ ] Confirmar rama `006-AdmiLab-landing-page`.
- [ ] Leer `AGENTS.md`.
- [ ] Leer `docs/specs/005-admilab-api/spec.md`.
- [ ] Leer `docs/specs/005-admilab-api/plan.md`.
- [ ] Leer `docs/specs/005-admilab-api/tasks.md`.
- [ ] Leer `docs/admilab-api.md`.
- [ ] Revisar `src/admilab/public_site/form.py`.
- [ ] Revisar `src/admilab/api/app.py`.
- [ ] Confirmar que `/` ya sirve un formulario minimo.
- [ ] Confirmar que esta spec no implementa Telegram, pagos, login, admin,
  dashboard ni generacion de PDFs desde navegador.

## T002 - Tests De Contrato De Landing Publica

- [ ] Agregar test que el HTML renderizado contiene `AdmiLab`.
- [ ] Agregar test que el HTML comunica simulacros personalizados por temas.
- [ ] Agregar test que el HTML aclara que el codigo academico no es cupon.
- [ ] Agregar test que el HTML incluye formulario academico.
- [ ] Agregar test que el HTML referencia `GET /api/catalog`.
- [ ] Agregar test que el HTML referencia `POST /api/codes/encode`.
- [ ] Agregar test que el HTML no referencia endpoints protegidos de usuarios,
  creditos, generaciones o descargas.
- [ ] Agregar test que el HTML no contiene `X-AdmiLab-Service-Token`.

## T003 - Redactar Copy Inicial De Landing

- [ ] Definir headline con marca `AdmiLab`.
- [ ] Definir propuesta de valor de simulacros personalizados por temas.
- [ ] Definir texto breve que aclare que AdmiLab entrega PDFs, no quizzes
  online.
- [ ] Definir seccion "Como funciona".
- [ ] Definir aclaracion de codigo academico.
- [ ] Definir texto de creditos gratis solo si queda claro que la landing no los
  consume.
- [ ] Definir CTA hacia Telegram o placeholder local.
- [ ] Definir contacto u observaciones simples si aplica.
- [ ] Evitar promesas de ingreso, puntaje o disponibilidad ilimitada.
- [ ] Ejecutar tests de contrato de copy.

## T004 - Implementar Estructura HTML Publica

- [ ] Actualizar renderer de `src/admilab/public_site/form.py`.
- [ ] Crear encabezado con marca visible.
- [ ] Crear bloque de propuesta de valor.
- [ ] Crear bloque breve de como funciona.
- [ ] Crear area principal para formulario academico.
- [ ] Crear area de resultado para codigo y preview.
- [ ] Crear bloque de CTA Telegram o placeholder.
- [ ] Crear bloque simple de contacto u observaciones si aplica.
- [ ] Mantener la ruta `/` servida por FastAPI.
- [ ] Ejecutar tests de contrato de landing.

## T005 - Tests De Estilos Y Accesibilidad Basica

- [ ] Agregar test que existen labels asociados a controles principales.
- [ ] Agregar test que el HTML declara idioma `es`.
- [ ] Agregar test que el HTML incluye viewport responsive.
- [ ] Agregar test que hay region o bloque de estado para errores/resultados.
- [ ] Agregar test que no hay texto de boton vacio.
- [ ] Agregar test que existe estilo de foco visible o clase equivalente.
- [ ] Agregar test que el layout no depende de framework frontend externo.

## T006 - Implementar Estilos Sobrios Responsive

- [ ] Definir paleta clara con texto oscuro, grises y verde academico controlado.
- [ ] Definir layout mobile primero.
- [ ] Definir ancho maximo legible para desktop.
- [ ] Asegurar que el formulario sea la experiencia central.
- [ ] Evitar cards anidadas y decoracion pesada.
- [ ] Agregar estilos de foco visible.
- [ ] Agregar estilos de estados de carga, error y resultado.
- [ ] Revisar que los textos largos no se desborden en mobile.
- [ ] Ejecutar tests de estilos y accesibilidad basica.

## T007 - Tests De Carga De Catalogo Y Estados

- [ ] Agregar test o snapshot para estado inicial de carga.
- [ ] Agregar test o fixture para catalogo cargado.
- [ ] Agregar test o fixture para error al cargar catalogo.
- [ ] Agregar test o fixture para catalogo sin universidades.
- [ ] Agregar test o fixture para universidad sin examenes.
- [ ] Agregar test que el frontend no inventa cursos o temas fuera del catalogo.

## T008 - Implementar Carga De Catalogo

- [ ] Cargar catalogo con `fetch('/api/catalog')`.
- [ ] Mostrar estado de carga.
- [ ] Mostrar error claro si falla la carga.
- [ ] Mostrar estado claro si el catalogo esta vacio.
- [ ] Poblar universidades desde catalogo.
- [ ] Poblar examenes segun universidad seleccionada.
- [ ] Poblar cursos, cuotas y topics segun examen seleccionado.
- [ ] No renderizar opciones academicas hardcodeadas salvo placeholders vacios.
- [ ] Ejecutar tests de carga de catalogo y estados.

## T009 - Tests De Seleccion Academica

- [ ] Agregar test o helper para resetear examen al cambiar universidad.
- [ ] Agregar test o helper para resetear cursos al cambiar examen.
- [ ] Agregar test de seleccion `all_topics`.
- [ ] Agregar test de seleccion `topic_range`.
- [ ] Agregar test de seleccion `explicit_topics` desde una lista desplegable
  multiseleccion con varios checkboxes por curso.
- [ ] Agregar test que la lista de `explicit_topics` muestra todos los topics
  disponibles del curso.
- [ ] Agregar test que el resumen de `explicit_topics` refleja los temas
  seleccionados.
- [ ] Agregar test que `explicit_topics` exige al menos un topic seleccionado.
- [ ] Agregar test que un codigo con `explicit_topics` se convierte a request
  dinamico conservando solo los topics seleccionados.
- [ ] Agregar test que no permite enviar seleccion incompleta.
- [ ] Agregar test que no incluye IDs exactos de preguntas en el payload.

## T010 - Implementar Formulario Academico

- [ ] Implementar selector de universidad.
- [ ] Implementar selector de tipo de examen.
- [ ] Renderizar cursos y cuotas derivadas.
- [ ] Implementar modo `all_topics`.
- [ ] Implementar modo `topic_range` con desde/hasta.
- [ ] Implementar modo `explicit_topics` con lista desplegable multiseleccion.
- [ ] Renderizar un checkbox por cada topic del curso dentro de la lista.
- [ ] Permitir seleccionar y deseleccionar varios topics sin perder la
  seleccion.
- [ ] Mostrar resumen compacto de la seleccion explicita por curso.
- [ ] Enviar `topics: [...]` con todos los topic IDs seleccionados.
- [ ] Mostrar error si un curso en `explicit_topics` no tiene topics
  seleccionados.
- [ ] Resetear selecciones incompatibles al cambiar universidad o examen.
- [ ] Validar seleccion antes de enviar.
- [ ] Construir payload publico permitido.
- [ ] Ejecutar tests de seleccion academica.

## T011 - Tests De Generacion De Codigo

- [ ] Agregar test o fixture del payload enviado a `POST /api/codes/encode`.
- [ ] Agregar test que el payload no incluye usuario, creditos ni permisos.
- [ ] Agregar test que el payload no incluye campos de preguntas exactas.
- [ ] Agregar test de estado `generando codigo`.
- [ ] Agregar test de error de encode con mensaje visible.
- [ ] Agregar test de codigo generado visible.
- [ ] Agregar test de accion de copiar codigo cuando el navegador lo permita.

## T012 - Implementar Generacion Y Copia De Codigo

- [ ] Enviar seleccion a `POST /api/codes/encode`.
- [ ] Mostrar estado mientras se genera codigo.
- [ ] Mostrar errores de API de forma legible.
- [ ] Mostrar codigo academico generado.
- [ ] Mostrar explicacion de que el codigo no es cupon ni consume creditos.
- [ ] Implementar boton de copiar codigo.
- [ ] Agregar fallback si `navigator.clipboard` no esta disponible.
- [ ] Evitar guardar datos personales en almacenamiento local.
- [ ] Ejecutar tests de generacion de codigo.

## T013 - Tests De Preview O Resumen

- [ ] Agregar test que usa `preview_url` cuando la API lo devuelve.
- [ ] Agregar test que llama `GET /api/codes/{code}/preview` solo para codigos
  generados.
- [ ] Agregar test que muestra universidad y examen en resumen.
- [ ] Agregar test que muestra cursos y modos seleccionados.
- [ ] Agregar test que muestra warnings sin romper la pagina.
- [ ] Agregar test que degrada a resumen local si el preview no esta disponible.

## T014 - Implementar Preview O Resumen De Codigo

- [ ] Leer `preview_url` desde respuesta de encode cuando exista.
- [ ] Consultar preview con endpoint publico.
- [ ] Mostrar universidad, examen, cursos y temas de forma legible.
- [ ] Mostrar warnings de preview de forma sobria.
- [ ] Mostrar resumen local si el preview falla o no existe.
- [ ] No mostrar rutas internas, IDs de banco ni preguntas individuales.
- [ ] Ejecutar tests de preview o resumen.

## T015 - Tests De CTA Telegram Y Contacto

- [ ] Agregar test que existe CTA o placeholder de Telegram.
- [ ] Agregar test que el copy no afirma que el bot esta listo si no hay URL
  configurada.
- [ ] Agregar test que el CTA usa el codigo generado cuando aplique.
- [ ] Agregar test que contacto u observaciones no llama endpoint protegido sin
  token.
- [ ] Agregar test que la landing no llama `POST /api/feedback` si el endpoint
  requiere token de servicio.

## T016 - Implementar CTA Telegram Y Contacto Simple

- [ ] Agregar placeholder local para Telegram.
- [ ] Soportar URL configurable de Telegram si existe una configuracion segura.
- [ ] Actualizar CTA despues de generar codigo.
- [ ] Permitir copiar instrucciones junto al codigo si ayuda al usuario.
- [ ] Agregar contacto u observaciones simples sin crear CRM ni dashboard.
- [ ] No llamar endpoints protegidos desde el navegador.
- [ ] Ejecutar tests de CTA Telegram y contacto.

## T017 - Tests De Seguridad Publica

- [ ] Agregar test que el JS no referencia `/api/users`.
- [ ] Agregar test que el JS no referencia `/api/generations/from-code`.
- [ ] Agregar test que el JS no referencia endpoints de descarga de PDFs.
- [ ] Agregar test que el JS no contiene token de servicio.
- [ ] Agregar test que el HTML no expone rutas internas.
- [ ] Agregar test que el resultado no muestra preguntas individuales.
- [ ] Agregar test que los errores renderizados no imprimen trazas internas.

## T018 - Ajustes De Seguridad Publica

- [ ] Revisar endpoints usados por el frontend.
- [ ] Eliminar cualquier llamada a endpoints protegidos.
- [ ] Asegurar que no se incrustan tokens en HTML o JS.
- [ ] Asegurar que no se exponen rutas internas.
- [ ] Asegurar que no se muestran preguntas individuales ni IDs de banco.
- [ ] Normalizar mensajes de error visibles.
- [ ] Ejecutar tests de seguridad publica.

## T019 - Documentacion Local

- [ ] Actualizar `docs/admilab-api.md` o documentacion equivalente con la landing.
- [ ] Documentar comando para levantar FastAPI localmente.
- [ ] Documentar URL `http://127.0.0.1:8000/`.
- [ ] Documentar flujo manual catalogo -> seleccion -> codigo -> preview.
- [ ] Documentar que Telegram queda fuera de esta spec.
- [ ] Documentar que la landing no genera PDFs ni consume creditos.
- [ ] Documentar endpoints publicos usados por la landing.

## T020 - Verificacion Manual De Landing

- [ ] Levantar API con Uvicorn.
- [ ] Abrir `/`.
- [ ] Confirmar que la marca `AdmiLab` es visible en el primer viewport.
- [ ] Confirmar que el copy explica simulacros personalizados por temas.
- [ ] Confirmar que el catalogo carga sin errores.
- [ ] Seleccionar UNI y un tipo de examen.
- [ ] Seleccionar todos los temas para un examen disponible.
- [ ] Generar codigo academico.
- [ ] Copiar codigo.
- [ ] Revisar preview o resumen.
- [ ] Confirmar que no se genera PDF desde navegador.
- [ ] Confirmar que no se llaman endpoints protegidos en la consola/red.
- [ ] Ejecutar tests relevantes.
- [ ] Revisar que el worktree no tenga cambios no relacionados.
