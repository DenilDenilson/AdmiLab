# 007-telegram-bot - Tasks

## T001 - Preparacion

- [ ] Confirmar rama `007-telegram-bot`.
- [ ] Leer `AGENTS.md`.
- [ ] Leer `docs/specs/005-admilab-api/spec.md`.
- [ ] Leer `docs/specs/005-admilab-api/plan.md`.
- [ ] Leer `docs/specs/005-admilab-api/tasks.md`.
- [ ] Leer `docs/specs/006-admilab-landing-page/spec.md`.
- [ ] Leer `docs/specs/006-admilab-landing-page/plan.md`.
- [ ] Confirmar endpoints actuales de preview, usuarios, creditos, generacion y
  descarga de PDFs.
- [ ] Confirmar uso de `python-telegram-bot` como dependencia del bot.
- [ ] Confirmar que el MVP usa polling local y no webhook publico.
- [ ] Confirmar que el codigo AD2 no es cupon ni validacion de pago.
- [ ] Confirmar que esta spec no implementa pagos reales, admin, dashboard,
  landing, Callao ni B2B.

## T002 - Definir Contratos Internos Del Bot

- [ ] Definir estructura de paquete `src/admilab/telegram_bot/`.
- [ ] Definir settings requeridos.
- [ ] Definir modelos internos para usuario Telegram.
- [ ] Definir modelo de input parseado.
- [ ] Definir modelo de preview.
- [ ] Definir modelo de creditos.
- [ ] Definir modelo de generacion pendiente.
- [ ] Definir modelo de resultado de generacion.
- [ ] Definir errores de dominio del bot.
- [ ] Agregar tests de instanciacion de modelos o contratos internos.

## T003 - Tests De Parser De Comandos Y Codigo AD2

- [ ] Agregar test para parsear `/start`.
- [ ] Agregar test para parsear `/help`.
- [ ] Agregar test para parsear `/credits`.
- [ ] Agregar test para parsear `/cancel`.
- [ ] Agregar test para comando desconocido.
- [ ] Agregar test para texto vacio.
- [ ] Agregar test para codigo AD2 valido pegado como texto.
- [ ] Agregar test para normalizar minusculas a mayusculas.
- [ ] Agregar test para trim de espacios externos.
- [ ] Agregar test para codigo AD2 mal escrito.
- [ ] Agregar test para texto que no parece codigo.

## T004 - Implementar Parser De Comandos Y Codigo AD2

- [ ] Crear `src/admilab/telegram_bot/parser.py`.
- [ ] Implementar parseo de comandos conocidos.
- [ ] Implementar deteccion de comando desconocido.
- [ ] Implementar normalizacion segura de codigo AD2.
- [ ] Implementar rechazo de entradas claramente invalidas.
- [ ] Mantener validacion real de checksum delegada a API.
- [ ] Evitar aceptar paths, URLs internas o IDs exactos de preguntas.
- [ ] Ejecutar tests de parser.

## T005 - Tests De Mensajes Publicos

- [ ] Agregar test que `/start` explica simulacros PDF personalizados.
- [ ] Agregar test que `/start` pide pegar codigo AD2.
- [ ] Agregar test que `/help` lista comandos soportados.
- [ ] Agregar test que mensajes aclaran que el codigo AD2 no es cupon.
- [ ] Agregar test que mensajes aclaran que la generacion usa creditos.
- [ ] Agregar test que mensajes no repiten el costo de creditos en cada
  respuesta.
- [ ] Agregar test que mensajes no prometen pagos reales ni recargas.
- [ ] Agregar test que mensajes suenan a apoyo al postulante, sin prometer
  gratuidad ilimitada.
- [ ] Agregar test que mensajes no presentan Telegram como quiz online.
- [ ] Agregar test que errores no contienen stack traces.
- [ ] Agregar test que errores no contienen tokens ni rutas internas.

## T006 - Implementar Mensajes Y Builders De Resumen

- [ ] Crear `src/admilab/telegram_bot/messages.py`.
- [ ] Implementar mensaje de bienvenida.
- [ ] Implementar mensaje de ayuda.
- [ ] Implementar mensaje de creditos.
- [ ] Implementar mensaje de codigo invalido.
- [ ] Implementar resumen de preview.
- [ ] Implementar mensaje de creditos insuficientes.
- [ ] Implementar mensaje de confirmacion.
- [ ] Implementar mensaje de generacion en progreso.
- [ ] Implementar mensaje de entrega exitosa.
- [ ] Implementar mensajes de error de API.
- [ ] Mantener tono de apoyo sobrio al postulante, sin prometer que el producto
  se regala.
- [ ] Mencionar costo de credito solo en puntos de decision o error relevante.
- [ ] Ejecutar tests de mensajes publicos.

## T007 - Tests De Settings Y Seguridad De Configuracion

- [ ] Agregar test que settings leen `ADMILAB_TELEGRAM_BOT_TOKEN`.
- [ ] Agregar test que settings leen `ADMILAB_API_BASE_URL`.
- [ ] Agregar test que settings leen `ADMILAB_API_SERVICE_TOKEN`.
- [ ] Agregar test que falta de token Telegram falla al iniciar bot real.
- [ ] Agregar test que falta de token de servicio falla para cliente real.
- [ ] Agregar test que representacion de settings no imprime tokens completos.
- [ ] Agregar test que timeout tiene valor por defecto razonable.

## T008 - Implementar Settings Del Bot

- [ ] Crear `src/admilab/telegram_bot/settings.py`.
- [ ] Leer variables de entorno requeridas.
- [ ] Definir timeout por defecto.
- [ ] Normalizar base URL de API.
- [ ] Validar configuracion para runtime real.
- [ ] Permitir settings fake para tests.
- [ ] Ocultar tokens en `repr` o logs.
- [ ] Ejecutar tests de settings y seguridad de configuracion.

## T009 - Tests Del Cliente De API

- [ ] Agregar test para `GET /api/codes/{code}/preview`.
- [ ] Agregar test para preview con codigo AD2 mal escrito reportado por API.
- [ ] Agregar test para `POST /api/users` con provider `telegram`.
- [ ] Agregar test para `GET /api/users/{user_id}/credits`.
- [ ] Agregar test para creditos insuficientes.
- [ ] Agregar test para `POST /api/generations/from-code`.
- [ ] Agregar test para descarga de PDF principal.
- [ ] Agregar test para descarga de PDF de claves.
- [ ] Agregar test para timeout.
- [ ] Agregar test para API no disponible.
- [ ] Agregar test que errores no filtran token de servicio.
- [ ] Agregar test que respuestas publicas no exponen rutas internas.

## T010 - Implementar Cliente De API

- [ ] Crear `src/admilab/telegram_bot/api_client.py`.
- [ ] Construir URLs desde `ADMILAB_API_BASE_URL`.
- [ ] Agregar header de token de servicio solo hacia la API.
- [ ] Implementar `preview_code`.
- [ ] Implementar `create_or_get_telegram_user`.
- [ ] Implementar `get_credits`.
- [ ] Implementar `generate_from_code`.
- [ ] Implementar `download_main_pdf`.
- [ ] Implementar `download_answer_key_pdf`.
- [ ] Aplicar timeouts.
- [ ] Mapear errores HTTP a errores de dominio.
- [ ] Sanitizar errores y logs.
- [ ] Ejecutar tests del cliente de API.

## T011 - Tests De Handlers Basicos

- [ ] Agregar test de handler `/start`.
- [ ] Agregar test de handler `/help`.
- [ ] Agregar test de handler `/credits` con usuario nuevo.
- [ ] Agregar test de handler `/credits` con usuario existente.
- [ ] Agregar test de handler `/cancel` sin estado pendiente.
- [ ] Agregar test de handler `/cancel` con estado pendiente.
- [ ] Agregar test de comando desconocido.
- [ ] Agregar test que `/credits` no muestra ledger completo.

## T012 - Implementar Handlers Basicos

- [ ] Crear `src/admilab/telegram_bot/handlers.py`.
- [ ] Implementar handler `/start`.
- [ ] Implementar handler `/help`.
- [ ] Implementar handler `/credits`.
- [ ] Implementar handler `/cancel`.
- [ ] Implementar handler de comando desconocido.
- [ ] Conectar handlers con mensajes y cliente de API.
- [ ] Evitar consumo de credito en comandos basicos.
- [ ] Ejecutar tests de handlers basicos.

## T013 - Tests De Preview Y Creditos

- [ ] Agregar test que un codigo AD2 valido llama preview.
- [ ] Agregar test que preview muestra universidad.
- [ ] Agregar test que preview muestra examen o perfil.
- [ ] Agregar test que preview muestra cursos y seleccion academica.
- [ ] Agregar test que preview muestra warnings si la API los devuelve.
- [ ] Agregar test que despues de preview crea o recupera usuario Telegram.
- [ ] Agregar test que despues de preview consulta creditos.
- [ ] Agregar test que saldo suficiente muestra boton de confirmacion.
- [ ] Agregar test que creditos insuficientes no muestra generacion disponible.
- [ ] Agregar test que preview no llama generacion.

## T014 - Implementar Flujo De Preview Y Creditos

- [ ] Implementar handler de texto para posible codigo AD2.
- [ ] Normalizar codigo con parser.
- [ ] Rechazar codigo claramente invalido antes de API.
- [ ] Llamar preview de API.
- [ ] Crear o recuperar usuario Telegram.
- [ ] Consultar creditos.
- [ ] Construir estado pendiente.
- [ ] Mostrar resumen academico.
- [ ] Mostrar saldo y costo de 1 credito.
- [ ] Mostrar confirmacion si saldo es suficiente.
- [ ] Mostrar mensaje de creditos insuficientes si saldo menor a 1.
- [ ] Ejecutar tests de preview y creditos.

## T015 - Tests De Confirmacion

- [ ] Agregar test que no se genera sin confirmacion.
- [ ] Agregar test que callback de confirmacion requiere estado pendiente.
- [ ] Agregar test que callback de cancelacion limpia estado pendiente.
- [ ] Agregar test que confirmacion usa el codigo AD2 normalizado.
- [ ] Agregar test que confirmacion usa el usuario API correcto.
- [ ] Agregar test que doble confirmacion no dispara dos generaciones.
- [ ] Agregar test que confirmacion con estado expirado muestra error claro.

## T016 - Implementar Confirmacion Y Estado Pendiente

- [ ] Crear `src/admilab/telegram_bot/state.py`.
- [ ] Implementar almacenamiento simple de generacion pendiente.
- [ ] Implementar expiracion opcional de pending state.
- [ ] Implementar callback de confirmacion.
- [ ] Implementar callback de cancelacion.
- [ ] Bloquear o ignorar doble confirmacion.
- [ ] Limpiar estado al cancelar.
- [ ] Limpiar estado despues de entrega exitosa.
- [ ] Ejecutar tests de confirmacion.

## T017 - Tests De Generacion Exitosa

- [ ] Agregar test que confirmacion llama `generate_from_code`.
- [ ] Agregar test que generacion recibe `api_user_id`.
- [ ] Agregar test que generacion recibe codigo AD2.
- [ ] Agregar test que estado muestra generacion en progreso.
- [ ] Agregar test que generacion exitosa descarga PDF principal.
- [ ] Agregar test que generacion exitosa descarga PDF de claves.
- [ ] Agregar test que entrega PDF principal como documento.
- [ ] Agregar test que entrega PDF de claves como documento.
- [ ] Agregar test que mensaje final confirma entrega de dos PDFs.
- [ ] Agregar test que no se exponen rutas internas en filenames o captions.

## T018 - Implementar Generacion Y Entrega De Dos PDFs

- [ ] En callback de confirmacion, llamar generacion desde codigo.
- [ ] Mostrar mensaje de generacion en progreso.
- [ ] Descargar PDF principal por endpoint seguro.
- [ ] Descargar PDF de claves por endpoint seguro.
- [ ] Enviar PDF principal como documento.
- [ ] Enviar PDF de claves como documento.
- [ ] Usar nombres legibles sin rutas internas.
- [ ] Mostrar mensaje de entrega exitosa.
- [ ] Consultar o mostrar saldo actualizado si esta disponible.
- [ ] Ejecutar tests de generacion exitosa.

## T019 - Tests De Errores De API

- [ ] Agregar test de preview con codigo invalido por checksum.
- [ ] Agregar test de preview con version no soportada.
- [ ] Agregar test de preview con API caida.
- [ ] Agregar test de creacion de usuario fallida.
- [ ] Agregar test de consulta de creditos fallida.
- [ ] Agregar test de creditos insuficientes.
- [ ] Agregar test de generacion fallida.
- [ ] Agregar test de PDF principal no disponible.
- [ ] Agregar test de PDF de claves no disponible.
- [ ] Agregar test de timeout durante generacion.
- [ ] Agregar test que cada error vuelve a un estado seguro.

## T020 - Implementar Manejo De Errores De API

- [ ] Mapear errores de codigo invalido a mensaje claro.
- [ ] Mapear errores de preview a mensaje claro.
- [ ] Mapear errores de usuario/creditos a mensaje claro.
- [ ] Mapear creditos insuficientes a mensaje sin pagos reales.
- [ ] Mapear errores de generacion a mensaje claro.
- [ ] Mapear errores de descarga a mensaje claro.
- [ ] Mapear timeouts a mensaje claro.
- [ ] Evitar imprimir trazas al usuario.
- [ ] Dejar logs operativos sanitizados.
- [ ] Ejecutar tests de errores de API.

## T021 - Tests De Seguridad Y Anti-Exposicion

- [ ] Agregar test que mensajes no contienen `ADMILAB_TELEGRAM_BOT_TOKEN`.
- [ ] Agregar test que mensajes no contienen `ADMILAB_API_SERVICE_TOKEN`.
- [ ] Agregar test que logs sanitizados no contienen tokens.
- [ ] Agregar test que errores no contienen rutas internas de PDFs.
- [ ] Agregar test que filenames enviados no usan paths internos.
- [ ] Agregar test que el bot no acepta IDs exactos de preguntas.
- [ ] Agregar test que el bot no expone preguntas individuales.
- [ ] Agregar test que el bot no muestra respuestas crudas completas de API.
- [ ] Agregar test que el bot no permite descarga masiva.

## T022 - Ajustes De Seguridad Y Anti-Exposicion

- [ ] Revisar todos los mensajes de usuario.
- [ ] Revisar captions y nombres de documentos.
- [ ] Revisar logs del cliente de API.
- [ ] Sanitizar excepciones antes de mostrarlas.
- [ ] Asegurar que tokens solo viajan hacia API o Telegram.
- [ ] Rechazar inputs que parezcan paths, URLs internas o IDs exactos.
- [ ] Confirmar que no se exponen rutas internas.
- [ ] Ejecutar tests de seguridad y anti-exposicion.

## T023 - Integrar App Del Bot

- [ ] Crear `src/admilab/telegram_bot/app.py`.
- [ ] Construir instancia de bot/application.
- [ ] Registrar handlers.
- [ ] Configurar modo polling local.
- [ ] Validar settings al iniciar.
- [ ] Agregar entrypoint `python -m admilab.telegram_bot.app`.
- [ ] Manejar shutdown de forma limpia.
- [ ] No configurar webhook publico en esta spec.
- [ ] Usar `python-telegram-bot` para wiring de comandos, mensajes y callbacks.
- [ ] Agregar test basico de wiring sin Telegram real.

## T024 - Documentacion Local Del Bot

- [ ] Documentar variables de entorno.
- [ ] Documentar comando para levantar API local.
- [ ] Documentar comando para levantar bot en polling.
- [ ] Documentar que webhook queda fuera de esta spec.
- [ ] Documentar comandos soportados.
- [ ] Documentar flujo manual con codigo AD2.
- [ ] Documentar que una generacion exitosa cuesta 1 credito.
- [ ] Documentar que usuario nuevo recibe 7 creditos por API.
- [ ] Documentar limites de esta spec.
- [ ] Documentar que pagos reales, admin, dashboard, landing, Callao y B2B
  quedan fuera.

## T025 - Verificacion Manual End To End

- [ ] Levantar API local.
- [ ] Generar codigo AD2 desde landing o endpoint existente.
- [ ] Levantar bot en polling.
- [ ] Enviar `/start`.
- [ ] Enviar `/help`.
- [ ] Enviar `/credits` y verificar grant inicial de 7 creditos para usuario
  nuevo.
- [ ] Pegar codigo AD2 valido.
- [ ] Verificar preview.
- [ ] Verificar saldo y costo de 1 credito.
- [ ] Confirmar generacion.
- [ ] Verificar entrega de PDF principal.
- [ ] Verificar entrega de PDF de claves.
- [ ] Verificar saldo descontado a 6 creditos.
- [ ] Probar codigo AD2 mal escrito.
- [ ] Probar creditos insuficientes con fixture o DB temporal.
- [ ] Probar API apagada o timeout.
- [ ] Revisar logs para confirmar que no hay tokens ni rutas internas.
- [ ] Ejecutar tests relevantes.
- [ ] Revisar que el worktree no tenga cambios no relacionados.
