# 006b-compact-public-codes - Plan

## Enfoque

Agregar un segundo contrato de codigo sin eliminar el primero.

```txt
v1: AD-<json-base32>-<checksum>
v2: AD2-<human-readable-selection>-<checksum>
```

El payload v2 no guarda nombres largos ni se empaqueta como cadena opaca. Usa
abreviaturas e indices visibles basados en el catalogo publico derivado de:

```txt
taxonomy/uni.yaml
taxonomy/exam_profiles.yaml
```

## Formato V2

Ejemplo:

```txt
AD2-UC-V01.01-FR03.08-QE03.04.05.06-FM9V
```

Lectura:

```txt
AD2       version del contrato visible
UC        UNI + Ciencias
V01.01    taxonomy_version=1 y profiles_version=1
FR03.08   Fisica, rango del tema 3 al tema 8
QE03...   Quimica, temas especificos 3, 4, 5 y 6
FM9V      checksum
```

Modos:

- `*`: todos los temas.
- `R`: rango de temas.
- `E`: temas especificos.

Para `explicit_topics`, se listan indices visibles de topics:

```txt
QE03.04.05.06
```

## Cambios Tecnicos

- Mantener `encode_public_selection` como encoder v1 autocontenido.
- Agregar `encode_compact_public_selection` para v2 con contexto de catalogo.
- Actualizar `encode_public_selection_request` para emitir v2 por defecto.
- Actualizar `decode_public_code` para aceptar v1 y v2.
- Hacer que preview y generacion pasen `taxonomy_path` y `profiles_path` al
  decoder cuando decodifiquen codigos publicos.
- Documentar que v2 depende de versiones de taxonomia/perfiles.
- Validar semanticamente codigos manuales con checksum valido:
  - universidad inexistente;
  - examen inexistente;
  - curso inexistente;
  - tema fuera de rango.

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
