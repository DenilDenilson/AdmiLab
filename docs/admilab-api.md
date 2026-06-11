# AdmiLab API

## Estado

La API es la primera superficie publica del motor de AdmiLab. Sirve para que una
landing, Telegram u otro cliente puedan pedir catalogo academico, crear codigos
de seleccion, previsualizar una seleccion, crear usuarios publicos con creditos y
generar PDFs desde el banco aprobado.

Pagos reales y login web quedan fuera de esta spec. El bot de Telegram vive en
la spec 007 y consume esta API como cliente confiable.

## Levantar Localmente

Instalar dependencias:

```bash
venv/bin/pip install -r requirements.txt -r requirements-dev.txt
```

Levantar API:

```bash
PYTHONPATH=src venv/bin/uvicorn admilab.api.app:app --reload
```

Abrir:

```txt
http://127.0.0.1:8000/
http://127.0.0.1:8000/docs
```

La ruta `/` sirve la landing publica inicial. La ruta `/docs` es la
documentacion interactiva generada por FastAPI.

## Landing Publica

Abrir:

```txt
http://127.0.0.1:8000/
```

Flujo manual recomendado:

1. Esperar que la landing cargue `GET /api/catalog`.
2. Elegir universidad y tipo de examen desde el catalogo real.
3. Ajustar temas por curso con todos los temas, rango o temas especificos.
4. Generar el codigo con `POST /api/codes/encode`.
5. Revisar el preview publico desde `GET /api/codes/{code}/preview` si esta
   disponible, o el resumen local si falla.
6. Copiar el codigo academico para usarlo luego en el canal de entrega.

La landing no implementa Telegram, no genera PDFs, no consume creditos y no llama
endpoints protegidos desde el navegador. Solo usa:

```txt
GET  /api/catalog
POST /api/codes/encode
GET  /api/codes/{code}/preview
```

El codigo mostrado no es cupon ni permiso de generacion. Representa solo la
seleccion academica de universidad, examen, cursos y temas.

## Telegram Bot

Documentacion especifica:

```txt
docs/admilab-telegram-bot.md
```

Flujo:

```txt
landing genera codigo AD2
-> estudiante pega codigo en Telegram
-> bot muestra preview y creditos
-> estudiante confirma
-> bot llama POST /api/generations/from-code
-> bot descarga PDF principal y PDF de claves
-> bot entrega ambos documentos
```

El bot usa polling local en esta etapa. Webhook publico, pagos reales y recargas
quedan fuera de la spec 007.

## Variables

```txt
ADMILAB_TAXONOMY_PATH         default taxonomy/uni.yaml
ADMILAB_EXAM_PROFILES_PATH    default taxonomy/exam_profiles.yaml
ADMILAB_BANK_DB_PATH          default data/approved/question_bank.sqlite
ADMILAB_PUBLIC_DB_PATH        default data/public/admilab_public.sqlite
ADMILAB_GENERATED_DIR         default data/generated
ADMILAB_API_SERVICE_TOKEN     opcional para endpoints mutables/confiables
```

Si `ADMILAB_API_SERVICE_TOKEN` esta definido, los endpoints de usuarios,
generacion y feedback esperan:

```txt
X-AdmiLab-Service-Token: <token>
```

## Flujo Manual

1. Ver catalogo:

```bash
curl http://127.0.0.1:8000/api/catalog
```

2. Crear codigo academico:

```bash
curl -X POST http://127.0.0.1:8000/api/codes/encode \
  -H 'Content-Type: application/json' \
  -d '{
    "university": "uni",
    "exam_type": "matematica",
    "course_selections": [
      {"course": "algebra", "mode": "all_topics"},
      {"course": "aritmetica", "mode": "all_topics"},
      {"course": "geometria", "mode": "all_topics"},
      {"course": "trigonometria", "mode": "all_topics"}
    ]
  }'
```

3. Ver preview:

```bash
curl http://127.0.0.1:8000/api/codes/<CODE>/preview
```

4. Crear usuario publico:

```bash
curl -X POST http://127.0.0.1:8000/api/users \
  -H 'Content-Type: application/json' \
  -d '{
    "provider": "telegram",
    "provider_user_id": "tg-demo-001",
    "display_name": "Demo"
  }'
```

Un usuario nuevo recibe 7 creditos.

5. Generar PDFs desde codigo:

```bash
curl -X POST http://127.0.0.1:8000/api/generations/from-code \
  -H 'Content-Type: application/json' \
  -d '{
    "user_id": 1,
    "code": "<CODE>",
    "alias": "Demo",
    "random_seed": 20260609
  }'
```

La respuesta incluye URLs relativas:

```txt
/api/generations/<generation_id>/files/main
/api/generations/<generation_id>/files/answer-key
```

6. Descargar PDFs:

```bash
curl -o simulacro.pdf \
  http://127.0.0.1:8000/api/generations/<generation_id>/files/main

curl -o clave.pdf \
  http://127.0.0.1:8000/api/generations/<generation_id>/files/answer-key
```

7. Enviar feedback:

```bash
curl -X POST http://127.0.0.1:8000/api/feedback \
  -H 'Content-Type: application/json' \
  -d '{
    "generation_id": "<generation_id>",
    "category": "bug",
    "message": "La pregunta 3 se ve borrosa."
  }'
```

## Endpoints

```txt
GET  /
GET  /api/health
GET  /api/catalog
POST /api/codes/encode
GET  /api/codes/{code}/preview
POST /api/users
GET  /api/users/{user_id}/credits
POST /api/generations/from-code
GET  /api/generations/{generation_id}/files/main
GET  /api/generations/{generation_id}/files/answer-key
POST /api/feedback
```

## Codigo Academico

Formatos visibles:

```txt
AD-<payload>-<checksum>
AD2-<payload>-<checksum>
```

`AD` es el formato v1 heredado y sigue decodificandose.

`AD2` es el formato compacto emitido por defecto por `POST /api/codes/encode`.
Usa abreviaturas legibles e indices del catalogo publico, por eso es mucho mas
corto para copiarlo o enviarlo por Telegram.

Ejemplo:

```txt
AD2-UC-V01.01-FR03.08-QE03.04.05.06-FM9V
```

Lectura:

- `UC`: UNI Ciencias;
- `V01.01`: versiones de taxonomia y perfiles;
- `FR03.08`: Fisica, rango del tema 3 al 8;
- `QE03.04.05.06`: Quimica, temas especificos 3, 4, 5 y 6.

El codigo representa solo seleccion academica:

- universidad;
- tipo de examen;
- seleccion por curso;
- version de taxonomia;
- version de perfiles.

No representa:

- usuario;
- creditos;
- permiso;
- estado usado/no usado;
- pregunta exacta del banco.

La validacion real ocurre por creditos y por disponibilidad del banco.

## Creditos

Reglas implementadas:

- usuario nuevo: 7 creditos;
- una generacion exitosa consume 1 credito;
- antes de generar se reserva 1 credito;
- si falla antes de entregar PDFs, la reserva se reembolsa;
- no se permite saldo negativo;
- todo queda registrado en `credit_ledger`.

## Seguridad MVP

- La API no expone preguntas individuales ni IDs del banco.
- Los endpoints de archivos no aceptan paths enviados por cliente.
- Los archivos se resuelven por `generation_id` y manifest local.
- Se rechazan rutas fuera de `ADMILAB_GENERATED_DIR`.
- Los JSON publicos usan URLs relativas y no paths internos.

## Tests Relevantes

```bash
PYTHONPATH=src venv/bin/pytest -q \
  tests/test_public_catalog_contract.py \
  tests/test_public_code_contract.py \
  tests/test_public_code_codec_contract.py \
  tests/test_public_code_preview_contract.py \
  tests/test_api_codes_contract.py \
  tests/test_credits_schema_contract.py \
  tests/test_credits_grant_contract.py \
  tests/test_credits_reservation_contract.py \
  tests/test_api_users_contract.py \
  tests/test_public_generation_from_code_contract.py \
  tests/test_public_generation_files_contract.py \
  tests/test_public_generation_record_contract.py \
  tests/test_api_generation_contract.py \
  tests/test_public_feedback_contract.py \
  tests/test_api_feedback_contract.py \
  tests/test_public_site_contract.py \
  tests/test_api_e2e_contract.py
```

Nota: en el sandbox de Codex, `fastapi.testclient.TestClient` se queda colgado al
hacer `client.get(...)` incluso con una app FastAPI minima. Por eso los tests de
API nuevos validan handlers y rutas sin `TestClient`. En una terminal local,
`/docs` y Uvicorn son la forma recomendada de probar HTTP real.
