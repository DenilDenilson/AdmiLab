# 007-telegram-bot - Tasks

## T001 - Preparacion

- [x] Confirmar rama `007-telegram-bot`.
- [x] Leer `AGENTS.md`.
- [x] Leer `docs/specs/005-admilab-api/spec.md`.
- [x] Leer `docs/specs/005-admilab-api/plan.md`.
- [x] Leer `docs/specs/005-admilab-api/tasks.md`.
- [x] Leer `docs/specs/006-admilab-landing-page/spec.md`.
- [x] Leer `docs/specs/006-admilab-landing-page/plan.md`.
- [x] Confirmar endpoints actuales de preview, usuarios, creditos, generacion y
  descarga de PDFs.
- [x] Confirmar uso de `python-telegram-bot` como dependencia del bot.
- [x] Confirmar que el MVP usa polling local y no webhook publico.
- [x] Confirmar que el codigo AD2 no es cupon ni validacion de pago.
- [x] Confirmar que esta spec no implementa pagos reales, admin, dashboard,
  landing, Callao ni B2B.

## T002 - Definir Contratos Internos Del Bot

- [x] Definir estructura de paquete `src/admilab/telegram_bot/`.
- [x] Definir settings requeridos.
- [x] Definir modelos internos para usuario Telegram.
- [x] Definir modelo de input parseado.
- [x] Definir modelo de preview.
- [x] Definir modelo de creditos.
- [x] Definir modelo de generacion pendiente.
- [x] Definir modelo de resultado de generacion.
- [x] Definir errores de dominio del bot.
- [x] Agregar tests de instanciacion de modelos o contratos internos.

## T003 - Tests De Parser De Comandos Y Codigo AD2

- [x] Agregar test para parsear `/start`.
- [x] Agregar test para parsear `/help`.
- [x] Agregar test para parsear `/credits`.
- [x] Agregar test para parsear `/cancel`.
- [x] Agregar test para comando desconocido.
- [x] Agregar test para texto vacio.
- [x] Agregar test para codigo AD2 valido enviado con `/generate`.
- [x] Agregar test que codigo AD2 pegado sin comando no llama preview.
- [x] Agregar test para normalizar minusculas a mayusculas.
- [x] Agregar test para trim de espacios externos.
- [x] Agregar test para codigo AD2 mal escrito.
- [x] Agregar test para texto que no parece codigo.

## T004 - Implementar Parser De Comandos Y Codigo AD2

- [x] Crear `src/admilab/telegram_bot/parser.py`.
- [x] Implementar parseo de comandos conocidos.
- [x] Implementar deteccion de comando desconocido.
- [x] Implementar normalizacion segura de codigo AD2.
- [x] Implementar rechazo de entradas claramente invalidas.
- [x] Mantener validacion real de checksum delegada a API.
- [x] Evitar aceptar paths, URLs internas o IDs exactos de preguntas.
- [x] Ejecutar tests de parser.

## T005 - Tests De Mensajes Publicos

- [x] Agregar test que `/start` explica simulacros PDF personalizados.
- [x] Agregar test que `/start` pide usar `/generate <codigo AD2>`.
- [x] Agregar test que `/help` lista comandos soportados.
- [x] Agregar test que mensajes aclaran que el codigo AD2 no es cupon.
- [x] Agregar test que mensajes aclaran que la generacion usa creditos.
- [x] Agregar test que mensajes no repiten el costo de creditos en cada
  respuesta.
- [x] Agregar test que mensajes no prometen pagos reales ni recargas.
- [x] Agregar test que mensajes suenan a apoyo al postulante, sin prometer
  gratuidad ilimitada.
- [x] Agregar test que mensajes no presentan Telegram como quiz online.
- [x] Agregar test que errores no contienen stack traces.
- [x] Agregar test que errores no contienen tokens ni rutas internas.

## T006 - Implementar Mensajes Y Builders De Resumen

- [x] Crear `src/admilab/telegram_bot/messages.py`.
- [x] Implementar mensaje de bienvenida.
- [x] Implementar mensaje de ayuda.
- [x] Implementar mensaje de creditos.
- [x] Implementar mensaje de codigo invalido.
- [x] Implementar resumen de preview.
- [x] Implementar mensaje de creditos insuficientes.
- [x] Implementar mensaje de confirmacion.
- [x] Implementar mensaje de generacion en progreso.
- [x] Implementar mensaje de entrega exitosa.
- [x] Implementar mensajes de error de API.
- [x] Mantener tono de apoyo sobrio al postulante, sin prometer que el producto
  se regala.
- [x] Mencionar costo de credito solo en puntos de decision o error relevante.
- [x] Ejecutar tests de mensajes publicos.

## T007 - Tests De Settings Y Seguridad De Configuracion

- [x] Agregar test que settings leen `ADMILAB_TELEGRAM_BOT_TOKEN`.
- [x] Agregar test que settings leen `ADMILAB_API_BASE_URL`.
- [x] Agregar test que settings leen `ADMILAB_API_SERVICE_TOKEN`.
- [x] Agregar test que falta de token Telegram falla al iniciar bot real.
- [x] Agregar test que falta de token de servicio falla para cliente real.
- [x] Agregar test que representacion de settings no imprime tokens completos.
- [x] Agregar test que timeout tiene valor por defecto razonable.

## T008 - Implementar Settings Del Bot

- [x] Crear `src/admilab/telegram_bot/settings.py`.
- [x] Leer variables de entorno requeridas.
- [x] Definir timeout por defecto.
- [x] Normalizar base URL de API.
- [x] Validar configuracion para runtime real.
- [x] Permitir settings fake para tests.
- [x] Ocultar tokens en `repr` o logs.
- [x] Ejecutar tests de settings y seguridad de configuracion.

## T009 - Tests Del Cliente De API

- [x] Agregar test para `GET /api/codes/{code}/preview`.
- [x] Agregar test para preview con codigo AD2 mal escrito reportado por API.
- [x] Agregar test para `POST /api/users` con provider `telegram`.
- [x] Agregar test para `GET /api/users/{user_id}/credits`.
- [x] Agregar test para creditos insuficientes.
- [x] Agregar test para `POST /api/generations/from-code`.
- [x] Agregar test para descarga de PDF principal.
- [x] Agregar test para descarga de PDF de claves.
- [x] Agregar test para timeout.
- [x] Agregar test para API no disponible.
- [x] Agregar test que errores no filtran token de servicio.
- [x] Agregar test que respuestas publicas no exponen rutas internas.

## T010 - Implementar Cliente De API

- [x] Crear `src/admilab/telegram_bot/api_client.py`.
- [x] Construir URLs desde `ADMILAB_API_BASE_URL`.
- [x] Agregar header de token de servicio solo hacia la API.
- [x] Implementar `preview_code`.
- [x] Implementar `create_or_get_telegram_user`.
- [x] Implementar `get_credits`.
- [x] Implementar `generate_from_code`.
- [x] Implementar `download_main_pdf`.
- [x] Implementar `download_answer_key_pdf`.
- [x] Aplicar timeouts.
- [x] Mapear errores HTTP a errores de dominio.
- [x] Sanitizar errores y logs.
- [x] Ejecutar tests del cliente de API.

## T011 - Tests De Handlers Basicos

- [x] Agregar test de handler `/start`.
- [x] Agregar test de handler `/help`.
- [x] Agregar test de handler `/credits` con usuario nuevo.
- [x] Agregar test de handler `/credits` con usuario existente.
- [x] Agregar test de handler `/cancel` sin estado pendiente.
- [x] Agregar test de handler `/cancel` con estado pendiente.
- [x] Agregar test de comando desconocido.
- [x] Agregar test que `/credits` no muestra ledger completo.

## T012 - Implementar Handlers Basicos

- [x] Crear `src/admilab/telegram_bot/handlers.py`.
- [x] Implementar handler `/start`.
- [x] Implementar handler `/help`.
- [x] Implementar handler `/credits`.
- [x] Implementar handler `/cancel`.
- [x] Implementar handler de comando desconocido.
- [x] Conectar handlers con mensajes y cliente de API.
- [x] Evitar consumo de credito en comandos basicos.
- [x] Ejecutar tests de handlers basicos.

## T013 - Tests De Preview Y Creditos

- [x] Agregar test que `/generate <codigo AD2>` llama preview.
- [x] Agregar test que preview muestra universidad.
- [x] Agregar test que preview muestra examen o perfil.
- [x] Agregar test que preview muestra cursos y seleccion academica.
- [x] Agregar test que preview muestra warnings si la API los devuelve.
- [x] Agregar test que despues de preview crea o recupera usuario Telegram.
- [x] Agregar test que despues de preview consulta creditos.
- [x] Agregar test que saldo suficiente muestra boton de confirmacion.
- [x] Agregar test que creditos insuficientes no muestra generacion disponible.
- [x] Agregar test que preview no llama generacion.

## T014 - Implementar Flujo De Preview Y Creditos

- [x] Implementar handler `/generate <codigo AD2>` para posible codigo AD2.
- [x] Responder a texto libre con guia de comandos sin llamar preview/API.
- [x] Normalizar codigo con parser.
- [x] Rechazar codigo claramente invalido antes de API.
- [x] Llamar preview de API.
- [x] Crear o recuperar usuario Telegram.
- [x] Consultar creditos.
- [x] Construir estado pendiente.
- [x] Mostrar resumen academico.
- [x] Mostrar saldo y costo de 1 credito.
- [x] Mostrar confirmacion si saldo es suficiente.
- [x] Mostrar mensaje de creditos insuficientes si saldo menor a 1.
- [x] Ejecutar tests de preview y creditos.

## T015 - Tests De Confirmacion

- [x] Agregar test que no se genera sin confirmacion.
- [x] Agregar test que callback de confirmacion requiere estado pendiente.
- [x] Agregar test que callback de cancelacion limpia estado pendiente.
- [x] Agregar test que confirmacion usa el codigo AD2 normalizado.
- [x] Agregar test que confirmacion usa el usuario API correcto.
- [x] Agregar test que doble confirmacion no dispara dos generaciones.
- [x] Agregar test que confirmacion con estado expirado muestra error claro.

## T016 - Implementar Confirmacion Y Estado Pendiente

- [x] Crear `src/admilab/telegram_bot/state.py`.
- [x] Implementar almacenamiento simple de generacion pendiente.
- [x] Implementar expiracion opcional de pending state.
- [x] Implementar callback de confirmacion.
- [x] Implementar callback de cancelacion.
- [x] Bloquear o ignorar doble confirmacion.
- [x] Limpiar estado al cancelar.
- [x] Limpiar estado despues de entrega exitosa.
- [x] Ejecutar tests de confirmacion.

## T017 - Tests De Generacion Exitosa

- [x] Agregar test que confirmacion llama `generate_from_code`.
- [x] Agregar test que generacion recibe `api_user_id`.
- [x] Agregar test que generacion recibe codigo AD2.
- [x] Agregar test que estado muestra generacion en progreso.
- [x] Agregar test que generacion exitosa descarga PDF principal.
- [x] Agregar test que generacion exitosa descarga PDF de claves.
- [x] Agregar test que entrega PDF principal como documento.
- [x] Agregar test que entrega PDF de claves como documento.
- [x] Agregar test que mensaje final confirma entrega de dos PDFs.
- [x] Agregar test que no se exponen rutas internas en filenames o captions.

## T018 - Implementar Generacion Y Entrega De Dos PDFs

- [x] En callback de confirmacion, llamar generacion desde codigo.
- [x] Mostrar mensaje de generacion en progreso.
- [x] Descargar PDF principal por endpoint seguro.
- [x] Descargar PDF de claves por endpoint seguro.
- [x] Enviar PDF principal como documento.
- [x] Enviar PDF de claves como documento.
- [x] Usar nombres legibles sin rutas internas.
- [x] Mostrar mensaje de entrega exitosa.
- [x] Consultar o mostrar saldo actualizado si esta disponible.
- [x] Ejecutar tests de generacion exitosa.

## T019 - Tests De Errores De API

- [x] Agregar test de preview con codigo invalido por checksum.
- [x] Agregar test de preview con version no soportada.
- [x] Agregar test de preview con API caida.
- [x] Agregar test de creacion de usuario fallida.
- [x] Agregar test de consulta de creditos fallida.
- [x] Agregar test de creditos insuficientes.
- [x] Agregar test de generacion fallida.
- [x] Agregar test de PDF principal no disponible.
- [x] Agregar test de PDF de claves no disponible.
- [x] Agregar test de timeout durante generacion.
- [x] Agregar test que cada error vuelve a un estado seguro.

## T020 - Implementar Manejo De Errores De API

- [x] Mapear errores de codigo invalido a mensaje claro.
- [x] Mapear errores de preview a mensaje claro.
- [x] Mapear errores de usuario/creditos a mensaje claro.
- [x] Mapear creditos insuficientes a mensaje sin pagos reales.
- [x] Mapear errores de generacion a mensaje claro.
- [x] Mapear errores de descarga a mensaje claro.
- [x] Mapear timeouts a mensaje claro.
- [x] Evitar imprimir trazas al usuario.
- [x] Dejar logs operativos sanitizados.
- [x] Ejecutar tests de errores de API.

## T021 - Tests De Seguridad Y Anti-Exposicion

- [x] Agregar test que mensajes no contienen `ADMILAB_TELEGRAM_BOT_TOKEN`.
- [x] Agregar test que mensajes no contienen `ADMILAB_API_SERVICE_TOKEN`.
- [x] Agregar test que logs sanitizados no contienen tokens.
- [x] Agregar test que errores no contienen rutas internas de PDFs.
- [x] Agregar test que filenames enviados no usan paths internos.
- [x] Agregar test que el bot no acepta IDs exactos de preguntas.
- [x] Agregar test que el bot no expone preguntas individuales.
- [x] Agregar test que el bot no muestra respuestas crudas completas de API.
- [x] Agregar test que el bot no permite descarga masiva.

## T022 - Ajustes De Seguridad Y Anti-Exposicion

- [x] Revisar todos los mensajes de usuario.
- [x] Revisar captions y nombres de documentos.
- [x] Revisar logs del cliente de API.
- [x] Sanitizar excepciones antes de mostrarlas.
- [x] Asegurar que tokens solo viajan hacia API o Telegram.
- [x] Rechazar inputs que parezcan paths, URLs internas o IDs exactos.
- [x] Confirmar que no se exponen rutas internas.
- [x] Ejecutar tests de seguridad y anti-exposicion.

## T023 - Integrar App Del Bot

- [x] Crear `src/admilab/telegram_bot/app.py`.
- [x] Construir instancia de bot/application.
- [x] Registrar handlers.
- [x] Configurar modo polling local.
- [x] Validar settings al iniciar.
- [x] Agregar entrypoint `python -m admilab.telegram_bot.app`.
- [x] Manejar shutdown de forma limpia.
- [x] No configurar webhook publico en esta spec.
- [x] Usar `python-telegram-bot` para wiring de comandos, mensajes y callbacks.
- [x] Agregar test basico de wiring sin Telegram real.

## T024 - Documentacion Local Del Bot

- [x] Documentar variables de entorno.
- [x] Documentar comando para levantar API local.
- [x] Documentar comando para levantar bot en polling.
- [x] Documentar que webhook queda fuera de esta spec.
- [x] Documentar comandos soportados.
- [x] Documentar flujo manual con codigo AD2.
- [x] Documentar que una generacion exitosa cuesta 1 credito.
- [x] Documentar que usuario nuevo recibe 7 creditos por API.
- [x] Documentar limites de esta spec.
- [x] Documentar que pagos reales, admin, dashboard, landing, Callao y B2B
  quedan fuera.

## T025 - Verificacion Manual End To End

- [ ] Levantar API local.
- [ ] Generar codigo AD2 desde landing o endpoint existente.
- [ ] Levantar bot en polling.
- [ ] Enviar `/start`.
- [ ] Enviar `/help`.
- [ ] Enviar `/credits` y verificar grant inicial de 7 creditos para usuario
  nuevo.
- [ ] Enviar `/generate <codigo AD2>` valido.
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
