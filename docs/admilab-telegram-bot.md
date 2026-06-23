# AdmiLab Telegram Bot

## Estado

El bot de Telegram es el primer canal de entrega publica de AdmiLab.

Su responsabilidad es recibir `/generate <codigo AD2>`, mostrar resumen,
confirmar uso de creditos y entregar dos PDFs:

- simulacro principal;
- clave de respuestas.

No es quiz online, no procesa pagos, no administra usuarios desde un dashboard y
no permite descargar el banco.

## Variables

```txt
ADMILAB_TELEGRAM_BOT_TOKEN                 token del bot creado en BotFather
ADMILAB_API_BASE_URL                       ejemplo http://127.0.0.1:8000
ADMILAB_API_SERVICE_TOKEN                  token compartido con la API
ADMILAB_TELEGRAM_POLLING                   default 1
ADMILAB_TELEGRAM_REQUEST_TIMEOUT_SECONDS   default 30
ADMILAB_TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS default 180
```

El bot usa `ADMILAB_API_SERVICE_TOKEN` solo para llamar endpoints protegidos de
la API. Nunca debe mostrarlo al estudiante ni incrustarlo en la landing.

## Levantar Localmente

Instalar dependencias:

```bash
venv/bin/pip install -r requirements.txt -r requirements-dev.txt
```

Levantar la API:

```bash
ADMILAB_API_SERVICE_TOKEN=dev-token \
PYTHONPATH=src venv/bin/uvicorn admilab.api.app:app --reload
```

Levantar el bot en polling:

```bash
ADMILAB_TELEGRAM_BOT_TOKEN=<telegram-token> \
ADMILAB_API_BASE_URL=http://127.0.0.1:8000 \
ADMILAB_API_SERVICE_TOKEN=dev-token \
ADMILAB_TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS=240 \
PYTHONPATH=src venv/bin/python -m admilab.telegram_bot.app
```

Webhook publico queda fuera de esta spec. Polling es suficiente para desarrollo
local y MVP inicial.

Para PDFs con muchas imagenes, `ADMILAB_TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS`
da mas margen al upload hacia Telegram. Si los logs muestran `WriteTimeout`
durante `send_document`, subirlo a `240` o `360` suele ser suficiente.

No pegues logs completos de Telegram sin ocultar el token del bot. Si un token
se expone por accidente, revocalo en BotFather y usa uno nuevo.

## Comandos

```txt
/start                 explica el flujo
/generate <codigo AD2> muestra preview y prepara confirmacion
/help                  lista comandos y alcance del bot
/credits               crea o recupera usuario Telegram y muestra saldo
/cancel                limpia una confirmacion pendiente
```

## Flujo Manual

1. Abrir la landing en `http://127.0.0.1:8000/`.
2. Generar un codigo AD2 desde el formulario.
3. Enviar `/start` al bot.
4. Enviar `/generate <codigo AD2>`.
5. Revisar resumen academico, saldo y costo.
6. Confirmar generacion.
7. Recibir PDF principal.
8. Recibir PDF de claves.

Un usuario nuevo recibe 7 creditos por API. Una generacion exitosa cuesta 1
credito.

## Limites De Esta Spec

Fuera de alcance:

- pagos reales;
- recargas;
- admin panel;
- dashboard;
- cambios a landing;
- Callao;
- B2B;
- webhook publico;
- quiz interactivo;
- feedback `/bug`.

## Seguridad

El bot:

- no acepta IDs exactos de preguntas;
- no muestra preguntas individuales;
- no muestra rutas internas;
- no muestra tokens;
- no muestra respuestas crudas de API;
- no permite pedidos de descarga masiva;
- genera filenames publicos desde `generation_id`, no desde paths internos.

## Tests

```bash
PYTHONPATH=src venv/bin/pytest -q tests/telegram_bot
```
