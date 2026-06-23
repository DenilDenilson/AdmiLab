"""Review progress report helpers."""

from __future__ import annotations

from typing import Any

from .review_models import ReviewReport, ReviewSummary


DECIDED_REVIEW_STATUSES = ("approved", "rejected", "needs_fix")


def build_review_report(
    *,
    import_id: str,
    reviewed_candidates: list[dict[str, Any]],
    started_at: str | None = None,
    updated_at: str | None = None,
) -> ReviewReport:
    """Build a report from reviewed candidate records."""

    summary = ReviewSummary(
        questions_total=len(reviewed_candidates),
        questions_pending=_count_status(reviewed_candidates, "pending"),
        questions_approved=_count_status(reviewed_candidates, "approved"),
        questions_rejected=_count_status(reviewed_candidates, "rejected"),
        questions_needs_fix=_count_status(reviewed_candidates, "needs_fix"),
        questions_with_replaced_image=sum(
            1 for candidate in reviewed_candidates if _has_replaced_image(candidate)
        ),
    )

    return ReviewReport(
        import_id=import_id,
        started_at=started_at,
        updated_at=updated_at,
        summary=summary,
        status=_report_status(summary),
    )


def _count_status(
    reviewed_candidates: list[dict[str, Any]],
    review_status: str,
) -> int:
    return sum(
        1
        for candidate in reviewed_candidates
        if candidate.get("review_status") == review_status
    )


def _has_replaced_image(candidate: dict[str, Any]) -> bool:
    replacements = candidate.get("image_replacements")
    if isinstance(replacements, list) and bool(replacements):
        return True

    original_image_path = candidate.get("original_image_path")
    current_image_path = candidate.get("current_image_path")
    return (
        original_image_path is not None
        and current_image_path is not None
        and original_image_path != current_image_path
    )


def _report_status(summary: ReviewSummary) -> str:
    if summary.questions_total == 0:
        return "not_started"
    if summary.questions_pending > 0:
        return "in_progress"
    return "completed"


__all__ = [
    "DECIDED_REVIEW_STATUSES",
    "build_review_report",
]
