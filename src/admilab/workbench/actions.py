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
GenerateDynamicExamPdfFunc = Callable[..., Any]
DynamicAvailabilityFunc = Callable[..., Any]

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
DYNAMIC_EXAM_WIZARD_FIELDS = (
    "university",
    "exam_type",
    "topic_selections",
    "include_answer_key",
    "alias",
    "watermark_text",
    "random_seed",
)
DYNAMIC_TOPIC_SELECTION_FIELDS = frozenset(
    (
        "mode",
        "from_topic",
        "to_topic",
        "topic",
        "from_subtopic",
        "to_subtopic",
    )
)
DYNAMIC_TOPIC_SELECTION_MODES = frozenset(
    ("all_topics", "topic_range", "subtopic_range")
)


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


def generate_dynamic_exam_from_workbench(
    state: dict[str, Any],
    settings: WorkbenchSettings,
    profiles: dict[str, Any],
    taxonomy: dict[str, Any],
    *,
    availability_func: DynamicAvailabilityFunc | None = None,
    generate_pdf_func: GenerateDynamicExamPdfFunc | None = None,
) -> Any:
    """Generate one dynamic exam PDF from a safe workbench wizard request."""

    preview = build_dynamic_exam_generation_preview(
        state,
        settings,
        profiles,
        taxonomy,
        availability_func=availability_func,
    )
    if not preview.get("can_generate"):
        return {
            "ok": False,
            "can_generate": False,
            "generation_disabled": True,
            "request": preview.get("request"),
            "availability": preview.get("availability"),
            "errors": preview.get("errors", []),
            "warnings": preview.get("warnings", []),
        }

    generate_pdf = generate_pdf_func or _default_generate_dynamic_exam_pdf_func()
    return generate_pdf(
        preview["request"],
        db_path=settings.db_path,
        output_dir=settings.data_dir / "generated",
    )


def normalize_dynamic_exam_wizard_state(
    state: dict[str, Any],
    profiles: dict[str, Any],
) -> dict[str, Any]:
    """Normalize Streamlit dynamic exam wizard state using profile boundaries."""

    payload = state if isinstance(state, dict) else {}
    profiles_payload = _profiles_payload(profiles)

    university = _optional_text(payload.get("university"))
    if university not in _profile_universities(profiles_payload):
        university = None

    exam_type = _optional_text(payload.get("exam_type"))
    if _profile_exam(profiles_payload, university, exam_type) is None:
        exam_type = None

    allowed_courses = _profile_exam_courses(profiles_payload, university, exam_type)
    return {
        "university": university,
        "exam_type": exam_type,
        "topic_selections": _normalize_dynamic_topic_selections(
            payload.get("topic_selections"),
            allowed_courses=allowed_courses,
        ),
        "include_answer_key": bool(payload.get("include_answer_key")),
        "alias": _optional_text(payload.get("alias")),
        "watermark_text": _optional_text(payload.get("watermark_text")),
        "random_seed": _optional_int(payload.get("random_seed")),
    }


def build_dynamic_exam_request_from_wizard(
    state: dict[str, Any],
    profiles: dict[str, Any],
    taxonomy: dict[str, Any],
) -> dict[str, Any]:
    """Build a dynamic exam request from whitelisted wizard fields only."""

    from admilab.exams.dynamic_request import build_dynamic_exam_request

    normalized = normalize_dynamic_exam_wizard_state(state, profiles)
    request_payload = {
        field_name: normalized.get(field_name)
        for field_name in DYNAMIC_EXAM_WIZARD_FIELDS
    }
    return build_dynamic_exam_request(request_payload, profiles, taxonomy)


def build_dynamic_exam_generation_preview(
    state: dict[str, Any],
    settings: WorkbenchSettings,
    profiles: dict[str, Any],
    taxonomy: dict[str, Any],
    *,
    availability_func: DynamicAvailabilityFunc | None = None,
) -> dict[str, Any]:
    """Build request and aggregated availability preview for the wizard."""

    calculate_availability = (
        availability_func or _default_dynamic_exam_availability_func()
    )
    request_result = _json_ready(
        build_dynamic_exam_request_from_wizard(state, profiles, taxonomy)
    )
    request = request_result.get("request") if isinstance(request_result, dict) else None
    request_errors = _messages_to_dicts(
        request_result.get("errors") if isinstance(request_result, dict) else []
    )
    request_warnings = _messages_to_dicts(
        request_result.get("warnings") if isinstance(request_result, dict) else []
    )

    if not isinstance(request_result, dict) or not request_result.get("ok") or request is None:
        availability = _empty_dynamic_availability_report()
        errors = request_errors
        warnings = request_warnings
        can_generate = False
    else:
        availability = _json_ready(
            calculate_availability(
                request,
                db_path=settings.db_path,
            )
        )
        if not isinstance(availability, dict):
            availability = _empty_dynamic_availability_report(
                errors=[
                    {
                        "severity": "error",
                        "code": "availability_invalid",
                        "field": "availability",
                        "message": "availability function returned an invalid report",
                    }
                ]
            )
        availability_errors = _messages_to_dicts(availability.get("errors", []))
        availability_warnings = _messages_to_dicts(availability.get("warnings", []))
        errors = request_errors + availability_errors
        warnings = request_warnings + availability_warnings
        can_generate = bool(availability.get("can_generate")) and not errors

    return {
        "request": request,
        "availability": availability,
        "can_generate": can_generate,
        "generation_disabled": not can_generate,
        "errors": errors,
        "warnings": warnings,
    }


def build_pdf_download_report(report: Any) -> dict[str, Any]:
    """Build JSON-ready PDF download metadata for a generation report."""

    data = _json_ready(report)
    if not isinstance(data, dict):
        data = {}

    main_pdf_path = _optional_text(data.get("main_pdf_path"))
    if main_pdf_path is None:
        main_pdf_path = _optional_text(data.get("output_pdf_path"))

    downloads: list[dict[str, Any]] = []
    main_download = _pdf_download_entry(
        role="main_pdf",
        path=main_pdf_path,
        public_filename=_optional_text(data.get("main_pdf_public_filename")),
    )
    if main_download is not None:
        downloads.append(main_download)

    answer_key_download = _pdf_download_entry(
        role="answer_key_pdf",
        path=_optional_text(data.get("answer_key_pdf_path")),
        public_filename=_optional_text(data.get("answer_key_pdf_public_filename")),
    )
    if answer_key_download is not None:
        downloads.append(answer_key_download)

    return {
        "pdf_downloads": downloads,
        "answer_key_embedded_in_main_pdf": False,
        "answer_key_delivery": "separate_pdf",
    }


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


def _default_generate_dynamic_exam_pdf_func() -> GenerateDynamicExamPdfFunc:
    from admilab.exams import generate_dynamic_exam_pdf

    return generate_dynamic_exam_pdf


def _default_dynamic_exam_availability_func() -> DynamicAvailabilityFunc:
    from admilab.exams import calculate_dynamic_exam_availability

    return calculate_dynamic_exam_availability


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


def _messages_to_dicts(messages: Any) -> list[dict[str, Any]]:
    return [_message_to_dict(message) for message in messages or []]


def _profiles_payload(profiles: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(profiles, dict):
        return {}
    nested = profiles.get("profiles")
    if isinstance(nested, dict):
        return nested
    return profiles


def _profile_universities(profiles: dict[str, Any]) -> set[str]:
    universities = profiles.get("universities")
    if not isinstance(universities, dict):
        return set()
    return {
        str(university)
        for university in universities
        if isinstance(university, str) and university.strip()
    }


def _profile_exam(
    profiles: dict[str, Any],
    university: str | None,
    exam_type: str | None,
) -> dict[str, Any] | None:
    if university is None or exam_type is None:
        return None
    universities = profiles.get("universities")
    if not isinstance(universities, dict):
        return None
    university_profile = universities.get(university)
    if not isinstance(university_profile, dict):
        return None
    exams = university_profile.get("exams")
    if not isinstance(exams, dict):
        return None
    exam_profile = exams.get(exam_type)
    if not isinstance(exam_profile, dict):
        return None
    return exam_profile


def _profile_exam_courses(
    profiles: dict[str, Any],
    university: str | None,
    exam_type: str | None,
) -> set[str]:
    exam_profile = _profile_exam(profiles, university, exam_type)
    if exam_profile is None:
        return set()
    courses = exam_profile.get("courses")
    if not isinstance(courses, list):
        return set()

    course_ids: set[str] = set()
    for course_entry in courses:
        if not isinstance(course_entry, dict):
            continue
        course = _optional_text(course_entry.get("course"))
        if course is not None:
            course_ids.add(course)
    return course_ids


def _normalize_dynamic_topic_selections(
    value: Any,
    *,
    allowed_courses: set[str],
) -> dict[str, dict[str, Any]]:
    if not allowed_courses:
        return {}

    raw_selections = _topic_selection_mapping(value)
    normalized: dict[str, dict[str, Any]] = {}
    for course, selection in raw_selections.items():
        if course not in allowed_courses or not isinstance(selection, dict):
            continue
        normalized_selection = _normalize_dynamic_topic_selection(selection)
        if normalized_selection:
            normalized[course] = normalized_selection
    return normalized


def _topic_selection_mapping(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return {
            str(course): selection
            for course, selection in value.items()
            if isinstance(course, str) and course.strip()
        }
    if isinstance(value, list):
        selections: dict[str, Any] = {}
        for selection in value:
            if not isinstance(selection, dict):
                continue
            course = _optional_text(selection.get("course"))
            if course is not None:
                selections[course] = selection
        return selections
    return {}


def _normalize_dynamic_topic_selection(selection: dict[str, Any]) -> dict[str, Any]:
    mode = _optional_text(selection.get("mode")) or "all_topics"
    if mode not in DYNAMIC_TOPIC_SELECTION_MODES:
        mode = "all_topics"

    normalized: dict[str, Any] = {"mode": mode}
    for field_name in DYNAMIC_TOPIC_SELECTION_FIELDS:
        if field_name == "mode":
            continue
        text = _optional_text(selection.get(field_name))
        if text is not None:
            normalized[field_name] = text
    return normalized


def _json_ready(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return _json_ready(value.to_dict())
    if isinstance(value, dict):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_ready(item) for item in value]
    if isinstance(value, tuple):
        return [_json_ready(item) for item in value]
    return value


def _empty_dynamic_availability_report(
    *,
    errors: list[dict[str, Any]] | None = None,
    warnings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "can_generate": False,
        "total_required": 0,
        "total_available": 0,
        "courses": [],
        "errors": errors or [],
        "warnings": warnings or [],
    }


def _pdf_download_entry(
    *,
    role: str,
    path: str | None,
    public_filename: str | None,
) -> dict[str, Any] | None:
    if path is None:
        return None

    pdf_path = Path(path)
    return {
        "role": role,
        "path": str(pdf_path),
        "exists": pdf_path.is_file(),
        "public_filename": public_filename or pdf_path.name,
        "mime": "application/pdf",
    }


__all__ = [
    "ReviewedImportPreview",
    "ZipImportActionResult",
    "build_pdf_download_report",
    "build_exam_request_from_form",
    "build_dynamic_exam_generation_preview",
    "build_dynamic_exam_request_from_wizard",
    "build_reviewed_import_preview",
    "generate_dynamic_exam_from_workbench",
    "generate_exam_from_workbench",
    "import_uploaded_zip",
    "import_zip_package",
    "list_reviewed_import_options",
    "normalize_dynamic_exam_wizard_state",
    "sync_reviewed_import",
]
