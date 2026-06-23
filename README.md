<h1 align="center">AdmiLab</h1>

<p align="center">
  <img alt="Estado" src="https://img.shields.io/badge/estado-MVP%20funcional%20en%20desarrollo-2563eb">
  <img alt="Enfoque" src="https://img.shields.io/badge/enfoque-Per%C3%BA%20%7C%20UNI-d97706">
  <img alt="Stack" src="https://img.shields.io/badge/stack-Python%20%2B%20FastAPI%20%2B%20Streamlit-16a34a">
  <img alt="Entrega" src="https://img.shields.io/badge/entrega-PDF%20por%20Telegram-7c3aed">
  <img alt="SDD" src="https://img.shields.io/badge/desarrollo-SDD%20%2B%20IA-0f766e">
</p>

<p align="center">
  <strong>Motor de simulacros personalizados de admisión universitaria en PDF.</strong><br>
  De un banco de preguntas revisado a práctica precisa por <strong>universidad</strong>, <strong>curso</strong> y <strong>temas</strong>.
</p>

<p align="center">
  <a href="#problema">Problema</a> ·
  <a href="#capturas">Capturas</a> ·
  <a href="#arquitectura">Arquitectura</a> ·
  <a href="#cómo-correrlo">Cómo correrlo</a> ·
  <a href="#roadmap">Roadmap</a>
</p>

---

## 🧭 Resumen

**AdmiLab** genera simulacros personalizados de admisión universitaria en PDF a partir de un banco de preguntas revisado y clasificado.

El MVP está enfocado en estudiantes preuniversitarios de Perú, empezando por admisión **UNI**.

> 🧩 **AdmiLab no es un LMS, no es un CRM educativo y no es una academia virtual.**  
> Convierte un banco de preguntas revisado en **práctica precisa por temas**.

| Estado público | Demo | Artículo técnico | Release |
|---|---|---|---|
| `MVP funcional en desarrollo` | `Pendiente de despliegue público` | `Pendiente de publicación` | `v0.1.0 sugerida` |

---

## 🚨 Problema

En la preparación preuniversitaria tradicional:

| Dolor | Consecuencia |
|---|---|
| 📚 El material está en PDFs grandes | El estudiante pierde tiempo buscando preguntas útiles |
| 🧱 Se practican exámenes completos muy pronto | El estudiante se frustra con temas que aún no estudió |
| 🔍 Es difícil encontrar preguntas por tema | La práctica no coincide con el avance real |
| 🏷️ Los bancos de preguntas no tienen metadata útil | No se pueden generar simulacros precisos |

AdmiLab permite que el estudiante practique exactamente lo que ya estudió:

```txt
"Ya estudié cinemática, dinámica, funciones y enlace químico.
Genérame un simulacro con preguntas de esos temas."
```

El resultado es un **PDF imprimible** con preguntas organizadas según una selección académica.

---

## 🖼️ Capturas

### 🌐 Landing pública

El estudiante selecciona universidad, tipo de simulacro, cursos y temas. La landing genera un código académico `AD2` que luego se envía al bot de Telegram.

<p align="center">
  <img src="docs/assets/admilab-landing.png" alt="Landing pública de AdmiLab para generar códigos AD2" width="920">
</p>

### 🛠️ Workbench interno

La herramienta interna en Streamlit permite revisar preguntas candidatas antes de incorporarlas al banco aprobado.

<p align="center">
  <img src="docs/assets/streamlit-questions.png" alt="Workbench interno de AdmiLab en Streamlit para revisión humana" width="920">
</p>

### 🤖 Flujo por Telegram

El bot recibe el código `AD2`, muestra un resumen, solicita confirmación y entrega el PDF principal junto con la clave de respuestas.

<table>
  <tr>
    <td><img src="docs/assets/admilab-tg1.png" alt="Bot de Telegram mostrando resumen del simulacro" width="260"></td>
    <td><img src="docs/assets/admilab-tg2.png" alt="Bot de Telegram confirmando generación de simulacro" width="260"></td>
    <td><img src="docs/assets/admilab-tg3.png" alt="Bot de Telegram entregando PDFs generados" width="260"></td>
  </tr>
</table>

---

## 🚦 Estado Actual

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

También existe una herramienta interna para construir y mantener el banco:

```txt
ZIP externo con images/ + questions.json
-> importación
-> revisión humana
-> preguntas approved
-> banco SQLite
-> generación de simulacros
```

| Flujo | Estado | Resultado |
|---|---:|---|
| Landing pública | Funcional | Genera códigos `AD2` |
| Bot de Telegram | Funcional | Entrega PDFs al estudiante |
| API FastAPI | Funcional | Preview, créditos y generación |
| Workbench Streamlit | Funcional | Revisión humana del banco |
| Pagos reales | Pendiente | Fuera del MVP actual |

---

## 👨‍🎓 Producto Para Estudiantes

El flujo público está pensado para ser simple:

| Paso | Acción |
|---:|---|
| 1 | El estudiante entra a la landing. |
| 2 | Selecciona universidad, tipo de simulacro, cursos y temas. |
| 3 | La landing genera un código académico `AD2`. |
| 4 | El estudiante envía el código al bot con `/generate`. |
| 5 | El bot muestra un resumen antes de consumir crédito. |
| 6 | Si confirma, recibe el **PDF principal** y el **PDF de claves**. |

> ⚠️ AdmiLab no entrega soluciones desarrolladas. La visión del producto es **práctica dirigida**, no resolución paso a paso.

---

## 🧪 Flujo Interno

El banco aprobado no se construye automáticamente. La IA puede ayudar a extraer imágenes y sugerir clasificación, pero toda pregunta pasa por revisión humana.

```txt
PDF fuente
-> ChatGPT externo extrae imágenes y sugiere metadata
-> ZIP con images/ + questions.json
-> AdmiLab importa candidatos pending
-> revisor humano aprueba, rechaza o corrige
-> banco aprobado
```

> 🖼️ La pregunta se conserva principalmente como **imagen recortada completa**, porque muchas preguntas de admisión incluyen fórmulas, gráficos, tablas o diagramas que no conviene reconstruir solo con texto.

---

## ✅ Características Implementadas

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

## 🧱 Arquitectura

```mermaid
flowchart LR
    A[Landing pública] -->|genera código AD2| B[FastAPI]
    C[Telegram Bot] -->|/generate AD2| B
    B -->|genera| D[PDF principal]
    B -->|genera| E[PDF de claves]
    F[Streamlit Workbench] -->|revisión humana| G[(SQLite)]
    B --> G
    G -->|preguntas approved| B
```

| Componente | Rol |
|---|---|
| **Streamlit Workbench** | Importación, revisión, banco y herramientas internas. |
| **FastAPI** | Catálogo público, códigos `AD2`, créditos, generación y descarga de PDFs. |
| **Landing pública** | Formulario académico para construir el código `AD2`. |
| **Telegram Bot** | Canal de pedido, confirmación y entrega de PDFs. |
| **SQLite** | Banco aprobado, usuarios públicos, créditos y generaciones. |
| **PyMuPDF** | Generación de PDFs imprimibles y optimizados. |

> 🧠 La arquitectura se mantiene como **monolito modular** para avanzar rápido sin partir prematuramente el sistema en microservicios.

---

## ⚙️ Stack

![Python](https://img.shields.io/badge/Python-111?style=flat-square&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-111?style=flat-square&logo=fastapi)
![Streamlit](https://img.shields.io/badge/Streamlit-111?style=flat-square&logo=streamlit)
![SQLite](https://img.shields.io/badge/SQLite-111?style=flat-square&logo=sqlite)
![Telegram](https://img.shields.io/badge/Telegram%20Bot-111?style=flat-square&logo=telegram)
![pytest](https://img.shields.io/badge/pytest-111?style=flat-square&logo=pytest)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-111?style=flat-square)
![Pillow](https://img.shields.io/badge/Pillow-111?style=flat-square)
![PyYAML](https://img.shields.io/badge/PyYAML-111?style=flat-square)

### 🧠 Decisiones técnicas importantes

- **Monolito modular** en Python para avanzar rápido sin microservicios prematuros.
- **SQLite** como base inicial para mantener bajo costo operativo.
- **Imagen recortada** como fuente principal de cada pregunta.
- **Taxonomía controlada** para evitar categorías inventadas.
- **PDFs comprimidos** para mantenerse dentro de límites prácticos de Telegram.
- Separación clara entre flujo interno de revisión y flujo público de entrega.
- **Spec Driven Development + IA** como forma de convertir ideas en specs, planes, tasks y commits pequeños.

---

## 🚀 Cómo Correrlo

### 1. 📦 Instalar dependencias

```bash
venv/bin/pip install -r requirements.txt -r requirements-dev.txt
```

### 2. 🌐 Levantar API + landing pública

```bash
ADMILAB_API_SERVICE_TOKEN=dev-token \
PYTHONPATH=src venv/bin/uvicorn admilab.api.app:app --reload
```

Abrir:

```txt
http://127.0.0.1:8000/
http://127.0.0.1:8000/docs
```

### 3. 🤖 Levantar bot de Telegram

```bash
ADMILAB_TELEGRAM_BOT_TOKEN='<token-de-botfather>' \
ADMILAB_API_BASE_URL=http://127.0.0.1:8000 \
ADMILAB_API_SERVICE_TOKEN=dev-token \
ADMILAB_TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS=240 \
PYTHONPATH=src venv/bin/python -m admilab.telegram_bot.app
```

### 4. 🛠️ Levantar herramienta interna Streamlit

```bash
PYTHONPATH=src venv/bin/streamlit run src/admilab/review/app.py
```

### 5. 🧪 Ejecutar tests

```bash
PYTHONPATH=src venv/bin/pytest -q
```

Tests del bot:

```bash
PYTHONPATH=src venv/bin/pytest -q tests/telegram_bot
```

---

## 🔐 Variables Principales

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

> 🔒 Para desarrollo local se puede usar `dev-token` como token de servicio. En producción debe ser un secreto largo y privado.

---

## 🏷️ Release Actual

Versión sugerida para publicación inicial:

```txt
v0.1.0 - MVP end-to-end
```

Alcance de `v0.1.0`:

- Importar paquetes externos con preguntas e imágenes.
- Revisar manualmente preguntas candidatas.
- Construir banco aprobado en SQLite.
- Generar simulacros PDF y clave de respuestas.
- Crear códigos públicos `AD2` desde landing.
- Confirmar y entregar PDFs por Telegram.
- Registrar usuarios, créditos y generaciones.

---

## 🪙 Modelo De Créditos

El modelo inicial es:

```txt
1 AdmiCrédito -> 1 simulacro generado
```

Un usuario nuevo recibe créditos iniciales para probar el flujo. Pagos reales, recargas automáticas y panel administrativo quedan fuera del MVP actual.

---

## 🛡️ Calidad Y Seguridad Del Producto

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

## ⚠️ Limitaciones Actuales

- El banco inicial está enfocado en UNI; otras universidades quedan para etapas futuras.
- La extracción visual inicial todavía ocurre fuera de AdmiLab.
- El sistema de créditos es funcional para MVP, pero aún no incluye pagos reales.
- El bot usa polling por simplicidad; webhook queda para despliegue productivo.
- La landing es funcional y minimalista, pendiente de una capa visual más pulida.
- No se entregan soluciones desarrolladas, solo preguntas y clave de respuestas.
- La operación comercial requiere revisar licencias y permisos de uso del material fuente.

---

## 🧬 Desarrollo Impulsado Por IA Y SDD

<p align="center">
  <img alt="Spec Driven Development" src="https://img.shields.io/badge/logro-Spec%20Driven%20Development-0f766e">
  <img alt="AI assisted" src="https://img.shields.io/badge/logro-AI%20assisted%20engineering-4f46e5">
  <img alt="Task commits" src="https://img.shields.io/badge/pr%C3%A1ctica-1%20task%20%3D%201%20commit-9333ea">
</p>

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

## 🗺️ Roadmap

- Publicar demo web y bot en infraestructura estable.
- Cerrar flujo de créditos con pagos o recargas manuales controladas.
- Agregar dashboard interno para créditos, generaciones y observaciones.
- Mejorar la landing pública con diseño final y analytics básicos.
- Abrir soporte progresivo para más universidades.
- Explorar modo B2B para profesores o academias sin convertir AdmiLab en CRM.

---

## 💡 Filosofía

> 💡 AdmiLab no vende "un montón de preguntas".  
> Vende la capacidad de convertir un banco revisado en **práctica precisa para el estudiante**.

El banco es el insumo. El producto real es el motor que transforma ese banco en simulacros personalizados por temas.

---

## 📄 Licencia

Pendiente de definir.
