# 006b-compact-public-codes - Spec

## Objetivo

Reducir drasticamente la longitud de los codigos academicos publicos sin perder
la capacidad de reconstruir la seleccion academica.

El codigo v1 actual es robusto, pero serializa un JSON completo y lo codifica en
Base32. Eso produce codigos demasiado largos para copiar, dictar o enviar por
Telegram.

Esta spec introduce un contrato `v2` compacto, manteniendo compatibilidad para
decodificar codigos `v1` existentes.

## Decisiones

- El formato visible v1 sigue siendo `AD-<payload>-<checksum>`.
- El formato visible v2 sera humanamente legible:
  `AD2-<universidad><examen>-V<taxonomia>.<perfiles>-<selecciones>-<checksum>`.
- La API debe emitir v2 por defecto.
- El decoder debe aceptar v1 y v2.
- v1 sigue siendo autocontenido.
- v2 usa abreviaturas legibles para universidad, examen y curso.
- v2 usa indices visibles del catalogo publico para rangos y temas especificos.
- v2 necesita contexto de taxonomia y perfiles para decodificar indices.
- Para `explicit_topics`, v2 lista indices visibles de topics seleccionados.
- El codigo sigue representando solo seleccion academica.
- El codigo no representa usuario, creditos, permiso, generacion ni uso.

## Alcance

Incluye:

- Contrato documentado de codigo v2.
- Encoder v2 compacto usado por `POST /api/codes/encode`.
- Decoder compatible con v1 y v2.
- Preview y generacion publica capaces de decodificar v2 con taxonomia/perfiles.
- Tests de roundtrip v2.
- Tests de compatibilidad v1.
- Tests de checksum v2.
- Tests de longitud para confirmar reduccion visible.
- Tests de validacion semantica para codigos escritos manualmente con
  universidad, examen, curso o tema inexistente.
- Documentacion del contrato v2.

## Fuera De Alcance

No incluye:

- Cambios en creditos.
- Cambios en Telegram.
- Persistir codigos en base de datos.
- Expiracion de codigos.
- Codigos de cupon, pago o permiso.
- Cambios en seleccion de preguntas.
- Cambios en PDF.

## Criterios De Aceptacion

- `POST /api/codes/encode` devuelve codigos que empiezan con `AD2-`.
- Los codigos v2 son significativamente mas cortos que v1 para la misma
  seleccion.
- `decode_public_code` sigue decodificando codigos v1.
- Preview y generacion desde codigo funcionan con v2.
- `explicit_topics` conserva solo los topics marcados.
- El checksum v2 detecta alteraciones del payload.
- Los campos prohibidos siguen siendo rechazados.
