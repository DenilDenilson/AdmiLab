# 005-admilab-api - Plan

## Enfoque General

Construir una API publica delgada sobre el core existente de AdmiLab.

La API no debe reimplementar seleccion, disponibilidad ni generacion PDF. Debe
orquestar modulos existentes y agregar tres capacidades nuevas:

```txt
catalogo publico
-> codigo academico compacto
-> creditos/generaciones publicas
```

El bot de Telegram y la landing final consumiran esta API en specs posteriores.

## Arquitectura Propuesta

Modulos nuevos probables:

```txt
src/admilab/api/
  app.py
  settings.py
  schemas.py
  errors.py

src/admilab/public_catalog/
  service.py
  schemas.py

src/admilab/public_codes/
  models.py
  codec.py
  preview.py

src/admilab/credits/
  models.py
  repository.py
  service.py

src/admilab/public_generations/
  models.py
  repository.py
  service.py

src/admilab/public_site/
  templates/
  static/
```

La implementacion final puede usar menos archivos si el codigo queda mas simple.
No se deben mover modulos existentes sin necesidad.

## Dependencias

Agregar dependencias cuando se implemente la app API:

```txt
fastapi
uvicorn
pydantic
```

Si FastAPI ya trae Pydantic transitivamente, aun asi los modelos publicos deben
ser explicitos y testeables.

No agregar frameworks frontend pesados en esta spec.

## Configuracion

La API debe permitir configurar:

```txt
ADMILAB_DATA_DIR
ADMILAB_TAXONOMY_PATH
ADMILAB_EXAM_PROFILES_PATH
ADMILAB_BANK_DB_PATH
ADMILAB_PUBLIC_DB_PATH
ADMILAB_GENERATED_DIR
ADMILAB_API_SERVICE_TOKEN
```

Valores por defecto:

```txt
data/
taxonomy/uni.yaml
taxonomy/exam_profiles.yaml
data/approved/question_bank.sqlite
data/public/admilab_public.sqlite
data/generated/
unset o valor local solo para desarrollo
```

## Endpoints Iniciales

Health:

```txt
GET /api/health
```

Catalogo:

```txt
GET /api/catalog
```

Codigos:

```txt
POST /api/codes/encode
GET  /api/codes/{code}/preview
```

Usuarios y creditos:

```txt
POST /api/users
GET  /api/users/{user_id}/credits
```

Generaciones:

```txt
POST /api/generations/from-code
GET  /api/generations/{generation_id}
GET  /api/generations/{generation_id}/files/main
GET  /api/generations/{generation_id}/files/answer-key
```

Feedback:

```txt
POST /api/feedback
```

Los endpoints que mutan usuarios, creditos o generaciones deben exigir un token
de servicio por header en el MVP. La landing publica no debe llamarlos; solo
debe usar catalogo, encode y preview.

El nombre final de rutas puede ajustarse durante implementacion si los tests y
docs quedan actualizados.

## Contratos De Datos

Modelos sugeridos:

```txt
PublicCatalogResponse
PublicUniversity
PublicExamProfile
PublicCourseSelectionOption
PublicTopicOption
PublicSubtopicOption

PublicSelectionRequest
PublicCourseSelection
PublicCodeResponse
PublicCodePreviewResponse

PublicUserCreateRequest
PublicUserResponse
CreditBalanceResponse
CreditLedgerEntry

GenerationFromCodeRequest
PublicGenerationResponse
PublicGeneratedFile

FeedbackRequest
FeedbackResponse
```

Los modelos Pydantic deben evitar aceptar campos extra cuando eso pueda abrir una
superficie insegura.

## Catalogo Publico

El catalogo debe cargar y validar:

```txt
taxonomy/uni.yaml
taxonomy/exam_profiles.yaml
```

Debe reutilizar helpers existentes cuando sea posible:

```txt
src/admilab/exams/profiles.py
src/admilab/exams/topic_ranges.py
src/admilab/exams/dynamic_request.py
```

El catalogo debe convertir IDs internos a labels humanos cuando existan, pero
puede conservar IDs academicos necesarios para requests.

## Codigo Academico

El codec debe ser puro y testeable.

Responsabilidades:

- normalizar una seleccion publica;
- serializarla a un payload compacto;
- agregar version;
- agregar version de taxonomia/perfiles;
- calcular checksum;
- decodificar;
- validar checksum;
- devolver errores de forma clara.

La primera version puede priorizar robustez sobre compresion extrema. El codigo
debe poder evolucionar con una version `v1`.

Formato conceptual:

```txt
<version><payload><checksum>
```

El payload debe codificar:

```txt
university
exam_type
topic selections
taxonomy version
profiles version
```

No codificar:

```txt
user_id
alias
creditos
generation_id
bank_question_id
```

## Preview

El preview debe convertir un codigo en resumen legible sin generar PDF ni
consumir credito.

Debe devolver:

- universidad;
- tipo de examen;
- cursos;
- cuotas;
- modo por curso;
- temas o rangos visibles;
- total de preguntas esperado;
- disponibilidad agregada o `can_generate` cuando haya banco configurado;
- warnings si la taxonomia/perfiles cambiaron.

## SQLite Publico

Crear una base separada del banco aprobado:

```txt
data/public/admilab_public.sqlite
```

Tablas sugeridas:

```txt
public_users
credit_ledger
public_generations
public_feedback
```

`public_users`:

```txt
id
provider
provider_user_id
display_name
initial_grant_applied
created_at
updated_at
```

`credit_ledger`:

```txt
id
user_id
event_type
amount
balance_after
generation_id
reservation_id
notes
created_at
```

`public_generations`:

```txt
id
generation_id
user_id
public_code
decoded_selection_json
main_pdf_path
answer_key_pdf_path
status
credit_ledger_id
created_at
finished_at
```

`public_feedback`:

```txt
id
user_id
generation_id
public_code
message
category
created_at
```

## Creditos

Implementar un servicio pequeno:

```txt
create_or_get_user(...)
grant_initial_credits(user_id)
get_credit_balance(user_id)
reserve_credit(user_id, amount=1, generation_id=...)
finalize_credit_reservation(reservation_id)
refund_credit_reservation(reservation_id)
```

Reglas:

- grant inicial solo una vez;
- saldo calculado desde ledger o cacheado de forma consistente;
- reserva atomica;
- finalizacion del consumo tras generacion exitosa;
- reversion o compensacion si la generacion falla antes de entregar PDFs;
- no saldo negativo;
- errores claros para saldo insuficiente.

## Generacion Publica

La generacion desde codigo debe reutilizar:

```txt
src/admilab/exams/dynamic_request.py
src/admilab/exams/availability.py
src/admilab/exams/generator.py
```

Flujo:

1. decodificar codigo;
2. construir `DynamicExamRequest`;
3. validar disponibilidad;
4. validar credito y reservar 1 credito;
5. generar PDFs;
6. finalizar consumo si la generacion fue exitosa;
7. revertir o compensar reserva si la generacion falla antes de exito;
8. registrar generacion publica;
9. devolver metadata segura.

La seleccion no debe permitir IDs exactos de preguntas.

## Archivos

Los endpoints de archivos deben resolver usando `generation_id` y registros en
`public_generations`.

No aceptar paths enviados por el cliente.

No devolver rutas internas en respuestas publicas. La respuesta puede devolver
URLs relativas controladas, por ejemplo:

```txt
/api/generations/<generation_id>/files/main
/api/generations/<generation_id>/files/answer-key
```

## Landing/Form Minimo

Crear una pagina funcional, no una landing final de marketing.

Debe:

- cargar catalogo;
- permitir elegir universidad;
- permitir elegir tipo de examen;
- mostrar cursos/cuotas derivadas;
- permitir `todos los temas`;
- permitir rango desde/hasta;
- dejar preparada la opcion de lista explicita de temas;
- llamar `POST /api/codes/encode`;
- mostrar codigo generado;
- mostrar resumen o link al preview.

No debe:

- generar PDF directamente sin usuario/creditos;
- exponer preguntas individuales;
- incluir framework frontend pesado.

## Testing

Priorizar tests puros antes de tests HTTP:

- catalogo;
- codec;
- preview;
- SQLite/creditos;
- generacion desde codigo;
- endpoints FastAPI con cliente de test;
- e2e API.

Tests e2e deben poder usar DB temporal y archivos temporales sin tocar datos
reales.

## Seguridad MVP

Esta spec no implementa seguridad completa, pero debe evitar errores obvios:

- no paths arbitrarios;
- no IDs exactos de preguntas;
- no saldo negativo;
- no exponer banco completo;
- no descargar archivos fuera de `data/generated`;
- no confiar en codigo con checksum invalido;
- no aceptar payloads con campos extra peligrosos.

## Cierre

La spec se considera lista cuando:

- API local arranca;
- catalogo y codec funcionan;
- creditos MVP funcionan;
- generacion desde codigo produce dos PDFs;
- archivos se descargan por endpoints seguros;
- landing minima genera codigos;
- tests pasan;
- existe documentacion de prueba manual.
