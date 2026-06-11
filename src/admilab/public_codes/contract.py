from __future__ import annotations

from typing import Any


CODE_VERSION = "v1"
COMPACT_CODE_VERSION = "v2"
DEFAULT_CODE_VERSION = COMPACT_CODE_VERSION
CODE_PREFIX = "AD"
COMPACT_CODE_PREFIX = "AD2"
CODE_SEPARATOR = "-"
CODE_ALPHABET = "ABCDEFGHJKMNOPQRSTUVWXYZ23456789"
CODE_CHECKSUM_LENGTH = 4
SUPPORTED_CODE_VERSIONS = (CODE_VERSION, COMPACT_CODE_VERSION)

SUPPORTED_SELECTION_MODES = frozenset(
    ("all_topics", "topic_range", "explicit_topics")
)
PUBLIC_CODE_PAYLOAD_FIELDS = frozenset(
    (
        "version",
        "university",
        "exam_type",
        "taxonomy_version",
        "profiles_version",
        "course_selections",
    )
)
ACADEMIC_CODE_FORBIDDEN_FIELDS = frozenset(
    (
        "alias",
        "balance",
        "bank_question_id",
        "bank_question_ids",
        "credits",
        "generation_id",
        "is_used",
        "permission",
        "provider_user_id",
        "question_ids",
        "selected_questions",
        "used",
        "user_id",
    )
)


def public_code_contract() -> dict[str, Any]:
    return {
        "version": CODE_VERSION,
        "default_version": DEFAULT_CODE_VERSION,
        "supported_versions": list(SUPPORTED_CODE_VERSIONS),
        "prefix": CODE_PREFIX,
        "compact_prefix": COMPACT_CODE_PREFIX,
        "separator": CODE_SEPARATOR,
        "alphabet": CODE_ALPHABET,
        "checksum_length": CODE_CHECKSUM_LENGTH,
        "payload_fields": sorted(PUBLIC_CODE_PAYLOAD_FIELDS),
        "selection_modes": sorted(SUPPORTED_SELECTION_MODES),
        "forbidden_fields": sorted(ACADEMIC_CODE_FORBIDDEN_FIELDS),
    }
