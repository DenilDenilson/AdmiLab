"""Approved question-bank package."""

from .bank_validator import (
    IMPORTABLE_REVIEW_STATUS,
    RESTRICTED_LICENSE_STATUS,
    SKIPPED_REVIEW_STATUSES,
    validate_reviewed_candidate_for_bank,
)
from .image_store import (
    APPROVED_IMAGES_DIRNAME,
    BankImageStoreResult,
    store_approved_candidate_image,
)
from .models import (
    BANK_QUESTION_RESULT_STATUSES,
    BANK_STATUSES,
    BankImportReport,
    BankImportSummary,
    BankMessage,
    BankMessageSeverity,
    BankQuestion,
    BankQuestionFilters,
    BankQuestionResult,
    BankQuestionResultStatus,
    BankStatus,
)
from .queries import (
    count_bank_questions,
    get_bank_filter_options,
    list_bank_questions,
)
from .reviewed_loader import (
    REVIEWED_CANDIDATES_FILENAME,
    ReviewedImportLoadResult,
    list_reviewed_imports,
    load_reviewed_candidates_for_bank,
)
from .repository import (
    DEFAULT_BANK_DB_PATH,
    QUESTION_BANK_SCHEMA_VERSION,
    QuestionBankSchemaResult,
    initialize_question_bank,
)

__all__ = [
    "APPROVED_IMAGES_DIRNAME",
    "BANK_QUESTION_RESULT_STATUSES",
    "BANK_STATUSES",
    "DEFAULT_BANK_DB_PATH",
    "IMPORTABLE_REVIEW_STATUS",
    "QUESTION_BANK_SCHEMA_VERSION",
    "REVIEWED_CANDIDATES_FILENAME",
    "RESTRICTED_LICENSE_STATUS",
    "SKIPPED_REVIEW_STATUSES",
    "BankImportReport",
    "BankImportSummary",
    "BankImageStoreResult",
    "BankMessage",
    "BankMessageSeverity",
    "BankQuestion",
    "BankQuestionFilters",
    "BankQuestionResult",
    "BankQuestionResultStatus",
    "BankStatus",
    "QuestionBankSchemaResult",
    "ReviewedImportLoadResult",
    "count_bank_questions",
    "get_bank_filter_options",
    "initialize_question_bank",
    "list_bank_questions",
    "list_reviewed_imports",
    "load_reviewed_candidates_for_bank",
    "store_approved_candidate_image",
    "sync_reviewed_import_to_bank",
    "validate_reviewed_candidate_for_bank",
]


def __getattr__(name):
    if name == "sync_reviewed_import_to_bank":
        from .bank_importer import sync_reviewed_import_to_bank

        return sync_reviewed_import_to_bank
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
