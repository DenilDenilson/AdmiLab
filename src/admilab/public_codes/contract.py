from __future__ import annotations

from typing import Any


CODE_VERSION = "v1"
CODE_PREFIX = "AD"
CODE_SEPARATOR = "-"
CODE_ALPHABET = "ABCDEFGHJKMNOPQRSTUVWXYZ23456789"
CODE_CHECKSUM_LENGTH = 4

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
        "prefix": CODE_PREFIX,
        "separator": CODE_SEPARATOR,
        "alphabet": CODE_ALPHABET,
        "checksum_length": CODE_CHECKSUM_LENGTH,
        "payload_fields": sorted(PUBLIC_CODE_PAYLOAD_FIELDS),
        "selection_modes": sorted(SUPPORTED_SELECTION_MODES),
        "forbidden_fields": sorted(ACADEMIC_CODE_FORBIDDEN_FIELDS),
    }
