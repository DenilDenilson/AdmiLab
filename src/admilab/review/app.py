"""Streamlit app for internal human review."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from admilab.review.candidate_loader import (
    list_candidate_imports,
    load_candidate_import,
)
from admilab.review.image_replacement import replace_candidate_image
from admilab.review.review_models import ReviewMessage
from admilab.review.review_report import build_review_report
from admilab.review.review_storage import save_reviewed_candidates
from admilab.review.review_validator import ReviewValidationResult, validate_review
from admilab.review.taxonomy_options import (
    TaxonomyOption,
    TaxonomyOptionsResult,
    load_taxonomy_options,
)


METADATA_FIELDS = (
    "candidate_id",
    "external_id",
    "source_name",
    "source_type",
    "university",
    "license_status",
    "question_number",
    "question_year",
    "exam_period",
    "statement",
    "alternatives",
    "solution",
    "classification_reason",
    "classification_confidence",
    "extraction_confidence",
    "image_path",
    "original_image_path",
    "current_image_path",
)
MESSAGE_FIELDS = (
    "flags",
    "validation_errors",
    "validation_warnings",
    "review_errors",
    "review_warnings",
    "image_replacements",
)
BATCH_REVIEW_WARNING_FIELDS = ("course", "topic", "subtopic", "correct_answer")
st: Any | None = None


def main() -> None:
    """Render the review app."""

    global st
    import streamlit as streamlit

    st = streamlit
    st.set_page_config(page_title="AdmiLab Review", layout="wide")
    st.title("AdmiLab Review")

    data_dir, taxonomy_path, reviewed_by = _sidebar_settings()
    render_review_view(
        data_dir=data_dir,
        taxonomy_path=taxonomy_path,
        reviewed_by=reviewed_by,
    )


def render_review_view(
    *,
    data_dir: str | Path,
    taxonomy_path: str | Path,
    reviewed_by: str,
) -> None:
    """Render the reusable human review UI."""

    global st
    if st is None:
        import streamlit as streamlit

        st = streamlit

    _show_flash()

    data_dir = Path(data_dir)
    taxonomy_path = Path(taxonomy_path)
    reviewed_by = reviewed_by.strip() or "local_reviewer"

    import_ids = list_candidate_imports(data_dir=data_dir)
    if not import_ids:
        st.info("No candidate imports found.")
        return

    import_id = st.sidebar.selectbox("Import", import_ids)
    load_result = load_candidate_import(data_dir=data_dir, import_id=import_id)
    _show_messages(load_result.errors, load_result.warnings)
    if not load_result.candidates:
        st.warning("No candidates available for this import.")
        return

    taxonomy_options = load_taxonomy_options(taxonomy_path=taxonomy_path)
    _show_messages(taxonomy_options.errors, taxonomy_options.warnings)

    _render_summary(import_id, load_result.candidates)
    _render_batch_review_tools(
        candidates=load_result.candidates,
        data_dir=data_dir,
        import_id=import_id,
        taxonomy_options=taxonomy_options,
        reviewed_by=reviewed_by,
    )
    candidate_index = _select_candidate(load_result.candidates, import_id=import_id)
    candidate = load_result.candidates[candidate_index]

    left, right = st.columns([1.05, 0.95], gap="large")
    with left:
        _render_image(candidate, data_dir=data_dir, import_id=import_id)
        _render_metadata(candidate)
    with right:
        _render_review_form(
            candidates=load_result.candidates,
            candidate=candidate,
            candidate_index=candidate_index,
            data_dir=data_dir,
            import_id=import_id,
            taxonomy_options=taxonomy_options,
            reviewed_by=reviewed_by,
        )


def _sidebar_settings() -> tuple[Path, Path, str]:
    default_reviewer = os.environ.get("USER") or "local_reviewer"
    data_dir = Path(st.sidebar.text_input("Data dir", value="data"))
    taxonomy_path = Path(
        st.sidebar.text_input("Taxonomy", value="taxonomy/uni.yaml")
    )
    reviewed_by = st.sidebar.text_input("Reviewer", value=default_reviewer)
    return data_dir, taxonomy_path, reviewed_by.strip() or "local_reviewer"


def _render_summary(import_id: str, candidates: list[dict[str, Any]]) -> None:
    report = build_review_report(
        import_id=import_id,
        reviewed_candidates=candidates,
    )
    summary = report.summary
    cols = st.columns(6)
    cols[0].metric("Total", summary.questions_total)
    cols[1].metric("Pending", summary.questions_pending)
    cols[2].metric("Approved", summary.questions_approved)
    cols[3].metric("Rejected", summary.questions_rejected)
    cols[4].metric("Needs fix", summary.questions_needs_fix)
    cols[5].metric("Images", summary.questions_with_replaced_image)


def _render_batch_review_tools(
    *,
    candidates: list[dict[str, Any]],
    data_dir: Path,
    import_id: str,
    taxonomy_options: TaxonomyOptionsResult,
    reviewed_by: str,
) -> None:
    with st.expander("Revision masiva", expanded=False):
        cols = st.columns(2)
        validate_all = cols[0].button(
            "Validar todas",
            key=f"validate_all_{_safe_key(import_id)}",
        )
        approve_all = cols[1].button(
            "Aprobar no rechazadas",
            key=f"approve_all_{_safe_key(import_id)}",
            type="primary",
        )

        if validate_all:
            _render_batch_warning_rows(_review_batch_warning_rows(candidates))

        if approve_all:
            result = _approve_review_batch_candidates(
                candidates,
                taxonomy_options=taxonomy_options,
                reviewed_by=reviewed_by,
            )
            _render_batch_warning_rows(result["blocked_rows"])
            if result["blocked_rows"]:
                st.warning("Algunas preguntas no se aprobaron por errores bloqueantes.")
            save_result = save_reviewed_candidates(
                reviewed_candidates=result["candidates"],
                data_dir=data_dir,
                import_id=import_id,
                reviewed_by=reviewed_by,
            )
            _show_messages(save_result.errors, save_result.warnings)
            if not save_result.ok:
                return
            st.session_state["review_flash"] = (
                f"{result['approved_count']} preguntas aprobadas."
            )
            st.rerun()


def _render_batch_warning_rows(rows: list[dict[str, Any]]) -> None:
    if not rows:
        st.success("No hay advertencias para mostrar.")
        return
    st.warning(f"{len(rows)} preguntas requieren revision manual.")
    st.dataframe(rows, hide_index=True, use_container_width=True)


def _review_batch_warning_rows(
    candidates: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, candidate in enumerate(candidates):
        missing_fields = [
            field_name
            for field_name in BATCH_REVIEW_WARNING_FIELDS
            if _is_blank(candidate.get(field_name))
        ]
        if not missing_fields:
            continue
        rows.append(
            _batch_review_row(
                index,
                candidate,
                missing_fields=missing_fields,
            )
        )
    return rows


def _approve_review_batch_candidates(
    candidates: list[dict[str, Any]],
    *,
    taxonomy_options: TaxonomyOptionsResult,
    reviewed_by: str,
) -> dict[str, Any]:
    updated_candidates = list(candidates)
    approved_count = 0
    blocked_rows: list[dict[str, Any]] = []

    for index, candidate in enumerate(candidates):
        if _text_value(candidate.get("review_status")) == "rejected":
            continue

        edited_candidate = dict(candidate)
        edited_candidate["review_status"] = "approved"
        edited_candidate["difficulty"] = _default_difficulty_value(
            edited_candidate.get("difficulty"),
            taxonomy_options.difficulty_levels,
        )
        edited_candidate.setdefault(
            "original_image_path",
            edited_candidate.get("image_path"),
        )
        edited_candidate.setdefault(
            "current_image_path",
            edited_candidate.get("image_path"),
        )
        if not edited_candidate.get("reviewed_by"):
            edited_candidate["reviewed_by"] = reviewed_by

        validation = validate_review(
            edited_candidate,
            taxonomy_options=taxonomy_options,
        )
        if validation.errors:
            blocked_rows.append(
                _batch_review_row(
                    index,
                    candidate,
                    missing_fields=_review_error_fields(validation.errors),
                    errors=[_message_text(error) for error in validation.errors],
                )
            )
            continue

        updated_candidates[index] = edited_candidate
        approved_count += 1

    return {
        "candidates": updated_candidates,
        "approved_count": approved_count,
        "blocked_rows": blocked_rows,
    }


def _batch_review_row(
    index: int,
    candidate: dict[str, Any],
    *,
    missing_fields: list[str],
    errors: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "index": index + 1,
        "external_id": candidate.get("external_id"),
        "question_number": candidate.get("question_number"),
        "review_status": candidate.get("review_status") or "pending",
        "missing_fields": ", ".join(missing_fields),
        "errors": "; ".join(errors or []),
    }


def _review_error_fields(errors: list[ReviewMessage]) -> list[str]:
    fields: list[str] = []
    seen: set[str] = set()
    for error in errors:
        field_name = error.field or "unknown"
        if field_name in seen:
            continue
        seen.add(field_name)
        fields.append(field_name)
    return fields


def _select_candidate(candidates: list[dict[str, Any]], *, import_id: str) -> int:
    candidate_count = len(candidates)
    current_index = _candidate_index_from_state(
        st.session_state,
        import_id=import_id,
        candidate_count=candidate_count,
    )
    selectbox_key = _candidate_selectbox_state_key(import_id)

    cols = st.columns(2)
    previous_clicked = cols[0].button(
        "Anterior",
        key=f"previous_question_{_safe_key(import_id)}",
        disabled=current_index <= 0,
    )
    next_clicked = cols[1].button(
        "Siguiente",
        key=f"next_question_{_safe_key(import_id)}",
        disabled=current_index >= candidate_count - 1,
    )
    if previous_clicked or next_clicked:
        current_index = _set_candidate_index_in_state(
            st.session_state,
            import_id=import_id,
            candidate_count=candidate_count,
            candidate_index=_candidate_index_after_move(
                current_index=current_index,
                candidate_count=candidate_count,
                delta=-1 if previous_clicked else 1,
            ),
        )

    st.session_state[selectbox_key] = current_index
    selected_index = st.selectbox(
        "Question",
        options=list(range(candidate_count)),
        index=current_index,
        format_func=lambda index: _candidate_label(candidates[index]),
        key=selectbox_key,
    )
    selected_index = _candidate_index_after_move(
        current_index=selected_index,
        candidate_count=candidate_count,
        delta=0,
    )
    st.session_state[_candidate_index_state_key(import_id)] = selected_index
    return selected_index


def _candidate_index_after_move(
    current_index: Any,
    candidate_count: int,
    delta: Any,
) -> int:
    if candidate_count <= 0:
        return 0
    next_index = _coerce_index(current_index) + _coerce_index(delta)
    return max(0, min(next_index, candidate_count - 1))


def _candidate_index_from_state(
    state: Any,
    *,
    import_id: str,
    candidate_count: int,
) -> int:
    selectbox_key = _candidate_selectbox_state_key(import_id)
    index_key = _candidate_index_state_key(import_id)
    stored_index = state.get(index_key, state.get(selectbox_key, 0))
    return _candidate_index_after_move(
        current_index=stored_index,
        candidate_count=candidate_count,
        delta=0,
    )


def _set_candidate_index_in_state(
    state: Any,
    *,
    import_id: str,
    candidate_count: int,
    candidate_index: int | None = None,
    index: int | None = None,
) -> int:
    raw_index = candidate_index if candidate_index is not None else index
    next_index = _candidate_index_after_move(
        current_index=raw_index,
        candidate_count=candidate_count,
        delta=0,
    )
    state[_candidate_index_state_key(import_id)] = next_index
    state[_candidate_selectbox_state_key(import_id)] = next_index
    return next_index


def _move_candidate_index_in_state(
    import_id: str,
    candidate_count: int,
    move: int,
) -> None:
    current_index = _candidate_index_from_state(
        st.session_state,
        import_id=import_id,
        candidate_count=candidate_count,
    )
    _set_candidate_index_in_state(
        st.session_state,
        import_id=import_id,
        candidate_count=candidate_count,
        candidate_index=_candidate_index_after_move(
            current_index=current_index,
            candidate_count=candidate_count,
            delta=move,
        ),
    )


def _candidate_index_state_key(import_id: str) -> str:
    return f"review_index_{_safe_key(import_id)}"


def _candidate_selectbox_state_key(import_id: str) -> str:
    return f"question_{_safe_key(import_id)}"


def _coerce_index(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _candidate_label(candidate: dict[str, Any]) -> str:
    question_number = candidate.get("question_number")
    external_id = candidate.get("external_id") or "no external_id"
    candidate_id = candidate.get("candidate_id") or "no candidate_id"
    review_status = candidate.get("review_status") or "pending"
    if question_number is None:
        return f"{external_id} | {candidate_id} | {review_status}"
    return f"{question_number} | {external_id} | {candidate_id} | {review_status}"


def _render_image(
    candidate: dict[str, Any],
    *,
    data_dir: Path,
    import_id: str,
) -> None:
    st.subheader("Image")
    image_path = _candidate_image_path(candidate, data_dir=data_dir, import_id=import_id)
    if image_path is None:
        st.error("Image path is missing.")
        return
    if not image_path.is_file():
        st.error(f"Image not found: {image_path}")
        return
    st.image(str(image_path), use_container_width=True)


def _render_metadata(candidate: dict[str, Any]) -> None:
    st.subheader("Metadata")
    metadata = {
        key: candidate.get(key)
        for key in METADATA_FIELDS
        if candidate.get(key) not in (None, "", [], {})
    }
    st.json(metadata or {})

    messages = {
        key: candidate.get(key)
        for key in MESSAGE_FIELDS
        if candidate.get(key) not in (None, "", [], {})
    }
    if messages:
        with st.expander("Flags and messages", expanded=True):
            st.json(messages)


def _render_review_form(
    *,
    candidates: list[dict[str, Any]],
    candidate: dict[str, Any],
    candidate_index: int,
    data_dir: Path,
    import_id: str,
    taxonomy_options: TaxonomyOptionsResult,
    reviewed_by: str,
) -> None:
    st.subheader("Review")
    suffix = _widget_suffix(import_id, candidate, candidate_index)
    course = _select_taxonomy_value(
        "Course",
        taxonomy_options.courses,
        candidate.get("course"),
        key=f"course_{suffix}",
    )
    topic_options = taxonomy_options.topics_by_course.get(course or "", [])
    topic = _select_taxonomy_value(
        "Topic",
        topic_options,
        candidate.get("topic"),
        key=f"topic_{suffix}_{_safe_key(course or 'none')}",
    )
    subtopic_options = taxonomy_options.subtopics_by_topic.get(
        course or "",
        {},
    ).get(topic or "", [])
    subtopic = _select_taxonomy_value(
        "Subtopic",
        subtopic_options,
        candidate.get("subtopic"),
        key=(
            f"subtopic_{suffix}_{_safe_key(course or 'none')}_"
            f"{_safe_key(topic or 'none')}"
        ),
    )
    difficulty = _select_taxonomy_value(
        "Difficulty",
        taxonomy_options.difficulty_levels,
        _default_difficulty_value(
            candidate.get("difficulty"),
            taxonomy_options.difficulty_levels,
        ),
        key=f"difficulty_{suffix}",
    )
    correct_answer = st.text_input(
        "Correct answer",
        value=_text_value(candidate.get("correct_answer")),
        key=f"correct_answer_{suffix}",
    )
    review_notes = st.text_area(
        "Review notes",
        value=_text_value(candidate.get("review_notes")),
        key=f"review_notes_{suffix}",
        height=110,
    )
    replacement_file = st.file_uploader(
        "Replacement image",
        type=["png", "jpg", "jpeg", "webp"],
        key=f"replacement_file_{suffix}",
    )
    replacement_reason = st.text_input(
        "Replacement reason",
        value="",
        key=f"replacement_reason_{suffix}",
    )
    cols = st.columns(4)
    save_pending = cols[0].button("Save pending", key=f"save_pending_{suffix}")
    approve = cols[1].button(
        "Approve",
        key=f"approve_{suffix}",
        type="primary",
    )
    reject = cols[2].button("Reject", key=f"reject_{suffix}")
    needs_fix = cols[3].button("Needs fix", key=f"needs_fix_{suffix}")

    action_status = _submitted_status(
        save_pending=save_pending,
        approve=approve,
        reject=reject,
        needs_fix=needs_fix,
    )
    if action_status is None:
        _show_unknown_taxonomy_values(candidate, taxonomy_options)
        return

    edited_candidate = _edited_candidate(
        candidate,
        review_status=action_status,
        course=course,
        topic=topic,
        subtopic=subtopic,
        difficulty=difficulty,
        correct_answer=correct_answer,
        review_notes=review_notes,
    )
    if action_status != "pending" and not edited_candidate.get("reviewed_by"):
        edited_candidate["reviewed_by"] = reviewed_by

    _handle_submit(
        candidates=candidates,
        candidate_index=candidate_index,
        candidate=edited_candidate,
        data_dir=data_dir,
        import_id=import_id,
        taxonomy_options=taxonomy_options,
        reviewed_by=reviewed_by,
        replacement_file=replacement_file,
        replacement_reason=replacement_reason,
    )


def _handle_submit(
    *,
    candidates: list[dict[str, Any]],
    candidate_index: int,
    candidate: dict[str, Any],
    data_dir: Path,
    import_id: str,
    taxonomy_options: TaxonomyOptionsResult,
    reviewed_by: str,
    replacement_file: Any,
    replacement_reason: str,
) -> None:
    has_replacement = replacement_file is not None
    if has_replacement and not replacement_reason.strip():
        st.error("replacement_reason is required for image replacement.")
        return

    validation = validate_review(candidate, taxonomy_options=taxonomy_options)
    blocking_errors = _blocking_errors_for_submit(
        validation,
        ignore_image_errors=has_replacement,
    )
    if blocking_errors:
        _show_validation_result(validation, errors_override=blocking_errors)
        return

    if has_replacement:
        replacement_result = replace_candidate_image(
            candidate=candidate,
            replacement_bytes=replacement_file.getvalue(),
            filename=replacement_file.name,
            data_dir=data_dir,
            import_id=import_id,
            replacement_reason=replacement_reason.strip(),
            replaced_by=reviewed_by,
        )
        _show_messages(replacement_result.errors, replacement_result.warnings)
        if not replacement_result.ok:
            return
        candidate = replacement_result.candidate
        validation = validate_review(candidate, taxonomy_options=taxonomy_options)

    if validation.errors:
        _show_validation_result(validation)
        return
    _show_validation_result(validation)

    updated_candidates = list(candidates)
    updated_candidates[candidate_index] = candidate
    save_result = save_reviewed_candidates(
        reviewed_candidates=updated_candidates,
        data_dir=data_dir,
        import_id=import_id,
        reviewed_by=reviewed_by,
    )
    _show_messages(save_result.errors, save_result.warnings)
    if not save_result.ok:
        return

    st.session_state["review_flash"] = "Review saved."
    st.rerun()


def _edited_candidate(
    candidate: dict[str, Any],
    *,
    review_status: str,
    course: str | None,
    topic: str | None,
    subtopic: str | None,
    difficulty: str | None,
    correct_answer: str,
    review_notes: str,
) -> dict[str, Any]:
    edited = dict(candidate)
    edited["review_status"] = review_status
    edited["course"] = course
    edited["topic"] = topic
    edited["subtopic"] = subtopic
    edited["difficulty"] = difficulty
    edited["correct_answer"] = _optional_text(correct_answer)
    edited["review_notes"] = _optional_text(review_notes)
    edited.setdefault("original_image_path", edited.get("image_path"))
    edited.setdefault("current_image_path", edited.get("image_path"))
    return edited


def _submitted_status(
    *,
    save_pending: bool,
    approve: bool,
    reject: bool,
    needs_fix: bool,
) -> str | None:
    if save_pending:
        return "pending"
    if approve:
        return "approved"
    if reject:
        return "rejected"
    if needs_fix:
        return "needs_fix"
    return None


def _select_taxonomy_value(
    label: str,
    options: list[TaxonomyOption],
    current_value: Any,
    *,
    key: str,
) -> str | None:
    ids = [""] + [_option_id(option) for option in options]
    labels = {"": ""}
    labels.update({_option_id(option): _option_name(option) for option in options})
    current = _text_value(current_value)
    index = ids.index(current) if current in ids else 0
    selected = st.selectbox(
        label,
        options=ids,
        index=index,
        format_func=lambda value: labels.get(value, value),
        key=key,
        disabled=len(ids) == 1,
    )
    return selected or None


def _default_difficulty_value(
    current_value: Any,
    difficulty_options: list[TaxonomyOption],
) -> str | None:
    option_ids = {_option_id(option) for option in difficulty_options}
    current = _text_value(current_value)
    if current in option_ids:
        return current
    if "intermedio" in option_ids:
        return "intermedio"
    return None


def _show_unknown_taxonomy_values(
    candidate: dict[str, Any],
    taxonomy_options: TaxonomyOptionsResult,
) -> None:
    values = (
        ("course", candidate.get("course"), taxonomy_options.courses),
        (
            "topic",
            candidate.get("topic"),
            taxonomy_options.topics_by_course.get(
                _text_value(candidate.get("course")),
                [],
            ),
        ),
        (
            "subtopic",
            candidate.get("subtopic"),
            taxonomy_options.subtopics_by_topic.get(
                _text_value(candidate.get("course")),
                {},
            ).get(_text_value(candidate.get("topic")), []),
        ),
        (
            "difficulty",
            candidate.get("difficulty"),
            taxonomy_options.difficulty_levels,
        ),
    )
    for field_name, value, options in values:
        if value and _text_value(value) not in {_option_id(option) for option in options}:
            st.warning(f"{field_name} is outside taxonomy: {value}")


def _show_validation_result(
    result: ReviewValidationResult,
    *,
    errors_override: list[ReviewMessage] | None = None,
) -> None:
    errors = errors_override if errors_override is not None else result.errors
    _show_messages(errors, result.warnings)


def _blocking_errors_for_submit(
    result: ReviewValidationResult,
    *,
    ignore_image_errors: bool,
) -> list[ReviewMessage]:
    if not ignore_image_errors:
        return list(result.errors)
    return [
        error
        for error in result.errors
        if error.field != "current_image_path"
    ]


def _show_messages(
    errors: list[ReviewMessage],
    warnings: list[ReviewMessage],
) -> None:
    for error in errors:
        st.error(_message_text(error))
    for warning in warnings:
        st.warning(_message_text(warning))


def _message_text(message: ReviewMessage) -> str:
    if message.field:
        return f"{message.field}: {message.message}"
    return message.message


def _candidate_image_path(
    candidate: dict[str, Any],
    *,
    data_dir: Path,
    import_id: str,
) -> Path | None:
    raw_path = candidate.get("current_image_path") or candidate.get("image_path")
    if not raw_path:
        return None

    path = Path(str(raw_path))
    if path.is_file() or path.is_absolute():
        return path

    candidates_path = data_dir / "candidates" / import_id / path
    if candidates_path.is_file():
        return candidates_path

    reviewed_path = data_dir / "reviewed" / import_id / path
    if reviewed_path.is_file():
        return reviewed_path

    return path


def _widget_suffix(
    import_id: str,
    candidate: dict[str, Any],
    index: int,
) -> str:
    candidate_id = candidate.get("candidate_id") or f"candidate_{index}"
    return f"{_safe_key(import_id)}_{_safe_key(candidate_id) or f'candidate_{index}'}"


def _safe_key(value: Any) -> str:
    safe = "".join(
        character if character.isalnum() else "_"
        for character in str(value)
    )
    return safe or "empty"


def _option_id(option: TaxonomyOption) -> str:
    return str(option.id)


def _option_name(option: TaxonomyOption) -> str:
    return str(option.name)


def _text_value(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def _optional_text(value: str) -> str | None:
    text = value.strip()
    return text or None


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _show_flash() -> None:
    message = st.session_state.pop("review_flash", None)
    if message:
        st.success(message)


if __name__ == "__main__":
    main()
