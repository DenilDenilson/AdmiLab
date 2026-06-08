# 005-admilab-api - Tasks

## T001 - Escribir Contratos De API Publica

- [ ] Confirmar rama `005-AdmiLab-api`.
- [ ] Leer `AGENTS.md`.
- [ ] Leer `docs/specs/004d-dynamic-exam-pdf-selection/`.
- [ ] Leer `docs/specs/004e-improvement-pdf/`.
- [ ] Definir endpoints iniciales de API.
- [ ] Definir modelos de request y response.
- [ ] Definir errores publicos esperados.
- [ ] Definir proteccion minima por token de servicio para endpoints mutables.
- [ ] Confirmar que Telegram, pagos y landing final quedan fuera de alcance.
- [ ] Agregar tests de contrato para los modelos publicos o snapshot JSON
  minimo.

## T002 - Implementar App FastAPI Minima

- [ ] Agregar dependencias `fastapi` y `uvicorn`.
- [ ] Crear paquete `src/admilab/api/`.
- [ ] Crear app FastAPI en `src/admilab/api/app.py`.
- [ ] Agregar configuracion minima de rutas y settings.
- [ ] Agregar setting opcional `ADMILAB_API_SERVICE_TOKEN`.
- [ ] Exponer `GET /api/health`.
- [ ] Agregar tests con cliente de FastAPI.
- [ ] Documentar comando local para levantar Uvicorn.

## T003 - Exponer Catalogo Publico

- [ ] Crear servicio de catalogo publico.
- [ ] Cargar `taxonomy/uni.yaml`.
- [ ] Cargar `taxonomy/exam_profiles.yaml`.
- [ ] Reutilizar validacion de perfiles existente.
- [ ] Exponer universidades disponibles.
- [ ] Exponer examenes por universidad.
- [ ] Exponer cursos, cuotas y labels humanos.
- [ ] Exponer topics ordenados.
- [ ] Exponer subtopics ordenados cuando apliquen.
- [ ] Exponer modos soportados: `all_topics`, `topic_range`,
  `explicit_topics`.
- [ ] No exponer preguntas individuales ni IDs de banco.
- [ ] Agregar tests de `GET /api/catalog`.

## T004 - Disenar Contrato Del Codigo Academico Compacto

- [ ] Definir version inicial del codigo.
- [ ] Definir alfabeto legible para el codigo.
- [ ] Definir checksum corto de escritura.
- [ ] Definir como se codifica universidad.
- [ ] Definir como se codifica tipo de examen.
- [ ] Definir como se codifica seleccion por curso.
- [ ] Definir como se codifica `all_topics`.
- [ ] Definir como se codifica `topic_range`.
- [ ] Definir como se codifica `explicit_topics` para uso futuro.
- [ ] Incluir version de taxonomia/perfiles.
- [ ] Documentar que el codigo no es cupon ni estado de uso.
- [ ] Agregar tests del contrato del codigo.

## T005 - Implementar Encoder Decoder Del Codigo Academico

- [ ] Crear paquete `src/admilab/public_codes/`.
- [ ] Definir modelos internos de seleccion publica.
- [ ] Implementar `encode_public_selection`.
- [ ] Implementar `decode_public_code`.
- [ ] Validar checksum.
- [ ] Validar version soportada.
- [ ] Validar version de taxonomia/perfiles.
- [ ] Rechazar campos exactos de preguntas.
- [ ] Normalizar selecciones equivalentes.
- [ ] Agregar tests de roundtrip.
- [ ] Agregar tests de checksum invalido.
- [ ] Agregar tests de codigo mal formado.

## T006 - Exponer Preview De Codigo

- [ ] Implementar builder de resumen legible desde codigo.
- [ ] Mostrar universidad y tipo de examen.
- [ ] Mostrar cursos y cuotas.
- [ ] Mostrar rangos o todos los temas por curso.
- [ ] Mostrar lista explicita cuando exista.
- [ ] Mostrar total esperado de preguntas.
- [ ] Mostrar disponibilidad agregada o `can_generate` cuando haya banco
  configurado.
- [ ] Reportar warnings si hay version incompatible.
- [ ] Exponer `POST /api/codes/encode`.
- [ ] Exponer `GET /api/codes/{code}/preview`.
- [ ] Agregar tests HTTP de encode y preview.

## T007 - Crear Modelo SQLite De Usuarios Y Creditos

- [ ] Crear paquete `src/admilab/credits/`.
- [ ] Definir ruta por defecto `data/public/admilab_public.sqlite`.
- [ ] Crear inicializador de schema.
- [ ] Crear tabla `public_users`.
- [ ] Crear tabla `credit_ledger`.
- [ ] Crear indices necesarios.
- [ ] Asegurar inicializacion idempotente.
- [ ] Agregar tests de schema en DB temporal.

## T008 - Implementar Grant Inicial De 7 Creditos

- [ ] Implementar `create_or_get_user`.
- [ ] Soportar `provider` y `provider_user_id` para futuro Telegram.
- [ ] Aplicar grant inicial de 7 creditos solo a usuarios nuevos.
- [ ] Registrar grant en `credit_ledger`.
- [ ] Evitar grants duplicados.
- [ ] Exponer `POST /api/users`.
- [ ] Exponer `GET /api/users/{user_id}/credits`.
- [ ] Agregar tests de usuario nuevo.
- [ ] Agregar tests de usuario existente sin doble grant.

## T009 - Implementar Consumo De Credito

- [ ] Implementar calculo de saldo.
- [ ] Implementar reserva atomica de 1 credito.
- [ ] Implementar finalizacion de reserva tras generacion exitosa.
- [ ] Implementar reversion o compensacion de reserva ante fallo de generacion.
- [ ] Rechazar saldo insuficiente.
- [ ] Evitar saldo negativo.
- [ ] Registrar reserva, consumo final o compensacion en `credit_ledger`.
- [ ] Vincular consumo con `generation_id` cuando exista.
- [ ] Agregar tests de consumo exitoso.
- [ ] Agregar tests de saldo insuficiente.
- [ ] Agregar tests de idempotencia o proteccion ante doble consumo accidental.

## T010 - Implementar Generacion Desde Codigo

- [ ] Crear paquete `src/admilab/public_generations/`.
- [ ] Decodificar codigo academico.
- [ ] Convertir seleccion decodificada a request dinamico.
- [ ] Reutilizar validacion de request dinamico.
- [ ] Calcular disponibilidad antes de generar.
- [ ] Validar saldo del usuario y reservar 1 credito.
- [ ] Generar PDF principal y PDF de claves.
- [ ] Finalizar consumo si la generacion fue exitosa.
- [ ] Revertir o compensar reserva si la generacion falla antes de PDFs
  exitosos.
- [ ] Devolver respuesta JSON segura.
- [ ] Exponer `POST /api/generations/from-code`.
- [ ] Proteger endpoint con token de servicio MVP.
- [ ] Agregar tests de generacion con DB temporal.

## T011 - Exponer Endpoints Seguros De Archivos PDF Generados

- [ ] Registrar PDFs generados con `generation_id`.
- [ ] Resolver archivos por registro, no por path enviado por cliente.
- [ ] Exponer endpoint de PDF principal.
- [ ] Exponer endpoint de PDF de claves.
- [ ] Rechazar `generation_id` inexistente.
- [ ] Rechazar archivos fuera de directorio permitido.
- [ ] No devolver rutas internas en JSON publico.
- [ ] Agregar tests de descarga segura.

## T012 - Registrar Generacion Publica

- [ ] Crear tabla `public_generations`.
- [ ] Registrar usuario.
- [ ] Registrar codigo academico.
- [ ] Registrar seleccion decodificada.
- [ ] Registrar `generation_id`.
- [ ] Registrar estado `success` o `failed`.
- [ ] Registrar URLs relativas de PDF principal y clave.
- [ ] Registrar timestamps.
- [ ] Vincular ledger de credito cuando aplique.
- [ ] Agregar tests de registro exitoso.
- [ ] Agregar tests de registro fallido.

## T013 - Agregar Endpoint De Observaciones Feedback

- [ ] Crear tabla `public_feedback`.
- [ ] Definir contrato de feedback.
- [ ] Permitir `generation_id` opcional.
- [ ] Permitir codigo academico opcional.
- [ ] Permitir categoria opcional.
- [ ] Validar mensaje no vacio.
- [ ] Exponer `POST /api/feedback`.
- [ ] Agregar tests de feedback valido.
- [ ] Agregar tests de mensaje vacio.

## T014 - Agregar Landing Form Minimo

- [ ] Crear vista HTML/JS minima servida por FastAPI.
- [ ] Cargar catalogo desde `GET /api/catalog`.
- [ ] Permitir seleccionar universidad.
- [ ] Permitir seleccionar tipo de examen.
- [ ] Mostrar cursos y cuotas derivadas.
- [ ] Permitir `todos los temas`.
- [ ] Permitir rango desde/hasta.
- [ ] Preparar UI/contrato para `explicit_topics`.
- [ ] Llamar `POST /api/codes/encode`.
- [ ] Mostrar codigo generado.
- [ ] Mostrar resumen del preview.
- [ ] No generar PDFs desde la landing sin usuario/creditos.
- [ ] No llamar endpoints protegidos desde el navegador.
- [ ] Agregar tests basicos de render o contrato del formulario.

## T015 - Tests End To End De API

- [ ] Crear DB temporal de banco aprobado.
- [ ] Crear DB temporal publica.
- [ ] Cargar catalogo.
- [ ] Encodear seleccion UNI valida.
- [ ] Obtener preview del codigo.
- [ ] Crear usuario y grant de 7 creditos.
- [ ] Generar desde codigo.
- [ ] Verificar descuento a 6 creditos.
- [ ] Verificar PDF principal existe.
- [ ] Verificar PDF de claves existe.
- [ ] Verificar endpoints de archivos responden.
- [ ] Verificar registro de generacion.
- [ ] Verificar que no se exponen rutas internas.

## T016 - Documentacion Y Prueba Manual

- [ ] Documentar comando para instalar dependencias.
- [ ] Documentar comando para levantar API local.
- [ ] Documentar endpoints principales.
- [ ] Documentar flujo manual: catalogo, encode, preview, usuario, generacion.
- [ ] Documentar que Telegram vendra despues.
- [ ] Ejecutar tests relevantes.
- [ ] Probar Uvicorn localmente.
- [ ] Generar un PDF desde codigo con datos reales.
- [ ] Descargar PDF principal desde endpoint seguro.
- [ ] Descargar PDF de claves desde endpoint seguro.
- [ ] Revisar que worktree no tenga cambios no relacionados.
