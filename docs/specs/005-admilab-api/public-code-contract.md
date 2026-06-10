# Public Academic Code Contract

## Versions

The initial academic code contract is `v1`. It is still supported for decoding.

The default emitted contract is now `v2`, a compact format designed for landing
page and Telegram usage.

The visible code format is:

```txt
AD-<payload>-<checksum>
AD2-<payload>-<checksum>
```

`AD` identifies AdmiLab public academic codes. The logical version lives inside
the decoded payload as `version: "v1"` so future visible prefixes can remain
short.

`AD2` identifies compact AdmiLab public academic codes. The visible body is
human-readable and the decoded payload uses `version: "v2"`.

## Alphabet

Codes use uppercase letters, digits `2-9`, and hyphen separators. The payload
alphabet avoids visually confusing characters when practical:

```txt
ABCDEFGHJKMNOPQRSTUVWXYZ23456789
```

The code should not require lowercase input. Decoding may normalize lowercase to
uppercase, but emitted codes must be uppercase.

## Payload

Both payloads represent only academic selection data:

- `version`
- `university`
- `exam_type`
- `taxonomy_version`
- `profiles_version`
- `course_selections`

Each course selection contains:

- `course`
- `mode`
- `from_topic` and `to_topic` for `topic_range`
- `topics` for `explicit_topics`

Supported modes:

- `all_topics`
- `topic_range`
- `explicit_topics`

The payload must be canonicalized before encoding so equivalent selections
produce stable codes.

## Compact V2

`v2` stores short readable codes and catalog indexes instead of long JSON keys
and IDs. It depends on the public catalog derived from:

```txt
taxonomy/uni.yaml
taxonomy/exam_profiles.yaml
```

Example:

```txt
AD2-UC-V01.01-FR03.08-QE03.04.05.06-FM9V
```

Conceptually, the compact body stores:

- university and exam readable codes, such as `UC` for UNI Ciencias;
- taxonomy and profiles versions, such as `V01.01`;
- course readable codes, such as `F` for Fisica and `Q` for Quimica;
- selection mode per course;
- topic indexes for ranges;
- visible topic indexes for explicit topic selections.

Mode encoding:

```txt
* -> all topics
R -> topic range
E -> explicit topics
```

For `explicit_topics`, each selected topic position in the catalog is listed as
a visible number:

```txt
QE03.04.05.06
```

Because v2 depends on catalog order, decoders need taxonomy/profile context.
Version mismatch warnings are expected if the code was created with older
taxonomy or profile versions.

## Checksum

The checksum is a short 4-character digest derived from the canonical payload.
It is not a security feature; it catches copy/paste and typing mistakes.

## Non-Goals

The academic code is not:

- a coupon;
- a permission token;
- a credit balance;
- a usage state;
- a user identifier;
- a generation identifier;
- a list of exact bank question IDs.

Validation and credit consumption happen outside the code.
