from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
from typing import Any

from admilab.public_catalog import build_public_catalog

from .contract import (
    ACADEMIC_CODE_FORBIDDEN_FIELDS,
    CODE_ALPHABET,
    CODE_CHECKSUM_LENGTH,
    COMPACT_CODE_PREFIX,
    COMPACT_CODE_VERSION,
    CODE_PREFIX,
    CODE_SEPARATOR,
    CODE_VERSION,
    PUBLIC_CODE_PAYLOAD_FIELDS,
    SUPPORTED_SELECTION_MODES,
)


_RFC4648_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
_ENCODE_TRANSLATION = str.maketrans(_RFC4648_ALPHABET, CODE_ALPHABET)
_DECODE_TRANSLATION = str.maketrans(CODE_ALPHABET, _RFC4648_ALPHABET)
_COMPACT_MODE_CODES = {
    "all_topics": "*",
    "topic_range": "R",
    "explicit_topics": "E",
}
_COMPACT_MODES_BY_CODE = {value: key for key, value in _COMPACT_MODE_CODES.items()}
_PREFERRED_COMPACT_CODES = {
    "university": {
        "uni": "U",
        "callao": "C",
    },
    "exam": {
        "aptitud_academica": "A",
        "matematica": "M",
        "ciencias": "C",
    },
    "course": {
        "razonamiento_matematico": "RM",
        "razonamiento_verbal": "RV",
        "humanidades": "H",
        "aritmetica": "R",
        "algebra": "A",
        "geometria": "G",
        "trigonometria": "T",
        "fisica": "F",
        "quimica": "Q",
    },
}


class PublicCodeError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def to_dict(self) -> dict[str, str]:
        return {
            "code": self.code,
            "message": self.message,
        }


def encode_public_selection(selection: dict[str, Any]) -> str:
    payload = _normalize_payload(
        selection,
        default_version=CODE_VERSION,
        supported_versions=(CODE_VERSION,),
    )
    canonical = _canonical_json(payload)
    encoded_payload = _encode_text(canonical)
    checksum = _checksum(encoded_payload)
    return CODE_SEPARATOR.join((CODE_PREFIX, encoded_payload, checksum))


def encode_compact_public_selection(
    selection: dict[str, Any],
    *,
    taxonomy_path: str | Path,
    profiles_path: str | Path,
) -> str:
    payload = _normalize_payload(
        selection,
        default_version=COMPACT_CODE_VERSION,
        supported_versions=(COMPACT_CODE_VERSION,),
    )
    context = _compact_context(taxonomy_path, profiles_path)
    body = _compact_payload(payload, context)
    checksum = _checksum(body)
    return CODE_SEPARATOR.join((COMPACT_CODE_PREFIX, body, checksum))


def decode_public_code(
    code: str,
    *,
    taxonomy_path: str | Path | None = None,
    profiles_path: str | Path | None = None,
) -> dict[str, Any]:
    normalized_code = _normalize_code_text(code)
    if normalized_code.startswith(f"{COMPACT_CODE_PREFIX}{CODE_SEPARATOR}"):
        return _decode_compact_code(
            normalized_code,
            taxonomy_path=taxonomy_path,
            profiles_path=profiles_path,
        )

    parts = normalized_code.split(CODE_SEPARATOR)
    if len(parts) != 3 or parts[0] != CODE_PREFIX:
        raise PublicCodeError(
            "code_malformed",
            (
                f"public code must use {CODE_PREFIX}-<payload>-<checksum> "
                f"or {COMPACT_CODE_PREFIX}-<payload>-<checksum>"
            ),
        )

    encoded_payload = parts[1]
    checksum = parts[2]
    _validate_code_chunk(encoded_payload, "payload")
    _validate_code_chunk(checksum, "checksum")
    if len(checksum) != CODE_CHECKSUM_LENGTH:
        raise PublicCodeError(
            "checksum_invalid",
            f"checksum must have {CODE_CHECKSUM_LENGTH} characters",
        )
    if checksum != _checksum(encoded_payload):
        raise PublicCodeError("checksum_mismatch", "public code checksum mismatch")

    payload = _decode_payload(encoded_payload)
    return _normalize_payload(
        payload,
        default_version=CODE_VERSION,
        supported_versions=(CODE_VERSION,),
    )


def _normalize_payload(
    selection: Any,
    *,
    default_version: str,
    supported_versions: tuple[str, ...],
) -> dict[str, Any]:
    if not isinstance(selection, dict):
        raise PublicCodeError(
            "selection_invalid",
            "public academic selection must be a mapping",
    )
    _reject_forbidden_fields(selection)

    version = _text(selection.get("version")) or default_version
    if version not in supported_versions:
        raise PublicCodeError(
            "version_unsupported",
            f"public code version {version!r} is not supported",
        )

    payload = {
        "version": version,
        "university": _required_text(selection.get("university"), "university"),
        "exam_type": _required_text(selection.get("exam_type"), "exam_type"),
        "taxonomy_version": _required_version(
            selection.get("taxonomy_version"),
            "taxonomy_version",
        ),
        "profiles_version": _required_version(
            selection.get("profiles_version"),
            "profiles_version",
        ),
        "course_selections": _normalize_course_selections(
            selection.get("course_selections")
        ),
    }

    unexpected_fields = set(selection).difference(PUBLIC_CODE_PAYLOAD_FIELDS)
    if unexpected_fields:
        raise PublicCodeError(
            "selection_field_unsupported",
            f"unsupported public code field: {sorted(unexpected_fields)[0]}",
        )
    return payload


def _decode_compact_code(
    normalized_code: str,
    *,
    taxonomy_path: str | Path | None,
    profiles_path: str | Path | None,
) -> dict[str, Any]:
    parts = normalized_code.split(CODE_SEPARATOR)
    if len(parts) < 3 or parts[0] != COMPACT_CODE_PREFIX:
        raise PublicCodeError(
            "code_malformed",
            f"compact public code must use {COMPACT_CODE_PREFIX}-<body>-<checksum>",
        )
    if taxonomy_path is None or profiles_path is None:
        raise PublicCodeError(
            "code_context_required",
            "compact public codes require taxonomy and profile context",
        )

    checksum = parts[-1]
    body = CODE_SEPARATOR.join(parts[1:-1])
    _validate_code_chunk(checksum, "checksum")
    if len(checksum) != CODE_CHECKSUM_LENGTH:
        raise PublicCodeError(
            "checksum_invalid",
            f"checksum must have {CODE_CHECKSUM_LENGTH} characters",
        )
    if checksum != _checksum(body):
        raise PublicCodeError("checksum_mismatch", "public code checksum mismatch")

    context = _compact_context(taxonomy_path, profiles_path)
    return _decode_compact_payload(body, context)


def _compact_payload(payload: dict[str, Any], context: dict[str, Any]) -> str:
    universities = context["universities"]
    university_index = _entry_index(universities, payload["university"], "university")
    university = universities[university_index]
    exams = _list(university.get("exams"))
    exam_index = _entry_index(exams, payload["exam_type"], "exam")
    exam = exams[exam_index]
    courses = _list(exam.get("courses"))

    header = (
        _entry_code(universities, university_index, "university")
        + _entry_code(exams, exam_index, "exam")
    )
    course_segments = []
    for selection in payload["course_selections"]:
        course_index = _entry_index(courses, selection["course"], "course")
        course = courses[course_index]
        mode = selection["mode"]
        mode_code = _COMPACT_MODE_CODES[mode]
        data = _compact_selection_data(selection, course)
        course_segments.append(
            f"{_entry_code(courses, course_index, 'course')}{mode_code}{data}"
        )

    version_segment = (
        f"V{_topic_number(payload['taxonomy_version'] - 1)}."
        f"{_topic_number(payload['profiles_version'] - 1)}"
    )
    return CODE_SEPARATOR.join((header, version_segment, *course_segments))


def _compact_selection_data(selection: dict[str, Any], course: dict[str, Any]) -> str:
    mode = selection["mode"]
    topics = _list(course.get("topics"))
    if mode == "all_topics":
        return ""
    if mode == "topic_range":
        from_index = _entry_index(topics, selection["from_topic"], "from_topic")
        to_index = _entry_index(topics, selection["to_topic"], "to_topic")
        return f"{_topic_number(from_index)}.{_topic_number(to_index)}"
    if mode == "explicit_topics":
        selected_indexes = [
            _entry_index(topics, topic, "topic")
            for topic in selection["topics"]
        ]
        return ".".join(_topic_number(index) for index in sorted(selected_indexes))
    raise PublicCodeError("selection_mode_unsupported", f"unsupported mode {mode!r}")


def _decode_compact_payload(
    body: str,
    context: dict[str, Any],
) -> dict[str, Any]:
    parts = body.split(CODE_SEPARATOR)
    if len(parts) < 3:
        raise PublicCodeError("payload_invalid", "compact public code payload is invalid")

    universities = context["universities"]
    university, exam = _decode_compact_header(parts[0], universities)
    versions = _decode_compact_versions(parts[1])
    payload = {
        "version": COMPACT_CODE_VERSION,
        "university": university["id"],
        "exam_type": exam["id"],
        "taxonomy_version": versions["taxonomy_version"],
        "profiles_version": versions["profiles_version"],
        "course_selections": _decode_compact_course_selections(parts[2:], exam),
    }
    return _normalize_payload(
        payload,
        default_version=COMPACT_CODE_VERSION,
        supported_versions=(COMPACT_CODE_VERSION,),
    )


def _decode_compact_versions(segment: str) -> dict[str, int]:
    if not segment.startswith("V"):
        raise PublicCodeError(
            "version_required",
            "compact code must include taxonomy and profile versions",
        )
    values = segment[1:].split(".", 1)
    if len(values) != 2:
        raise PublicCodeError("version_invalid", "compact version segment is invalid")
    return {
        "taxonomy_version": _topic_index(values[0], "taxonomy_version") + 1,
        "profiles_version": _topic_index(values[1], "profiles_version") + 1,
    }


def _decode_compact_header(
    header: str,
    universities: list[Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    university_codes = _compact_code_map(universities, "university")
    for university_code, university in _entries_by_code_length(university_codes):
        if not header.startswith(university_code):
            continue
        exam_code = header[len(university_code):]
        if not exam_code:
            raise PublicCodeError("exam_required", "compact code exam is required")
        exams = _list(university.get("exams"))
        exam = _entry_by_code(exams, exam_code, "exam")
        return university, exam
    raise PublicCodeError(
        "university_unknown",
        f"compact university code in {header!r} is not supported",
    )


def _decode_compact_course_selections(
    course_segments: list[str],
    exam: dict[str, Any],
) -> list[dict[str, Any]]:
    if not course_segments:
        raise PublicCodeError(
            "course_selections_required",
            "compact code must include course selections",
        )

    courses = _list(exam.get("courses"))
    selections: list[dict[str, Any]] = []
    course_codes = _compact_code_map(courses, "course")
    for segment in course_segments:
        course, mode_code, data = _decode_compact_course_segment(segment, course_codes)
        mode = _COMPACT_MODES_BY_CODE[mode_code]
        selection = {
            "course": course["id"],
            "mode": mode,
        }
        selection.update(_decode_compact_selection_data(mode, data, course))
        selections.append(selection)
    return selections


def _decode_compact_course_segment(
    segment: str,
    course_codes: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], str, str]:
    for course_code, course in _entries_by_code_length(course_codes):
        if not segment.startswith(course_code):
            continue
        rest = segment[len(course_code):]
        if not rest:
            raise PublicCodeError(
                "selection_mode_required",
                f"compact selection mode is required for course {course['id']}",
            )
        mode_code = rest[0]
        if mode_code not in _COMPACT_MODES_BY_CODE:
            raise PublicCodeError(
                "selection_mode_unsupported",
                f"compact selection mode {mode_code!r} is not supported",
            )
        return course, mode_code, rest[1:]
    raise PublicCodeError(
        "course_unknown",
        f"compact course code in {segment!r} does not exist under exam",
    )


def _decode_compact_selection_data(
    mode: str,
    data: str,
    course: dict[str, Any],
) -> dict[str, Any]:
    topics = _list(course.get("topics"))
    if mode == "all_topics":
        if data:
            raise PublicCodeError("payload_invalid", "all_topics must not include data")
        return {}
    if mode == "topic_range":
        range_parts = data.split(".", 1)
        if len(range_parts) != 2:
            raise PublicCodeError("payload_invalid", "topic_range data is invalid")
        return {
            "from_topic": _topic_by_number(topics, range_parts[0], "from_topic")["id"],
            "to_topic": _topic_by_number(topics, range_parts[1], "to_topic")["id"],
        }
    if mode == "explicit_topics":
        topic_numbers = [part for part in data.split(".") if part]
        if not topic_numbers:
            raise PublicCodeError("topics_required", "explicit_topics requires topics")
        selected_topics = [
            _topic_by_number(topics, value, "topic")["id"]
            for value in topic_numbers
        ]
        return {"topics": selected_topics}
    raise PublicCodeError("selection_mode_unsupported", f"unsupported mode {mode!r}")


def _compact_context(
    taxonomy_path: str | Path,
    profiles_path: str | Path,
) -> dict[str, Any]:
    catalog = build_public_catalog(
        taxonomy_path=taxonomy_path,
        profiles_path=profiles_path,
    )
    return {
        "universities": _list(catalog.get("universities")),
    }


def _normalize_course_selections(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list) or not value:
        raise PublicCodeError(
            "course_selections_required",
            "course_selections must be a non-empty list",
        )

    by_course: dict[str, dict[str, Any]] = {}
    for index, entry in enumerate(value):
        if not isinstance(entry, dict):
            raise PublicCodeError(
                "course_selection_invalid",
                f"course selection at index {index} must be a mapping",
            )
        course = _required_text(entry.get("course"), f"course_selections[{index}].course")
        mode = _required_text(entry.get("mode"), f"course_selections[{index}].mode")
        if mode not in SUPPORTED_SELECTION_MODES:
            raise PublicCodeError(
                "selection_mode_unsupported",
                f"selection mode {mode!r} is not supported",
            )
        normalized = {"course": course, "mode": mode}
        if mode == "topic_range":
            normalized["from_topic"] = _required_text(
                entry.get("from_topic"),
                f"course_selections[{index}].from_topic",
            )
            normalized["to_topic"] = _required_text(
                entry.get("to_topic"),
                f"course_selections[{index}].to_topic",
            )
        elif mode == "explicit_topics":
            normalized["topics"] = _normalize_topic_list(
                entry.get("topics"),
                f"course_selections[{index}].topics",
            )
        _reject_unsupported_course_fields(entry, normalized)
        by_course[course] = normalized

    return [by_course[course] for course in sorted(by_course)]


def _reject_unsupported_course_fields(
    entry: dict[str, Any],
    normalized: dict[str, Any],
) -> None:
    allowed = set(normalized)
    extra = set(entry).difference(allowed)
    if extra:
        raise PublicCodeError(
            "course_selection_field_unsupported",
            f"unsupported course selection field: {sorted(extra)[0]}",
        )


def _normalize_topic_list(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or not value:
        raise PublicCodeError("topics_required", f"{field} must be a non-empty list")
    topics = sorted(
        {
            topic
            for item in value
            if (topic := _text(item)) is not None
        }
    )
    if not topics:
        raise PublicCodeError("topics_required", f"{field} must include topic ids")
    return topics


def _entry_code(entries: list[Any], index: int, field: str) -> str:
    entry = entries[index]
    if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
        raise PublicCodeError(
            f"{field}_invalid",
            f"{field} entry at index {index} is invalid",
        )
    code_map = _compact_code_map(entries, field)
    for code, mapped_entry in code_map.items():
        if mapped_entry is entry:
            return code
    raise PublicCodeError(
        f"{field}_invalid",
        f"{field} {entry['id']!r} cannot be represented in compact code",
    )


def _entry_by_code(entries: list[Any], code: str, field: str) -> dict[str, Any]:
    entry = _compact_code_map(entries, field).get(code)
    if entry is None:
        raise PublicCodeError(
            f"{field}_unknown",
            f"compact {field} code {code!r} does not exist in current catalog",
        )
    return entry


def _compact_code_map(entries: list[Any], field: str) -> dict[str, dict[str, Any]]:
    code_map: dict[str, dict[str, Any]] = {}
    used: set[str] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
            continue
        for candidate in _code_candidates(entry["id"], field, index):
            if candidate in used:
                continue
            used.add(candidate)
            code_map[candidate] = entry
            break
        else:
            raise PublicCodeError(
                f"{field}_invalid",
                f"{field} {entry['id']!r} cannot get a unique compact code",
            )
    return code_map


def _entries_by_code_length(
    code_map: dict[str, dict[str, Any]],
) -> list[tuple[str, dict[str, Any]]]:
    return sorted(code_map.items(), key=lambda item: len(item[0]), reverse=True)


def _code_candidates(entry_id: str, field: str, index: int) -> list[str]:
    preferred = _PREFERRED_COMPACT_CODES.get(field, {}).get(entry_id)
    candidates: list[str] = []
    if preferred is not None:
        candidates.append(preferred)

    words = [
        "".join(character for character in word.upper() if character.isalnum())
        for word in entry_id.replace("-", "_").split("_")
        if word
    ]
    initials = "".join(word[0] for word in words if word)
    if initials:
        candidates.append(initials)
    collapsed = "".join(words)
    for width in range(1, min(4, len(collapsed)) + 1):
        candidates.append(collapsed[:width])
    candidates.append(f"X{index + 1}")

    unique: list[str] = []
    for candidate in candidates:
        if candidate and candidate not in unique:
            unique.append(candidate)
    return unique


def _topic_number(index: int) -> str:
    if index < 0:
        raise PublicCodeError("topic_invalid", "topic index must be non-negative")
    return f"{index + 1:02d}"


def _topic_by_number(entries: list[Any], value: str, field: str) -> dict[str, Any]:
    index = _topic_index(value, field)
    if index < 0 or index >= len(entries):
        raise PublicCodeError(
            "topic_unknown",
            f"{field} index {index + 1} does not exist in current catalog",
        )
    entry = entries[index]
    if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
        raise PublicCodeError(
            "topic_invalid",
            f"{field} entry at index {index + 1} is invalid",
        )
    return entry


def _topic_index(value: str, field: str) -> int:
    if not value.isdigit():
        raise PublicCodeError(
            f"{field}_invalid",
            f"{field} must be a numeric topic index",
        )
    number = int(value)
    if number <= 0:
        raise PublicCodeError(
            f"{field}_invalid",
            f"{field} must be a positive topic index",
        )
    return number - 1


def _entry_index(entries: list[Any], expected_id: str, field: str) -> int:
    for index, entry in enumerate(entries):
        if isinstance(entry, dict) and entry.get("id") == expected_id:
            return index
    raise PublicCodeError(
        f"{field}_unknown",
        f"{field} {expected_id!r} does not exist in current catalog",
    )


def _list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    return []


def _reject_forbidden_fields(value: Any, *, path: str = "selection") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            key_text = str(key)
            if key_text in ACADEMIC_CODE_FORBIDDEN_FIELDS:
                raise PublicCodeError(
                    "forbidden_field",
                    f"{path}.{key_text} is not allowed in public academic codes",
                )
            _reject_forbidden_fields(child, path=f"{path}.{key_text}")
        return
    if isinstance(value, list):
        for index, child in enumerate(value):
            _reject_forbidden_fields(child, path=f"{path}[{index}]")


def _decode_payload(encoded_payload: str) -> dict[str, Any]:
    try:
        decoded_text = _decode_text(encoded_payload)
        payload = json.loads(decoded_text)
    except (ValueError, json.JSONDecodeError) as exc:
        raise PublicCodeError(
            "payload_invalid",
            "public code payload could not be decoded",
        ) from exc
    if not isinstance(payload, dict):
        raise PublicCodeError("payload_invalid", "public code payload must be a mapping")
    return payload


def _canonical_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=True, separators=(",", ":"), sort_keys=True)


def _encode_text(text: str) -> str:
    base32 = base64.b32encode(text.encode("utf-8")).decode("ascii").rstrip("=")
    return base32.translate(_ENCODE_TRANSLATION)


def _decode_text(encoded_text: str) -> str:
    base32 = encoded_text.translate(_DECODE_TRANSLATION)
    padding = "=" * ((8 - len(base32) % 8) % 8)
    return base64.b32decode(base32 + padding).decode("utf-8")


def _checksum(encoded_payload: str) -> str:
    digest = hashlib.blake2s(encoded_payload.encode("ascii"), digest_size=4).digest()
    number = int.from_bytes(digest, "big")
    chars: list[str] = []
    for _ in range(CODE_CHECKSUM_LENGTH):
        number, index = divmod(number, len(CODE_ALPHABET))
        chars.append(CODE_ALPHABET[index])
    return "".join(chars)


def _normalize_code_text(code: str) -> str:
    if not isinstance(code, str) or not code.strip():
        raise PublicCodeError("code_required", "public code is required")
    return code.strip().upper()


def _validate_code_chunk(value: str, field: str) -> None:
    if not value:
        raise PublicCodeError(f"{field}_required", f"{field} is required")
    invalid_chars = sorted(set(value).difference(CODE_ALPHABET))
    if invalid_chars:
        raise PublicCodeError(
            f"{field}_invalid",
            f"{field} contains unsupported characters: {''.join(invalid_chars)}",
        )


def _required_text(value: Any, field: str) -> str:
    text = _text(value)
    if text is None:
        raise PublicCodeError(f"{field}_required", f"{field} is required")
    return text


def _required_version(value: Any, field: str) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    raise PublicCodeError(f"{field}_required", f"{field} must be a positive integer")


def _text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text or None


__all__ = [
    "PublicCodeError",
    "decode_public_code",
    "encode_compact_public_selection",
    "encode_public_selection",
]
