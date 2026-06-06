"""Small pipeline summary helpers for the internal workbench."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from admilab.bank import (
    count_bank_questions,
    get_bank_filter_options,
    list_reviewed_imports,
)
from admilab.review.candidate_loader import (
    list_candidate_imports,
    load_candidate_import,
)
from admilab.review.review_report import build_review_report

from .settings import WorkbenchSettings, normalize_settings


@dataclass(frozen=True)
class GeneratedPdfSummary:
    """A compact summary of a generated PDF artifact."""

    generation_id: str
    pdf_path: Path
    modified_at: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        return {
            "generation_id": self.generation_id,
            "pdf_path": str(self.pdf_path),
            "modified_at": self.modified_at,
        }


@dataclass(frozen=True)
class PipelineSummary:
    """Aggregated status for the local MVP pipeline."""

    candidate_imports: list[str] = field(default_factory=list)
    reviewed_imports: list[str] = field(default_factory=list)
    review_counts: dict[str, int] = field(default_factory=dict)
    db_exists: bool = False
    active_bank_questions: int | None = None
    recent_generated_pdfs: list[GeneratedPdfSummary] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_imports": list(self.candidate_imports),
            "reviewed_imports": list(self.reviewed_imports),
            "review_counts": dict(self.review_counts),
            "db_exists": self.db_exists,
            "active_bank_questions": self.active_bank_questions,
            "recent_generated_pdfs": [
                pdf.to_dict() for pdf in self.recent_generated_pdfs
            ],
            "errors": list(self.errors),
        }


@dataclass(frozen=True)
class BankQuestionCountRow:
    """One aggregate row for approved bank questions."""

    question_count: int
    course: str | None = None
    topic: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "question_count": self.question_count,
        }
        if self.course is not None:
            data["course"] = self.course
        if self.topic is not None:
            data["topic"] = self.topic
        return data


@dataclass(frozen=True)
class BankQuestionBreakdown:
    """Aggregate counts for the approved question bank."""

    total: int = 0
    by_course: list[BankQuestionCountRow] = field(default_factory=list)
    by_topic: list[BankQuestionCountRow] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total": self.total,
            "by_course": [row.to_dict() for row in self.by_course],
            "by_topic": [row.to_dict() for row in self.by_topic],
            "errors": list(self.errors),
        }


def build_pipeline_summary(
    settings: WorkbenchSettings | None = None,
) -> PipelineSummary:
    """Build a best-effort pipeline summary using existing domain APIs."""

    active_settings = settings or normalize_settings()
    errors: list[str] = []
    candidate_imports = list_candidate_imports(data_dir=active_settings.data_dir)
    reviewed_imports = list_reviewed_imports(data_dir=active_settings.data_dir)
    review_counts = _count_reviews(
        active_settings=active_settings,
        import_ids=candidate_imports,
        errors=errors,
    )
    active_bank_questions = _count_active_bank_questions(active_settings, errors)

    return PipelineSummary(
        candidate_imports=candidate_imports,
        reviewed_imports=reviewed_imports,
        review_counts=review_counts,
        db_exists=active_settings.db_path.is_file(),
        active_bank_questions=active_bank_questions,
        recent_generated_pdfs=list_recent_generated_pdfs(active_settings.data_dir),
        errors=errors,
    )


def build_bank_question_breakdown(
    settings: WorkbenchSettings | None = None,
) -> BankQuestionBreakdown:
    """Build aggregate counts for active approved bank questions."""

    active_settings = settings or normalize_settings()
    if not active_settings.db_path.is_file():
        return BankQuestionBreakdown(errors=["question bank is missing"])

    errors: list[str] = []
    try:
        total = count_bank_questions(db_path=active_settings.db_path)
        options = get_bank_filter_options(db_path=active_settings.db_path)
        by_course = _course_count_rows(options.get("course", []), active_settings)
        by_topic = _topic_count_rows(options.get("course", []), active_settings)
    except Exception as exc:  # pragma: no cover - Streamlit displays this safely.
        return BankQuestionBreakdown(errors=[f"question bank could not be read: {exc}"])

    return BankQuestionBreakdown(
        total=total,
        by_course=by_course,
        by_topic=by_topic,
        errors=errors,
    )


def _course_count_rows(
    courses: list[Any],
    settings: WorkbenchSettings,
) -> list[BankQuestionCountRow]:
    rows = [
        BankQuestionCountRow(
            course=str(course),
            question_count=count_bank_questions(
                {"course": course},
                db_path=settings.db_path,
            ),
        )
        for course in courses
    ]
    return sorted(rows, key=lambda row: (row.course or ""))


def _topic_count_rows(
    courses: list[Any],
    settings: WorkbenchSettings,
) -> list[BankQuestionCountRow]:
    rows: list[BankQuestionCountRow] = []
    for course in courses:
        course_text = str(course)
        topic_options = get_bank_filter_options(
            {"course": course_text},
            db_path=settings.db_path,
        ).get("topic", [])
        rows.extend(
            BankQuestionCountRow(
                course=course_text,
                topic=str(topic),
                question_count=count_bank_questions(
                    {
                        "course": course_text,
                        "topic": topic,
                    },
                    db_path=settings.db_path,
                ),
            )
            for topic in topic_options
        )
    return sorted(rows, key=lambda row: (row.course or "", row.topic or ""))


def list_recent_generated_pdfs(
    data_dir: str | Path = "data",
    *,
    limit: int = 5,
) -> list[GeneratedPdfSummary]:
    """List recent generated PDFs without reading or exposing bank records."""

    generated_dir = Path(data_dir) / "generated"
    if not generated_dir.is_dir():
        return []

    pdfs: list[Path] = []
    try:
        for child in generated_dir.iterdir():
            if child.is_dir():
                pdfs.extend(path for path in child.glob("*.pdf") if path.is_file())
            elif child.is_file() and child.suffix.lower() == ".pdf":
                pdfs.append(child)
    except OSError:
        return []

    pdfs.sort(key=lambda path: _safe_mtime(path), reverse=True)
    return [_pdf_summary(path, generated_dir) for path in pdfs[: max(limit, 0)]]


def _count_reviews(
    *,
    active_settings: WorkbenchSettings,
    import_ids: list[str],
    errors: list[str],
) -> dict[str, int]:
    counts = {
        "questions_total": 0,
        "questions_pending": 0,
        "questions_approved": 0,
        "questions_rejected": 0,
        "questions_needs_fix": 0,
        "questions_with_replaced_image": 0,
    }

    for import_id in import_ids:
        load_result = load_candidate_import(
            data_dir=active_settings.data_dir,
            import_id=import_id,
        )
        if load_result.errors:
            errors.append(f"{import_id}: candidate import could not be loaded")
            continue
        report = build_review_report(
            import_id=import_id,
            reviewed_candidates=load_result.candidates,
        )
        summary = report.summary.to_dict()
        for key in counts:
            counts[key] += int(summary.get(key, 0))
    return counts


def _count_active_bank_questions(
    settings: WorkbenchSettings,
    errors: list[str],
) -> int | None:
    if not settings.db_path.is_file():
        return None
    try:
        return count_bank_questions(db_path=settings.db_path)
    except Exception as exc:  # pragma: no cover - Streamlit displays this safely.
        errors.append(f"question bank could not be counted: {exc}")
        return None


def _pdf_summary(path: Path, generated_dir: Path) -> GeneratedPdfSummary:
    generation_id = path.parent.name if path.parent != generated_dir else path.stem
    return GeneratedPdfSummary(
        generation_id=generation_id,
        pdf_path=path,
        modified_at=_modified_at(path),
    )


def _modified_at(path: Path) -> str | None:
    mtime = _safe_mtime(path)
    if mtime <= 0:
        return None
    return datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat()


def _safe_mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


__all__ = [
    "BankQuestionBreakdown",
    "BankQuestionCountRow",
    "GeneratedPdfSummary",
    "PipelineSummary",
    "build_bank_question_breakdown",
    "build_pipeline_summary",
    "list_recent_generated_pdfs",
]
