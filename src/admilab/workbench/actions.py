"""Testable orchestration helpers for Streamlit workbench actions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from .settings import WorkbenchSettings, normalize_manual_id, normalize_settings
from .uploads import PreparedUpload, UploadFileLike, prepare_zip_upload


ImportPackageFunc = Callable[..., Any]
PrepareUploadFunc = Callable[..., PreparedUpload]
ListReviewedImportsFunc = Callable[..., list[str]]
LoadReviewedForBankFunc = Callable[..., Any]
SyncReviewedToBankFunc = Callable[..., Any]
GenerateExamPdfFunc = Callable[..., Any]

EXAM_FORM_FIELDS = (
    "university",
    "question_count",
    "course",
    "topic",
    "subtopic",
    "difficulty",
    "source_name",
    "question_year",
    "exam_period",
    "has_correct_answer",
    "include_answer_key",
    "alias",
    "watermark_text",
    "random_seed",
)
OPTIONAL_EXAM_TEXT_FIELDS = (
    "subtopic",
    "difficulty",
    "source_name",
    "exam_period",
    "alias",
    "watermark_text",
)
MULTISELECT_EXAM_FIELDS = ("university", "course", "topic")


@dataclass(frozen=True)
class ZipImportActionResult:
    """Result of saving a workbench ZIP upload and running the importer."""

    prepared_upload: PreparedUpload
    import_report: Any


@dataclass(frozen=True)
class ReviewedImportPreview:
    """Compact review counts shown before syncing to the bank."""

    import_id: str
    questions_reviewed: int
    questions_approved: int
    questions_skipped: int
    errors: list[Any]
    warnings: list[Any]

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "import_id": self.import_id,
            "questions_reviewed": self.questions_reviewed,
            "questions_approved": self.questions_approved,
            "questions_skipped": self.questions_skipped,
            "errors": [_message_to_dict(error) for error in self.errors],
            "warnings": [_message_to_dict(warning) for warning in self.warnings],
        }


def import_uploaded_zip(
    upload: UploadFileLike,
    *,
    settings: WorkbenchSettings | None = None,
    prepare_upload_func: PrepareUploadFunc | None = None,
    import_package_func: ImportPackageFunc | None = None,
) -> ZipImportActionResult:
    """Save a ZIP upload safely, then import it as pending candidates."""

    active_settings = settings or normalize_settings()
    prepare = prepare_upload_func or prepare_zip_upload
    prepared_upload = prepare(upload, data_dir=active_settings.data_dir)
    import_report = import_zip_package(
        prepared_upload.path,
        settings=active_settings,
        import_id=prepared_upload.upload_id,
        import_package_func=import_package_func,
    )
    return ZipImportActionResult(
        prepared_upload=prepared_upload,
        import_report=import_report,
    )


def import_zip_package(
    zip_path: str | Path,
    *,
    settings: WorkbenchSettings | None = None,
    import_id: str | None = None,
    import_package_func: ImportPackageFunc | None = None,
) -> Any:
    """Run the domain package importer with workbench settings."""

    active_settings = settings or normalize_settings()
    import_package = import_package_func or _default_import_package_func()
    return import_package(
        zip_path,
        data_dir=active_settings.data_dir,
        taxonomy_path=active_settings.taxonomy_path,
        import_id=import_id,
    )


def list_reviewed_import_options(
    *,
    settings: WorkbenchSettings | None = None,
    list_reviewed_func: ListReviewedImportsFunc | None = None,
) -> list[str]:
    """List reviewed imports available for explicit bank sync."""

    active_settings = settings or normalize_settings()
    list_reviewed = list_reviewed_func or _default_list_reviewed_imports_func()
    return list_reviewed(data_dir=active_settings.data_dir)


def build_reviewed_import_preview(
    import_id: str,
    *,
    settings: WorkbenchSettings | None = None,
    load_reviewed_func: LoadReviewedForBankFunc | None = None,
) -> ReviewedImportPreview:
    """Load review counts for one import without syncing it."""

    active_settings = settings or normalize_settings()
    safe_import_id = normalize_manual_id(import_id, field_name="import_id")
    load_reviewed = load_reviewed_func or _default_load_reviewed_for_bank_func()
    load_result = load_reviewed(
        data_dir=active_settings.data_dir,
        import_id=safe_import_id,
    )
    return ReviewedImportPreview(
        import_id=getattr(load_result, "import_id", safe_import_id),
        questions_reviewed=len(getattr(load_result, "reviewed_candidates", [])),
        questions_approved=len(getattr(load_result, "approved_candidates", [])),
        questions_skipped=len(getattr(load_result, "skipped_candidates", [])),
        errors=list(getattr(load_result, "errors", [])),
        warnings=list(getattr(load_result, "warnings", [])),
    )


def sync_reviewed_import(
    import_id: str,
    *,
    settings: WorkbenchSettings | None = None,
    sync_func: SyncReviewedToBankFunc | None = None,
) -> Any:
    """Explicitly sync one reviewed import into the approved question bank."""

    active_settings = settings or normalize_settings()
    safe_import_id = normalize_manual_id(import_id, field_name="import_id")
    sync = sync_func or _default_sync_reviewed_to_bank_func()
    return sync(
        safe_import_id,
        data_dir=active_settings.data_dir,
        taxonomy_path=active_settings.taxonomy_path,
        db_path=active_settings.db_path,
    )


def build_exam_request_from_form(form_state: dict[str, Any]) -> dict[str, Any]:
    """Build a safe exam-generation request from UI form state."""

    request = {
        field_name: _normalize_exam_form_value(field_name, form_state.get(field_name))
        for field_name in EXAM_FORM_FIELDS
    }
    return request


def generate_exam_from_workbench(
    form_state: dict[str, Any],
    *,
    settings: WorkbenchSettings | None = None,
    generate_pdf_func: GenerateExamPdfFunc | None = None,
) -> Any:
    """Generate one PDF using only whitelisted workbench form fields."""

    active_settings = settings or normalize_settings()
    generate_pdf = generate_pdf_func or _default_generate_exam_pdf_func()
    request = build_exam_request_from_form(form_state)
    return generate_pdf(
        request,
        db_path=active_settings.db_path,
        output_dir=active_settings.data_dir / "generated",
    )


def _default_import_package_func() -> ImportPackageFunc:
    from admilab.imports import import_chatgpt_package

    return import_chatgpt_package


def _default_list_reviewed_imports_func() -> ListReviewedImportsFunc:
    from admilab.bank import list_reviewed_imports

    return list_reviewed_imports


def _default_load_reviewed_for_bank_func() -> LoadReviewedForBankFunc:
    from admilab.bank import load_reviewed_candidates_for_bank

    return load_reviewed_candidates_for_bank


def _default_sync_reviewed_to_bank_func() -> SyncReviewedToBankFunc:
    from admilab.bank import sync_reviewed_import_to_bank

    return sync_reviewed_import_to_bank


def _default_generate_exam_pdf_func() -> GenerateExamPdfFunc:
    from admilab.exams import generate_exam_pdf

    return generate_exam_pdf


def _normalize_exam_form_value(field_name: str, value: Any) -> Any:
    if field_name in MULTISELECT_EXAM_FIELDS:
        return _optional_text_list(value)
    if field_name in OPTIONAL_EXAM_TEXT_FIELDS:
        return _optional_text(value)
    if field_name == "question_count":
        return _optional_int(value)
    if field_name == "question_year":
        return _optional_int(value)
    if field_name == "random_seed":
        return _optional_int(value)
    if field_name == "include_answer_key":
        return bool(value)
    if field_name == "has_correct_answer":
        return _optional_bool(value)
    return value


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_text_list(value: Any) -> list[str] | str | None:
    if isinstance(value, (list, tuple, set)):
        values: list[str] = []
        seen: set[str] = set()
        for item in value:
            text = _optional_text(item)
            if text is None or text in seen:
                continue
            seen.add(text)
            values.append(text)
        return values or None
    return _optional_text(value)


def _optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return int(text)
        except ValueError:
            return None
    return None


def _optional_bool(value: Any) -> bool | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {"1", "true", "yes", "y", "si", "s"}:
            return True
        if text in {"0", "false", "no", "n"}:
            return False
    return None


def _message_to_dict(message: Any) -> dict[str, Any]:
    if hasattr(message, "to_dict"):
        return message.to_dict()
    if isinstance(message, dict):
        return dict(message)
    return {"message": str(message)}


__all__ = [
    "ReviewedImportPreview",
    "ZipImportActionResult",
    "build_exam_request_from_form",
    "build_reviewed_import_preview",
    "generate_exam_from_workbench",
    "import_uploaded_zip",
    "import_zip_package",
    "list_reviewed_import_options",
    "sync_reviewed_import",
]
