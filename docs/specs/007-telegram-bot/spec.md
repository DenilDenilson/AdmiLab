# 007-telegram-bot - Spec

## Objetivo

Crear el primer bot de Telegram de AdmiLab como canal confiable de pedido y
entrega de simulacros PDF personalizados.

El flujo principal debe ser:

```txt
usuario envia /generate <codigo academico AD2>
-> bot muestra resumen
-> bot crea o recupera usuario Telegram
-> bot muestra creditos
-> usuario confirma
-> API genera PDF principal y PDF de claves
-> bot entrega ambos PDFs
```

Telegram no debe convertirse en una app de quiz, LMS, CRM, dashboard ni sistema
de pagos. Su responsabilidad inicial es recibir el comando `/generate` con un
codigo academico, confirmar la generacion con creditos y entregar PDFs.

## Por Que Existe

AdmiLab ya cuenta con API FastAPI para catalogo, codigos publicos AD2, preview,
usuarios, creditos, generacion desde codigo y descarga segura de PDF principal
mas PDF de claves.

La landing publica genera codigos academicos AD2, pero esos codigos no son
cupones, permisos ni validaciones de pago. Solo codifican una seleccion
academica. La validacion real ocurre cuando un usuario Telegram con creditos
confirma la generacion.

El bot permite cerrar el primer flujo publico util:

```txt
landing genera codigo academico
-> estudiante envia /generate <codigo> a Telegram
-> AdmiLab entrega simulacro PDF
```

## Usuarios

- Estudiante preuniversitario: envia `/generate <codigo AD2>`, revisa el resumen, confirma y
  recibe sus PDFs.
- Operador del MVP: puede validar el canal de entrega sin implementar pagos
  reales ni dashboard.
- Desarrollador: mantiene una frontera clara entre Telegram, API protegida,
  creditos y generacion de PDFs.

## Historias De Usuario

- Como estudiante, quiero enviar `/generate <codigo AD2>` al bot para preparar mi
  simulacro.
- Como estudiante, quiero ver un resumen legible antes de gastar un credito.
- Como estudiante, quiero saber cuantos creditos tengo antes de confirmar.
- Como estudiante nuevo, quiero recibir 7 creditos de bienvenida.
- Como estudiante, quiero confirmar explicitamente antes de generar.
- Como estudiante, quiero recibir el PDF principal y el PDF de claves.
- Como estudiante, quiero recibir errores claros si escribi mal el codigo.
- Como operador, quiero que cada generacion exitosa consuma 1 credito.
- Como operador, quiero que si la API falla antes de generar, no se entregue un
  resultado incompleto como exitoso.
- Como desarrollador, quiero que el bot no exponga tokens, rutas internas ni
  detalles del banco.

## Decisiones

- Stack:
  - Python;
  - `python-telegram-bot`;
  - cliente HTTP simple hacia la API existente;
  - settings por variables de entorno.
- El bot vive en el mismo repositorio durante el MVP.
- `python-telegram-bot` es la dependencia elegida para comandos, mensajes,
  callbacks de confirmacion y envio de documentos.
- El MVP corre con polling local. Webhook publico queda para una spec futura,
  cuando exista infraestructura HTTPS estable.
- Paquete recomendado:

```txt
src/admilab/telegram_bot/
```

- El bot consume la API existente; no reimplementa catalogo, preview,
  validacion de codigos, creditos ni generacion PDF.
- El codigo AD2 representa solo seleccion academica.
- El codigo AD2 no es cupon, pago, descuento, permiso ni estado de uso.
- Un usuario nuevo recibe 7 creditos mediante la API de usuarios.
- Una generacion exitosa consume 1 credito mediante la API.
- El bot debe exigir confirmacion explicita antes de generar.
- El bot debe entregar siempre:
  - PDF principal;
  - PDF de claves.
- El bot no debe permitir elegir IDs exactos de preguntas.
- El bot no debe exponer listados del banco ni rutas internas.
- El bot no implementa pagos reales en esta spec.
- Admin, dashboard, landing, Callao y B2B quedan fuera de esta spec.

## Tono De Comunicacion

El bot debe sonar como un producto construido para apoyar al postulante, sin
prometer que todo es gratis ni convertir cada mensaje en una venta.

Reglas:

- Ser claro, cercano y sobrio.
- Hablar de practica, simulacros PDF y preparacion por temas.
- Aclarar temprano que generar un simulacro usa creditos.
- Repetir el costo solo en puntos de decision, como preview, creditos
  insuficientes o confirmacion.
- No recordar el costo en cada mensaje si ya fue indicado.
- No prometer ingreso, puntajes, disponibilidad ilimitada ni recargas gratuitas.
- No sonar como academia, quiz online, LMS ni soporte comercial pesado.

## Alcance

Incluye:

- Paquete `src/admilab/telegram_bot/`.
- Configuracion minima por variables de entorno:
  - token de Telegram;
  - base URL de API;
  - token de servicio de API;
  - timeouts;
  - modo polling local.
- Comandos basicos:
  - `/start`;
  - `/help`;
  - `/generate <codigo AD2>`;
  - `/credits`;
  - `/cancel`.
- Recepcion de codigo AD2 solo mediante `/generate <codigo AD2>`.
- Normalizacion basica de codigo:
  - trim;
  - mayusculas;
  - quitar espacios accidentales cuando sea seguro;
  - rechazo claro de textos que no parezcan codigo.
- Preview con `GET /api/codes/{code}/preview`.
- Creacion o recuperacion de usuario Telegram con `POST /api/users`.
- Consulta de creditos con `GET /api/users/{user_id}/credits`.
- Confirmacion con botones inline o comando equivalente.
- Generacion con `POST /api/generations/from-code`.
- Descarga segura de PDF principal desde endpoint de API.
- Descarga segura de PDF de claves desde endpoint de API.
- Entrega de ambos PDFs al chat de Telegram.
- Manejo de errores de API:
  - codigo invalido;
  - preview no disponible;
  - creditos insuficientes;
  - generacion fallida;
  - descarga fallida;
  - timeout;
  - API no disponible.
- Logs utiles sin secretos.
- Tests unitarios y de integracion con clientes fake/mock.
- Documentacion local de configuracion y ejecucion.

## Fuera De Alcance

No incluye:

- Pagos reales.
- Pasarela de pago.
- Cupones.
- Admin panel.
- Dashboard.
- Cambios a landing page.
- Soporte de Callao.
- B2B.
- Web app nueva.
- Webhook publico de Telegram.
- Quiz interactivo dentro de Telegram.
- Correccion de preguntas desde Telegram.
- Revision humana desde Telegram.
- Importacion de paquetes ZIP.
- Exponer catalogo completo desde Telegram.
- Exponer preguntas individuales.
- Exponer IDs exactos de preguntas.
- Descarga masiva del banco.
- Generacion sin creditos.
- Login web o autenticacion completa.

## Flujo Principal Esperado

```txt
Usuario abre bot con /start
-> bot explica que debe usar /generate <codigo AD2>
-> usuario envia /generate <codigo AD2>
-> bot normaliza codigo
-> bot solicita preview a API
-> bot muestra resumen academico
-> bot crea o recupera usuario Telegram
-> bot consulta saldo de creditos
-> bot muestra "Generar por 1 credito"
-> usuario confirma
-> bot llama generacion desde codigo
-> API valida credito y genera PDFs
-> bot descarga PDF principal
-> bot descarga PDF de claves
-> bot envia ambos documentos al usuario
```

## Estados Conversacionales

El bot debe mantener una conversacion simple y predecible:

- `idle`: espera comando.
- `preview_ready`: hay codigo valido y preview mostrado.
- `awaiting_confirmation`: espera confirmacion o cancelacion.
- `generating`: generacion en progreso.
- `delivered`: PDFs entregados.
- `error`: error mostrado y vuelta a `idle` o `preview_ready` segun aplique.

La persistencia conversacional puede ser minima en memoria para el MVP si el
flujo se mantiene stateless entre mensajes. Si se necesita persistencia, debe
ser pequena y no duplicar la base publica de la API.

## Comandos

### `/start`

Debe:

- saludar brevemente;
- explicar que AdmiLab entrega simulacros PDF personalizados;
- pedir que el usuario use `/generate <codigo AD2>`;
- aclarar que el codigo no es cupon ni pago;
- mencionar que la generacion usa creditos sin insistir en cada mensaje
  posterior.

### `/help`

Debe:

- explicar el flujo en pocos pasos;
- listar comandos disponibles;
- indicar que el usuario puede cancelar antes de confirmar;
- evitar convertir el bot en manual extenso.

### `/generate <codigo AD2>`

Debe:

- aceptar el codigo AD2 como argumento del comando;
- responder con guia breve si falta el codigo o no parece AD2;
- no intentar generar ni validar textos libres como `hola`, `ok` o un codigo
  pegado sin comando;
- mostrar preview, creditos y boton de confirmacion cuando el codigo es valido.

### `/credits`

Debe:

- crear o recuperar el usuario Telegram si es necesario;
- mostrar saldo actual;
- mencionar que una generacion exitosa cuesta 1 credito;
- no exponer ledger completo salvo que una spec futura lo pida.

### `/cancel`

Debe:

- cancelar el codigo o confirmacion pendiente;
- volver a estado `idle`;
- no consumir credito.

## Codigo AD2

Reglas:

- El bot debe aceptar un codigo AD2 solo mediante `/generate <codigo AD2>`.
- Un texto normal o un codigo AD2 pegado sin comando debe recibir una guia de
  comandos y no debe llamar preview ni crear usuario.
- El bot debe normalizar errores simples de escritura cuando sea seguro.
- El bot debe rechazar entradas claramente invalidas con mensaje breve.
- El bot debe delegar validacion real, checksum y compatibilidad a la API.
- El bot debe mostrar errores de codigo invalido sin stack traces.
- El bot no debe interpretar el codigo como pago, cupon ni permiso.
- El bot no debe marcar codigos como usados.

## Preview Y Confirmacion

El preview debe mostrar informacion suficiente para que el usuario confirme:

- universidad;
- tipo de examen;
- cursos;
- temas, rangos o modo de seleccion;
- cantidad esperada de preguntas si la API la devuelve;
- warnings academicos si la API los devuelve;
- saldo de creditos del usuario;
- costo de generacion: 1 credito.

Antes de generar, el usuario debe confirmar con una accion explicita.

No se debe generar automaticamente despues de enviar `/generate`; antes debe
haber confirmacion explicita.

## Creditos

Reglas:

- El bot no calcula saldos localmente.
- El bot usa la API como fuente de verdad.
- El bot crea o recupera usuario con provider `telegram`.
- El identificador externo debe ser el `telegram_user_id`.
- Un usuario nuevo recibe 7 creditos por la API.
- Una generacion exitosa consume 1 credito por la API.
- Si el usuario no tiene creditos suficientes, el bot debe explicar el problema
  sin ofrecer pagos reales en esta spec.
- El bot no debe prometer recargas automaticas.

## Generacion Y Entrega

La generacion debe ocurrir solo despues de confirmar.

El bot debe:

- llamar `POST /api/generations/from-code` con el usuario y codigo;
- esperar respuesta segura de generacion;
- descargar el PDF principal por endpoint seguro;
- descargar el PDF de claves por endpoint seguro;
- enviar ambos archivos como documentos;
- usar nombres de archivo legibles;
- mostrar un mensaje de exito cuando ambos documentos hayan sido enviados.

Si una descarga falla despues de generar, el bot debe mostrar un error claro y
registrar el incidente sin exponer rutas internas. La politica exacta de
reintento puede ser simple en el MVP.

## Seguridad Y Privacidad

El bot debe:

- cargar tokens desde variables de entorno;
- no imprimir tokens en logs;
- no enviar rutas internas al usuario;
- no enviar trazas de Python al usuario;
- no exponer URLs internas de descarga si no son necesarias;
- no registrar contenido sensible innecesario;
- no aceptar paths, IDs de preguntas ni parametros de banco desde mensajes;
- no permitir descarga masiva;
- no exponer el banco aprobado.

## Errores Esperados

El bot debe manejar de forma legible:

- comando desconocido;
- codigo AD2 ausente;
- codigo AD2 mal escrito;
- checksum invalido reportado por API;
- codigo con version no soportada;
- preview no disponible;
- usuario no pudo crearse;
- creditos insuficientes;
- generacion fallida;
- PDF principal no disponible;
- PDF de claves no disponible;
- timeout;
- API no disponible;
- token de servicio mal configurado.

## Criterios De Aceptacion

- `/start` y `/help` explican el flujo sin prometer pagos ni quizzes.
- Un codigo AD2 valido muestra preview y saldo.
- Un codigo AD2 invalido muestra error claro.
- El bot no genera PDF sin confirmacion.
- Con creditos suficientes, una confirmacion genera y entrega dos PDFs.
- Con creditos insuficientes, no se llama generacion y se muestra error claro.
- Una generacion exitosa descuenta 1 credito por API.
- El bot no expone tokens, rutas internas, stack traces ni IDs exactos de
  preguntas.
- Los tests cubren parseo de comandos, codigo invalido, preview, creditos
  insuficientes, confirmacion, generacion exitosa, entrega de dos PDFs, errores
  de API y seguridad de mensajes/logs.
