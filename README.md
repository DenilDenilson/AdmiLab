# AdmiLab

**AdmiLab** es un motor para generar simulacros personalizados de admisión universitaria en PDF a partir de un banco de preguntas revisado y clasificado por universidad, curso, tema, subtema y dificultad.

El MVP está enfocado en estudiantes preuniversitarios de Perú, empezando por admisión **UNI**.

> AdmiLab no es un LMS, no es un CRM educativo y no es una academia virtual.
> AdmiLab convierte un banco de preguntas revisado en práctica precisa por temas.

---

## Qué Problema Resuelve

En la preparación preuniversitaria hay mucho material, pero suele estar disperso:

- PDFs grandes difíciles de filtrar.
- Exámenes completos cuando el estudiante aún no estudió todos los temas.
- Preguntas de admisión sin metadata académica útil.
- Bancos de preguntas poco trazables o mezclados.

AdmiLab permite que el estudiante practique exactamente lo que ya estudió:

```txt
"Ya estudié cinemática, dinámica, funciones y enlace químico.
Genérame un simulacro con preguntas de esos temas."
```

El resultado es un PDF imprimible con preguntas reales o tipo admisión, organizado según una selección académica.

---

## Estado Actual

AdmiLab ya tiene un flujo funcional de punta a punta:

```txt
Landing pública
-> genera código académico AD2
-> usuario envía /generate <código AD2> al bot de Telegram
-> bot muestra preview y saldo de créditos
-> usuario confirma
-> API genera PDF principal y PDF de claves
-> bot entrega ambos PDFs por Telegram
```

También existe una herramienta interna en Streamlit para construir y mantener el banco:

```txt
ZIP externo con images/ + questions.json
-> importación
-> revisión humana
-> preguntas approved
-> banco SQLite
-> generación de simulacros
```

---

## Producto Para Estudiantes

El flujo público está pensado para ser simple:

1. El estudiante entra a la landing.
2. Selecciona universidad, tipo de simulacro, cursos y temas.
3. La landing genera un código académico `AD2`.
4. El estudiante envía el código al bot con `/generate`.
5. El bot muestra un resumen antes de consumir crédito.
6. Si confirma, recibe:
   - PDF principal del simulacro;
   - PDF separado con clave de respuestas.

AdmiLab no entrega soluciones desarrolladas. La visión del producto es práctica dirigida, no resolución paso a paso.

---

## Flujo Interno

El banco aprobado no se construye automáticamente. La IA puede ayudar a extraer imágenes y sugerir clasificación, pero toda pregunta pasa por revisión humana.

```txt
PDF fuente
-> ChatGPT externo extrae imágenes y sugiere metadata
-> ZIP con images/ + questions.json
-> AdmiLab importa candidatos pending
-> revisor humano aprueba, rechaza o corrige
-> banco aprobado
```

La pregunta se conserva principalmente como **imagen recortada completa**, porque muchas preguntas de admisión incluyen fórmulas, gráficos, tablas o diagramas que no conviene reconstruir solo con texto.

---

## Características Implementadas

- Importación de paquetes ZIP generados externamente.
- Validación de estructura, metadata e imágenes.
- Revisión humana en Streamlit.
- Estados de revisión: `pending`, `approved`, `rejected`, `needs_fix`.
- Reemplazo de imagen con trazabilidad.
- Banco aprobado en SQLite.
- Taxonomía controlada por YAML.
- Selector dinámico por perfiles UNI.
- Landing pública para generar códigos `AD2`.
- API FastAPI para catálogo, códigos, preview, créditos y generación.
- Bot de Telegram por polling.
- Sistema inicial de créditos.
- Generación de PDF principal y PDF de claves.
- PDFs optimizados para entrega por Telegram.
- Tests automatizados con `pytest`.

---

## Arquitectura

```txt
Streamlit Workbench
  importación, revisión, banco y herramientas internas

FastAPI
  catálogo público, códigos AD2, créditos, generación y descarga de PDFs

Landing pública
  formulario académico para construir el código AD2

Telegram Bot
  canal de pedido, confirmación y entrega de PDFs

SQLite
  banco aprobado, usuarios públicos, créditos y generaciones

PyMuPDF
  generación de PDFs imprimibles y optimizados
```

---

## Stack

- Python
- FastAPI
- Streamlit
- SQLite
- PyMuPDF
- Pillow
- PyYAML
- python-telegram-bot
- pytest

Decisiones técnicas importantes:

- Monolito modular en Python para avanzar rápido sin microservicios prematuros.
- SQLite como base inicial para mantener bajo costo operativo.
- Imagen recortada como fuente principal de cada pregunta.
- Taxonomía controlada para evitar categorías inventadas.
- PDFs comprimidos para mantenerse dentro de límites prácticos de Telegram.
- Separación clara entre flujo interno de revisión y flujo público de entrega.

---

## Cómo Correr El Proyecto

Instalar dependencias:

```bash
venv/bin/pip install -r requirements.txt -r requirements-dev.txt
```

Levantar API + landing pública:

```bash
ADMILAB_API_SERVICE_TOKEN=dev-token \
PYTHONPATH=src venv/bin/uvicorn admilab.api.app:app --reload
```

Abrir:

```txt
http://127.0.0.1:8000/
http://127.0.0.1:8000/docs
```

Levantar bot de Telegram:

```bash
ADMILAB_TELEGRAM_BOT_TOKEN='<token-de-botfather>' \
ADMILAB_API_BASE_URL=http://127.0.0.1:8000 \
ADMILAB_API_SERVICE_TOKEN=dev-token \
ADMILAB_TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS=240 \
PYTHONPATH=src venv/bin/python -m admilab.telegram_bot.app
```

Levantar herramienta interna Streamlit:

```bash
PYTHONPATH=src venv/bin/streamlit run src/admilab/review/app.py
```

Ejecutar tests:

```bash
PYTHONPATH=src venv/bin/pytest -q
```

Tests del bot:

```bash
PYTHONPATH=src venv/bin/pytest -q tests/telegram_bot
```

---

## Variables Principales

```txt
ADMILAB_API_SERVICE_TOKEN
ADMILAB_TELEGRAM_BOT_TOKEN
ADMILAB_API_BASE_URL
ADMILAB_TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS
ADMILAB_TAXONOMY_PATH
ADMILAB_EXAM_PROFILES_PATH
ADMILAB_BANK_DB_PATH
ADMILAB_PUBLIC_DB_PATH
ADMILAB_GENERATED_DIR
```

Para desarrollo local se puede usar `dev-token` como token de servicio. En producción debe ser un secreto largo y privado.

---

## Modelo De Créditos

El modelo inicial es:

```txt
1 AdmiCrédito -> 1 simulacro generado
```

Un usuario nuevo recibe créditos iniciales para probar el flujo. Pagos reales, recargas automáticas y panel administrativo quedan fuera del MVP actual.

---

## Calidad Y Seguridad Del Producto

Reglas centrales:

- No aprobar preguntas automáticamente.
- No generar simulacros con preguntas `pending`.
- No usar cursos o temas fuera de la taxonomía.
- No exponer rutas internas ni IDs exactos del banco al usuario final.
- No permitir descargas masivas del banco.
- Registrar generaciones y consumo de créditos.
- Mantener trazabilidad de fuente.
- Mantener PDF principal separado del PDF de claves.

---

## Desarrollo Guiado Por Specs

Las features importantes se documentan en:

```txt
docs/specs/<feature>/
  spec.md
  plan.md
  tasks.md
```

El proyecto sigue una regla simple:

```txt
1 spec = 1 rama
1 task completada = 1 commit
```

Esto ayuda a mantener cambios pequeños, revisables y trazables.

---

## Roadmap Cercano

- Mejorar robustez de entrega por Telegram.
- Pulir la landing pública.
- Preparar despliegue de API y bot.
- Agregar mejores métricas operativas.
- Explorar soporte futuro para otras universidades.
- Evaluar modo para profesores o academias sin convertir AdmiLab en CRM.

---

## Filosofía

AdmiLab no vende "un montón de preguntas".

AdmiLab vende la capacidad de convertir un banco revisado en práctica precisa para el estudiante.

El banco es el insumo. El producto real es el motor que transforma ese banco en simulacros personalizados por temas.

---

## Licencia

Pendiente de definir.
