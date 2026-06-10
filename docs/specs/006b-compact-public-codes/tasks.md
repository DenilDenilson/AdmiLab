# 006b-compact-public-codes - Tasks

## T001 - Especificar Contrato Compacto

- [ ] Crear spec, plan y tasks.
- [ ] Documentar `AD2-<seleccion-legible>-<checksum>`.
- [ ] Documentar abreviaturas de universidad, examen y curso.
- [ ] Documentar indices visibles de catalogo para rangos y temas especificos.
- [ ] Documentar compatibilidad con v1.

## T002 - Tests Del Codec V2

- [ ] Cubrir roundtrip v2.
- [ ] Cubrir checksum v2 alterado.
- [ ] Cubrir que v1 todavia decodifica.
- [ ] Cubrir que v2 es mas corto que v1.
- [ ] Cubrir `explicit_topics` con indices visibles.
- [ ] Cubrir codigos manuales invalidos con checksum valido.
- [ ] Cubrir campos prohibidos.

## T003 - Implementar Codec V2

- [ ] Agregar prefijo `AD2`.
- [ ] Agregar encoder compacto con contexto de taxonomia/perfiles.
- [ ] Agregar decoder v2 con contexto.
- [ ] Mantener encoder v1.
- [ ] Mantener decoder v1.
- [ ] Usar formato legible para `explicit_topics`.

## T004 - Integrar API Preview Y Generacion

- [ ] Hacer que `POST /api/codes/encode` emita v2.
- [ ] Hacer que preview decodifique v1 y v2.
- [ ] Hacer que generacion publica decodifique v1 y v2.
- [ ] Confirmar que la landing recibe codigos cortos sin cambios extra.

## T005 - Documentacion Y Verificacion

- [ ] Documentar el contrato v2.
- [ ] Actualizar documentacion de API.
- [ ] Ejecutar tests relevantes.
- [ ] Comparar longitud v1 vs v2 con ejemplos reales.
