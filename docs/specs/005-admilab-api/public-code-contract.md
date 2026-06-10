# Public Academic Code Contract

## Version

The initial academic code contract is `v1`.

The visible code format is:

```txt
AD-<payload>-<checksum>
```

`AD` identifies AdmiLab public academic codes. The logical version lives inside
the decoded payload as `version: "v1"` so future visible prefixes can remain
short.

## Alphabet

Codes use uppercase letters, digits `2-9`, and hyphen separators. The payload
alphabet avoids visually confusing characters when practical:

```txt
ABCDEFGHJKMNOPQRSTUVWXYZ23456789
```

The code should not require lowercase input. Decoding may normalize lowercase to
uppercase, but emitted codes must be uppercase.

## Payload

The payload represents only academic selection data:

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
