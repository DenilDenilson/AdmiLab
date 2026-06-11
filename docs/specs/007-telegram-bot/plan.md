# 007-telegram-bot - Plan

## Enfoque General

Construir un cliente Telegram delgado sobre la API publica/protegida existente
de AdmiLab.

El bot no debe reimplementar logica academica. Debe orquestar:

```txt
mensaje Telegram
-> parseo de comando o /generate <codigo AD2>
-> preview por API
-> usuario/creditos por API
-> confirmacion explicita
-> generacion por API
-> descarga de PDFs por API
-> entrega en Telegram
```

El objetivo tecnico es mantener el bot pequeno, testeable y facil de correr en
modo local con polling. Webhook publico queda fuera de esta spec.

## Arquitectura Propuesta

Paquete recomendado:

```txt
src/admilab/telegram_bot/
  __init__.py
  app.py
  settings.py
  handlers.py
  messages.py
  parser.py
  state.py
  api_client.py
  errors.py
```

Tests sugeridos:

```txt
tests/telegram_bot/
  test_parser.py
  test_handlers.py
  test_api_client.py
  test_security.py
```

La implementacion final puede usar menos archivos si el codigo queda claro. No
se debe mover logica de la API ni del core de generacion hacia el bot.

## Dependencias

Dependencia elegida:

```txt
python-telegram-bot
```

Justificacion:

- es una libreria Python madura para Telegram Bot API;
- permite handlers asincronos, comandos, mensajes e inline buttons;
- se integra bien con tests mediante objetos fake;
- evita escribir a mano toda la capa de update routing.

La alternativa de llamar directamente la Telegram Bot API con `httpx` queda
descartada para esta spec. Seria viable, pero obligaria a mantener manualmente
el loop de updates, offsets, callbacks y routing sin aportar valor al MVP.

Cliente HTTP hacia la API:

- usar una opcion simple y testeable;
- respetar timeouts;
- encapsular headers de servicio;
- no filtrar tokens en excepciones ni logs.

## Configuracion

Variables sugeridas:

```txt
ADMILAB_TELEGRAM_BOT_TOKEN
ADMILAB_API_BASE_URL
ADMILAB_API_SERVICE_TOKEN
ADMILAB_TELEGRAM_POLLING
ADMILAB_TELEGRAM_REQUEST_TIMEOUT_SECONDS
```

Valores esperados para desarrollo local:

```txt
ADMILAB_API_BASE_URL=http://127.0.0.1:8000
ADMILAB_TELEGRAM_POLLING=1
ADMILAB_TELEGRAM_REQUEST_TIMEOUT_SECONDS=30
```

Reglas:

- fallar temprano si falta `ADMILAB_TELEGRAM_BOT_TOKEN` al levantar el bot real;
- fallar temprano si falta token de servicio para endpoints protegidos;
- permitir tests sin tokens reales mediante settings fake;
- nunca imprimir tokens completos.

## Endpoints De API Consumidos

Preview:

```txt
GET /api/codes/{code}/preview
```

Usuarios y creditos:

```txt
POST /api/users
GET  /api/users/{user_id}/credits
```

Generaciones:

```txt
POST /api/generations/from-code
GET  /api/generations/{generation_id}/files/main
GET  /api/generations/{generation_id}/files/answer-key
```

La metadata necesaria para descargar archivos debe venir de la respuesta de
`POST /api/generations/from-code`; esta spec no requiere crear ni consumir un
endpoint adicional de detalle de generacion.

El bot debe usar token de servicio solo hacia la API, nunca hacia el usuario ni
desde una superficie publica de navegador.

## Contratos Internos

Modelos internos sugeridos:

```txt
TelegramUserIdentity
ParsedUserInput
PendingGeneration
PreviewSummary
CreditSummary
GenerationResult
DownloadedPdf
BotError
```

El parser debe distinguir:

- comando conocido;
- comando desconocido;
- `/generate` con posible codigo AD2;
- texto no reconocido.

El estado pendiente debe guardar como minimo:

- `chat_id`;
- `telegram_user_id`;
- codigo AD2 normalizado;
- resumen de preview;
- `api_user_id`;
- saldo visto;
- timestamp de expiracion opcional.

## Paso 1 - Preparacion

Confirmar antes de implementar:

- rama de trabajo esperada `007-telegram-bot`;
- specs `005-admilab-api` y `006-admilab-landing-page` disponibles;
- API tiene endpoints de preview, usuarios/creditos, generacion y descarga;
- landing ya genera codigos academicos AD2;
- esta spec no implementa pagos reales, admin, dashboard, landing, Callao ni
  B2B.

## Paso 2 - Parser Y Mensajes

Implementar primero piezas puras:

- normalizacion de codigo AD2;
- parseo de comandos;
- mensajes de ayuda;
- mensajes de error;
- builders de resumen.

Reglas:

- los mensajes deben ser breves;
- el tono debe ser de apoyo al postulante, no de venta agresiva ni regalo
  ilimitado;
- no deben mostrar detalles internos;
- deben aclarar que el codigo no es cupon;
- deben aclarar temprano que generar usa creditos;
- no deben repetir el costo de creditos en cada mensaje si ya fue indicado;
- deben mantener foco en PDF, no quiz.

## Paso 3 - Cliente De API

Crear una capa unica para hablar con FastAPI.

Responsabilidades:

- construir URLs desde `ADMILAB_API_BASE_URL`;
- agregar token de servicio en headers protegidos;
- aplicar timeouts;
- mapear errores HTTP a errores de dominio;
- descargar PDFs como bytes;
- validar content-type esperado cuando sea razonable;
- ocultar rutas internas y tokens en errores.

No permitir que handlers construyan requests HTTP manualmente fuera del cliente.

## Paso 4 - Handlers Basicos

Handlers iniciales:

```txt
/start
/help
/credits
/cancel
/generate <codigo AD2>
callback de confirmacion
callback de cancelacion
```

`/credits` debe crear o recuperar usuario Telegram mediante la API antes de
consultar saldo.

`/cancel` debe limpiar estado pendiente sin consumir credito.

## Paso 5 - Preview

Al recibir `/generate <codigo AD2>`:

1. normalizar codigo;
2. rechazar entradas claramente invalidas;
3. llamar preview;
4. crear o recuperar usuario Telegram;
5. consultar saldo;
6. mostrar resumen y saldo;
7. mostrar boton de confirmar si hay creditos suficientes;
8. mostrar mensaje de creditos insuficientes si saldo menor a 1.

El bot no debe llamar generacion durante preview.

## Paso 6 - Confirmacion Y Generacion

Al confirmar:

1. validar que existe estado pendiente;
2. bloquear o ignorar confirmaciones duplicadas del mismo pending flow;
3. mostrar estado de generacion en progreso;
4. llamar `POST /api/generations/from-code`;
5. descargar PDF principal;
6. descargar PDF de claves;
7. enviar ambos documentos;
8. limpiar estado pendiente;
9. mostrar saldo actualizado si la API lo devuelve o consultarlo de nuevo.

Si falla la generacion, mostrar error claro y conservar o limpiar el codigo segun
lo que permita reintentar sin riesgo de doble consumo.

## Paso 7 - Entrega De Archivos

Reglas:

- entregar PDF principal primero;
- entregar PDF de claves despues;
- usar nombres legibles, por ejemplo:
  - `admilab-simulacro-<generation_id>.pdf`;
  - `admilab-claves-<generation_id>.pdf`;
- no usar rutas internas como filename;
- no enviar URLs internas si se pueden enviar bytes;
- limitar logs a IDs publicos o generation_id seguro.

## Paso 8 - Manejo De Errores

Mapear errores a mensajes de usuario:

- codigo invalido: pedir revisar y enviar con `/generate`;
- preview no disponible: informar que el codigo no pudo leerse;
- creditos insuficientes: informar saldo y costo;
- generacion fallida: pedir intentar luego o contactar soporte simple;
- descarga fallida: informar que hubo problema al entregar PDF;
- API no disponible o timeout: pedir intentar mas tarde;
- configuracion faltante: fallar al iniciar o registrar error operativo.

No mostrar:

- stack traces;
- tokens;
- headers;
- rutas internas;
- respuestas crudas completas de API.

## Paso 9 - Tests

Priorizar tests sin depender de Telegram real:

- parser de comandos;
- normalizacion de codigo AD2;
- rechazo de codigo AD2 mal escrito;
- preview exitoso;
- preview con error de API;
- creacion/recuperacion de usuario Telegram;
- consulta de creditos;
- creditos insuficientes;
- confirmacion requerida antes de generar;
- confirmacion exitosa;
- proteccion contra doble confirmacion;
- generacion exitosa;
- descarga y entrega de dos PDFs;
- errores de descarga;
- timeouts;
- mensajes sin tokens ni rutas internas.

Usar fakes/mocks para:

- cliente de API;
- update/context de Telegram;
- envio de documentos.

## Paso 10 - Ejecucion Local

Agregar comando documentado para correr el bot localmente en polling.

Ejemplo conceptual:

```txt
ADMILAB_API_BASE_URL=http://127.0.0.1:8000 \
ADMILAB_TELEGRAM_BOT_TOKEN=... \
ADMILAB_API_SERVICE_TOKEN=... \
python -m admilab.telegram_bot.app
```

No iniciar webhook publico en esta spec. Polling es suficiente para MVP local;
webhook vendra despues cuando exista infraestructura HTTPS estable.

## Paso 11 - Verificacion Manual

Flujo manual recomendado:

1. levantar API local;
2. obtener o generar codigo AD2 desde landing;
3. iniciar bot en polling;
4. enviar `/start`;
5. enviar `/generate <codigo AD2>` valido;
6. revisar preview y creditos;
7. confirmar;
8. verificar entrega de PDF principal;
9. verificar entrega de PDF de claves;
10. verificar descuento de credito;
11. probar codigo mal escrito;
12. probar usuario sin creditos con fixture o DB temporal;
13. revisar logs para confirmar que no hay tokens ni rutas internas.

## Documentacion

Documentar al terminar:

- variables de entorno;
- comando de ejecucion local;
- flujo manual;
- comandos soportados;
- errores esperados;
- limites de la spec;
- confirmacion de que pagos, admin, dashboard, landing, Callao y B2B quedan
  fuera.
