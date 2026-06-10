# 006b-compact-public-codes - Plan

## Enfoque

Agregar un segundo contrato de codigo sin eliminar el primero.

```txt
v1: AD-<json-base32>-<checksum>
v2: AD2-<compact-base32>-<checksum>
```

El payload v2 no guarda nombres largos. Guarda indices basados en el catalogo
publico derivado de:

```txt
taxonomy/uni.yaml
taxonomy/exam_profiles.yaml
```

## Payload V2 Conceptual

Antes de codificar en Base32, v2 puede usar una representacion interna compacta:

```txt
C2|<university_index>|<exam_index>|<taxonomy_version>|<profiles_version>|<courses>
```

Cada curso:

```txt
<course_index>:A:
<course_index>:R:<from_topic_index>,<to_topic_index>
<course_index>:E:<topic_bitset>
```

Modos:

- `A`: todos los temas.
- `R`: rango de temas.
- `E`: temas especificos.

Para `explicit_topics`, el bitset marca indices de topics:

```txt
topics 0, 1, 6 -> bitset 1000011
```

## Cambios Tecnicos

- Mantener `encode_public_selection` como encoder v1 autocontenido.
- Agregar `encode_compact_public_selection` para v2 con contexto de catalogo.
- Actualizar `encode_public_selection_request` para emitir v2 por defecto.
- Actualizar `decode_public_code` para aceptar v1 y v2.
- Hacer que preview y generacion pasen `taxonomy_path` y `profiles_path` al
  decoder cuando decodifiquen codigos publicos.
- Documentar que v2 depende de versiones de taxonomia/perfiles.

## Riesgos

- Si cambia el orden de cursos o topics en el catalogo, un codigo v2 viejo podria
  apuntar a otra seleccion. Por eso v2 conserva `taxonomy_version` y
  `profiles_version` para advertir incompatibilidades.
- v2 no debe ocultar una seleccion exacta de preguntas del banco; solo indices de
  catalogo academico.
- La API debe seguir aceptando v1 para no romper codigos ya generados.

## Validacion

- Tests unitarios del codec v2.
- Tests de API encode/preview.
- Tests de generacion desde codigo v2.
- Tests de compatibilidad v1.
- Tests de longitud comparando v1 vs v2.
