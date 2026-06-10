from __future__ import annotations

import base64
import hashlib
import json
from typing import Any

from .contract import (
    ACADEMIC_CODE_FORBIDDEN_FIELDS,
    CODE_ALPHABET,
    CODE_CHECKSUM_LENGTH,
    CODE_PREFIX,
    CODE_SEPARATOR,
    CODE_VERSION,
    PUBLIC_CODE_PAYLOAD_FIELDS,
    SUPPORTED_SELECTION_MODES,
)


_RFC4648_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
_ENCODE_TRANSLATION = str.maketrans(_RFC4648_ALPHABET, CODE_ALPHABET)
_DECODE_TRANSLATION = str.maketrans(CODE_ALPHABET, _RFC4648_ALPHABET)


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
    payload = _normalize_payload(selection)
    canonical = _canonical_json(payload)
    encoded_payload = _encode_text(canonical)
    checksum = _checksum(encoded_payload)
    return CODE_SEPARATOR.join((CODE_PREFIX, encoded_payload, checksum))


def decode_public_code(code: str) -> dict[str, Any]:
    normalized_code = _normalize_code_text(code)
    parts = normalized_code.split(CODE_SEPARATOR)
    if len(parts) != 3 or parts[0] != CODE_PREFIX:
        raise PublicCodeError(
            "code_malformed",
            f"public code must use {CODE_PREFIX}-<payload>-<checksum>",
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
    return _normalize_payload(payload)


def _normalize_payload(selection: Any) -> dict[str, Any]:
    if not isinstance(selection, dict):
        raise PublicCodeError(
            "selection_invalid",
            "public academic selection must be a mapping",
        )
    _reject_forbidden_fields(selection)

    version = _text(selection.get("version")) or CODE_VERSION
    if version != CODE_VERSION:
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
    "encode_public_selection",
]
