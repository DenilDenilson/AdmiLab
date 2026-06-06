"""Exam PDF generation package."""

from .image_validator import (
    SelectedQuestionImageValidationResult,
    validate_selected_question_images,
)
from .manifest import (
    ExamManifestWriteResult,
    save_exam_manifest,
    write_exam_manifest,
)
from .models import (
    EXAM_GENERATION_STATUSES,
    ExamFilters,
    ExamGenerationReport,
    ExamGenerationRequest,
    ExamGenerationStatus,
    ExamManifest,
    ExamMessage,
    ExamMessageSeverity,
    SelectedQuestion,
)
from .output import (
    DEFAULT_EXAM_OUTPUT_DIR,
    EXAM_MANIFEST_FILENAME,
    EXAM_PDF_FILENAME,
    GENERATION_ID_PATTERN,
    ExamOutputPathsResult,
    generate_exam_generation_id,
    prepare_exam_output,
    prepare_exam_output_paths,
)
from .pdf_builder import (
    A4_HEIGHT,
    A4_WIDTH,
    BaseExamPdfBuildResult,
    build_base_exam_pdf,
    build_exam_pdf,
    build_exam_pdf_base,
)
from .answer_key_pdf import build_public_answer_key_pdf
from .pdf_content import (
    PdfCoverMessageContent,
    PdfMotivationalPhrasesContent,
    PdfSelectedMotivationalPhrase,
    load_pdf_cover_message,
    load_pdf_motivational_phrases,
    select_motivational_phrase,
)
from .pdf_cover import COVER_LAYOUT_VERSION, build_public_cover_page
from .pdf_filenames import build_public_pdf_filenames
from .pdf_layout import (
    A4_PORTRAIT_HEIGHT,
    A4_PORTRAIT_WIDTH,
    DEFAULT_COLUMN_GAP,
    DEFAULT_MIN_READABLE_SCALE,
    DEFAULT_PAGE_MARGIN,
    DEFAULT_QUESTION_HEADER_HEIGHT,
    DEFAULT_QUESTION_SEPARATOR_HEIGHT,
    DEFAULT_VERTICAL_GAP,
    LAYOUT_VERSION,
    LayoutColumn,
    LayoutMargins,
    LayoutRect,
    PageLayoutModel,
    PrintLayoutPlan,
    QuestionPlacement,
    plan_print_layout,
)
from .pdf_public_document import (
    PublicAnswerKey,
    PublicAnswerKeyItem,
    PublicExamCover,
    PublicExamDocument,
    PublicExamQuestion,
    build_public_exam_document,
)
from .public_pdf_builder import build_public_exam_pdf
from .availability import calculate_dynamic_exam_availability
from .profiles import (
    DEFAULT_EXAM_PROFILES_PATH,
    load_exam_profiles,
    validate_exam_profiles,
)
from .quota_selector import (
    DynamicExamQuotaSelectionResult,
    select_dynamic_exam_questions,
)
from .request_validator import (
    DEFAULT_MAX_QUESTIONS_PER_EXAM,
    EXACT_SELECTOR_FIELDS,
    ExamRequestValidationResult,
    validate_exam_generation_request,
)
from .selector import (
    EXAM_FILTER_FIELDS,
    RESTRICTED_LICENSE_STATUS,
    ExamQuestionSelectionResult,
    list_exam_candidate_questions,
    select_exam_questions,
)

__all__ = [
    "A4_HEIGHT",
    "A4_PORTRAIT_HEIGHT",
    "A4_PORTRAIT_WIDTH",
    "A4_WIDTH",
    "BaseExamPdfBuildResult",
    "COVER_LAYOUT_VERSION",
    "DEFAULT_COLUMN_GAP",
    "DEFAULT_EXAM_OUTPUT_DIR",
    "DEFAULT_EXAM_PROFILES_PATH",
    "DEFAULT_MAX_QUESTIONS_PER_EXAM",
    "DEFAULT_MIN_READABLE_SCALE",
    "DEFAULT_PAGE_MARGIN",
    "DEFAULT_QUESTION_HEADER_HEIGHT",
    "DEFAULT_QUESTION_SEPARATOR_HEIGHT",
    "DEFAULT_VERTICAL_GAP",
    "DynamicExamQuotaSelectionResult",
    "EXAM_GENERATION_STATUSES",
    "EXAM_FILTER_FIELDS",
    "EXAM_MANIFEST_FILENAME",
    "EXAM_PDF_FILENAME",
    "EXACT_SELECTOR_FIELDS",
    "ExamFilters",
    "ExamGenerationReport",
    "ExamGenerationRequest",
    "ExamGenerationStatus",
    "ExamManifest",
    "ExamManifestWriteResult",
    "ExamMessage",
    "ExamMessageSeverity",
    "ExamOutputPathsResult",
    "ExamQuestionSelectionResult",
    "ExamRequestValidationResult",
    "GENERATION_ID_PATTERN",
    "LAYOUT_VERSION",
    "LayoutColumn",
    "LayoutMargins",
    "LayoutRect",
    "PageLayoutModel",
    "PdfCoverMessageContent",
    "PdfMotivationalPhrasesContent",
    "PdfSelectedMotivationalPhrase",
    "PrintLayoutPlan",
    "PublicAnswerKey",
    "PublicAnswerKeyItem",
    "PublicExamCover",
    "PublicExamDocument",
    "PublicExamQuestion",
    "QuestionPlacement",
    "RESTRICTED_LICENSE_STATUS",
    "SelectedQuestion",
    "SelectedQuestionImageValidationResult",
    "build_base_exam_pdf",
    "build_exam_pdf",
    "build_exam_pdf_base",
    "build_public_answer_key_pdf",
    "build_public_cover_page",
    "build_public_exam_document",
    "build_public_exam_pdf",
    "build_public_pdf_filenames",
    "calculate_dynamic_exam_availability",
    "generate_dynamic_exam_pdf",
    "generate_exam_generation_id",
    "generate_exam_pdf",
    "list_exam_candidate_questions",
    "load_pdf_cover_message",
    "load_pdf_motivational_phrases",
    "load_exam_profiles",
    "prepare_exam_output",
    "prepare_exam_output_paths",
    "plan_print_layout",
    "save_exam_manifest",
    "select_exam_questions",
    "select_dynamic_exam_questions",
    "select_motivational_phrase",
    "validate_exam_generation_request",
    "validate_exam_profiles",
    "validate_selected_question_images",
    "write_exam_manifest",
]


def __getattr__(name):
    if name == "generate_dynamic_exam_pdf":
        from .generator import generate_dynamic_exam_pdf

        return generate_dynamic_exam_pdf
    if name == "generate_exam_pdf":
        from .generator import generate_exam_pdf

        return generate_exam_pdf
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
