# 005-admilab-api - Spec

## Objetivo

Crear la primera API publica de AdmiLab con FastAPI para que futuras interfaces,
como landing page y Telegram bot, puedan consumir el motor de generacion de
simulacros sin duplicar logica.

La API debe exponer catalogo academico, codigos compactos de seleccion, preview
de selecciones, creditos MVP y generacion de PDFs publicos desde el banco
aprobado.

Esta spec no implementa Telegram. Telegram vendra despues como cliente de esta
API.

## Por Que Existe

AdmiLab ya puede construir banco aprobado, seleccionar preguntas por perfiles UNI
y generar un PDF principal mas un PDF separado de claves. El siguiente paso es
sacar esa capacidad del Workbench interno y ofrecer una superficie programatica
controlada.

La API permite:

- que una landing publica genere codigos academicos desde un formulario;
- que un bot de Telegram decodifique codigos y genere PDFs;
- que creditos y generaciones vivan en un lugar central;
- que el core de examenes siga siendo Python y no se replique en otro sistema.

## Usuarios

- Estudiante: usa un formulario publico, obtiene un codigo academico y luego
  podra recibir su simulacro desde un canal de entrega.
- Cliente de API: landing, bot u otra interfaz que necesita catalogo, preview y
  generacion.
- Operador interno: puede probar la API localmente antes de conectar Telegram.
- Desarrollador: mantiene una frontera clara entre API publica, creditos y core
  de generacion.

## Historias De Usuario

- Como estudiante, quiero elegir universidad, tipo de examen y temas desde un
  formulario simple.
- Como estudiante, quiero recibir un codigo corto que represente mi seleccion
  academica.
- Como estudiante, quiero que el sistema me muestre un resumen antes de generar.
- Como estudiante, quiero que al generar se entregue siempre PDF principal y PDF
  de claves.
- Como operador, quiero que un usuario nuevo reciba 7 creditos gratis.
- Como operador, quiero que cada generacion consuma 1 credito y quede registrada.
- Como desarrollador, quiero que el codigo academico no sea un cupon ni marque
  uso.
- Como desarrollador, quiero endpoints JSON testeables antes de implementar el
  bot de Telegram.

## Decisiones

- Stack:
  - FastAPI;
  - Uvicorn;
  - SQLite;
  - Pydantic;
  - Python existente de AdmiLab para seleccion y PDFs.
- La API vive en este mismo repositorio durante el MVP.
- El codigo academico compacto codifica solo selecciones academicas.
- El codigo academico no contiene alias, usuario, creditos ni permisos.
- El codigo academico no se marca como usado.
- El codigo academico puede compartirse sin problema.
- La validacion real ocurre por usuario y creditos.
- Un usuario nuevo recibe 7 creditos gratis.
- Cada generacion exitosa consume 1 credito.
- La landing publica solo debe usar catalogo, encode y preview.
- Los endpoints que crean usuarios, consumen creditos o generan PDFs son para
  clientes confiables, como el futuro bot de Telegram, y deben requerir una
  proteccion minima por token de servicio hasta que exista autenticacion formal.
- Cada generacion entrega siempre:
  - PDF principal;
  - PDF de claves.
- Telegram queda fuera de esta spec.
- Pagos quedan fuera de esta spec.

## Alcance

Incluye:

- App FastAPI minima.
- Healthcheck.
- Catalogo publico de universidades, examenes, cursos y temas ordenados.
- Contratos Pydantic para requests y responses publicos.
- Encoder y decoder de codigo academico compacto.
- Version del codigo academico.
- Checksum corto para detectar errores de escritura.
- Version de taxonomia/perfiles dentro del codigo o su payload decodificado.
- Preview de codigo academico.
- Preview con resumen academico y disponibilidad suficiente/insuficiente cuando
  el banco configurado lo permita.
- Persistencia SQLite para usuarios publicos, saldos, ledger de creditos y
  generaciones publicas.
- Grant inicial de 7 creditos para usuarios nuevos.
- Reserva atomica de 1 credito antes de generar y finalizacion del consumo solo
  cuando la generacion fue exitosa.
- Reversion o compensacion de la reserva si la generacion falla antes de
  entregar PDFs.
- Proteccion minima por token de servicio en endpoints que mutan usuarios,
  creditos o generaciones.
- Endpoint para generar simulacro desde codigo academico.
- Registro de generacion publica.
- Endpoints seguros para consultar o descargar PDFs generados.
- Endpoint minimo para observaciones o feedback.
- Landing/formulario minimo y funcional para generar codigos.
- Tests unitarios, de contrato y end-to-end de API.
- Documentacion de comandos locales.

## Fuera De Alcance

No incluye:

- Telegram bot.
- Webhook de Telegram.
- Pagos reales.
- Pasarela de pago.
- Autenticacion completa.
- Login web.
- Sesiones avanzadas.
- Admin panel.
- Landing page con diseno final.
- App movil.
- LMS, CRM, aula virtual o quiz online.
- Generacion gratuita sin creditos.
- Marcar codigos como usados.
- Guardar codigos como solicitudes obligatorias en servidor.
- Exponer listados de preguntas individuales del banco.
- Permitir elegir IDs exactos de preguntas.
- Descargar el banco completo.

## Flujo Publico Esperado

```txt
Landing/Form
-> GET /api/catalog
-> estudiante elige universidad, examen y temas
-> POST /api/codes/encode
-> API devuelve codigo compacto
-> futuro bot recibe codigo
-> GET /api/codes/{code}/preview
-> bot muestra resumen
-> usuario confirma
-> POST /api/generations/from-code
-> API valida/reserva credito
-> API genera PDF principal y PDF de claves
-> API finaliza consumo del credito
-> API registra generacion
-> bot descarga y entrega ambos PDFs
```

## Codigo Academico Compacto

El codigo academico es un selector compacto y compartible.

Debe representar:

- version del contrato de codigo;
- universidad;
- tipo de examen;
- modo de seleccion por curso;
- todos los temas, rango de temas o lista explicita de temas;
- version de taxonomia/perfiles necesaria para decodificar con seguridad;
- checksum corto de escritura.

No debe representar:

- usuario;
- alias;
- creditos;
- saldo;
- permiso de generacion;
- estado usado/no usado;
- pregunta exacta del banco.

Reglas:

- Debe ser legible y razonablemente corto.
- Debe evitar caracteres confusos cuando sea posible.
- Debe fallar con error claro si el checksum no coincide.
- Debe fallar si la version del codigo no esta soportada.
- Debe fallar si la version de taxonomia/perfiles no es compatible.
- Debe poder decodificarse sin consultar una tabla de codigos guardados.
- Puede usarse muchas veces por distintos usuarios, siempre sujeto a creditos.

## Catalogo Publico

El catalogo debe derivarse de las fuentes de verdad actuales:

```txt
taxonomy/uni.yaml
taxonomy/exam_profiles.yaml
```

Debe exponer solo informacion necesaria para construir selecciones:

- universidades disponibles;
- examenes disponibles por universidad;
- cursos y cuotas por examen;
- topics ordenados por curso;
- subtopics ordenados cuando apliquen;
- modos de seleccion soportados:
  - todos los temas;
  - rango desde/hasta;
  - lista explicita de temas.

No debe exponer:

- preguntas individuales;
- IDs de preguntas;
- rutas internas;
- hashes de imagenes;
- conteos que permitan reconstruir el banco masivamente si no son necesarios.

## Creditos MVP

La API debe manejar creditos de forma simple y auditable.

Reglas:

- Un usuario nuevo recibe 7 creditos gratis.
- El grant inicial ocurre una sola vez por usuario.
- Una generacion exitosa consume finalmente 1 credito.
- Antes de generar, el sistema debe reservar o debitar provisionalmente 1
  credito para evitar generaciones gratuitas por carreras o doble click.
- Si la generacion falla antes de producir ambos PDFs, la reserva debe
  revertirse o compensarse en el ledger.
- No se permite saldo negativo.
- El consumo debe quedar registrado en un ledger.
- Si la generacion falla antes de crear PDFs, no debe consumirse credito.
- Si el credito se consume y la escritura final falla, el evento debe quedar
  registrado con estado de error para revision.

## Generacion Desde Codigo

El endpoint de generacion debe:

1. recibir usuario publico y codigo academico;
2. decodificar y validar el codigo;
3. construir request dinamico equivalente al Workbench;
4. calcular disponibilidad cuando sea necesario;
5. validar saldo y reservar credito;
6. generar PDF principal y PDF de claves;
7. finalizar consumo si la generacion fue exitosa;
8. revertir o compensar la reserva si la generacion falla antes de exito;
9. registrar la generacion publica;
10. devolver metadata JSON sin rutas internas inseguras.

## Archivos PDF

La API debe devolver referencias seguras a:

- PDF principal;
- PDF de claves.

Los endpoints de archivos no deben aceptar paths arbitrarios del usuario. Deben
resolver por `generation_id` o identificador publico controlado.

## Observaciones Y Feedback

La API debe incluir un endpoint simple para recibir observaciones.

Casos esperados:

- error en una pregunta;
- problema de impresion;
- tema mal clasificado;
- PDF no abre;
- sugerencia del estudiante.

El feedback debe poder vincularse opcionalmente a:

- `generation_id`;
- codigo academico;
- usuario publico;
- canal futuro.

## Criterios De Aceptacion

- La API arranca localmente con Uvicorn.
- `GET /api/health` responde estado OK.
- `GET /api/catalog` devuelve perfiles UNI existentes y topics ordenados.
- `POST /api/codes/encode` produce un codigo academico versionado.
- `GET /api/codes/{code}/preview` devuelve resumen legible.
- Un codigo con checksum invalido falla con error claro.
- Un usuario nuevo recibe 7 creditos una sola vez.
- Una generacion exitosa descuenta 1 credito.
- Una generacion sin saldo falla sin crear PDFs exitosos.
- La generacion desde codigo produce PDF principal y PDF de claves.
- La respuesta JSON no expone rutas internas arbitrarias ni IDs de banco.
- El registro de generacion conserva trazabilidad interna.
- El endpoint de feedback guarda observaciones.
- El formulario minimo puede construir un codigo desde catalogo.
- Los tests e2e cubren catalogo, codigo, preview, creditos y generacion.
