"""Streamlit entry point for the internal AdmiLab workbench."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from admilab.workbench.actions import (
    build_exam_request_from_form,
    build_reviewed_import_preview,
    generate_exam_from_workbench,
    import_uploaded_zip,
    list_reviewed_import_options,
    sync_reviewed_import,
)
from admilab.workbench.settings import WorkbenchSettings, normalize_settings
from admilab.workbench.summaries import (
    build_bank_question_breakdown,
    build_pipeline_summary,
)


VIEW_STATUS = "Estado"
VIEW_IMPORT = "Importar ZIP"
VIEW_REVIEW = "Revisar"
VIEW_SYNC = "Sincronizar banco"
VIEW_BANK = "Banco aprobado"
VIEW_GENERATE = "Generar PDF"
VIEWS = (VIEW_STATUS, VIEW_IMPORT, VIEW_REVIEW, VIEW_SYNC, VIEW_BANK, VIEW_GENERATE)


def main() -> None:
    """Render the Streamlit workbench."""

    import streamlit as st

    st.set_page_config(page_title="AdmiLab Workbench", layout="wide")
    st.title("AdmiLab Workbench")
    settings = _sidebar_settings(st)
    view = st.sidebar.radio("Vista", VIEWS)

    if view == VIEW_STATUS:
        _render_status_view(st, settings)
    elif view == VIEW_IMPORT:
        _render_import_view(st, settings)
    elif view == VIEW_REVIEW:
        _render_review_view(st, settings)
    elif view == VIEW_SYNC:
        _render_sync_view(st, settings)
    elif view == VIEW_BANK:
        _render_bank_view(st, settings)
    elif view == VIEW_GENERATE:
        _render_generate_view(st, settings)
    else:
        _render_placeholder_view(st, view)


def _sidebar_settings(st: Any) -> WorkbenchSettings:
    st.sidebar.header("Settings")
    data_dir = st.sidebar.text_input("Data dir", value="data")
    taxonomy_path = st.sidebar.text_input("Taxonomy", value="taxonomy/uni.yaml")
    db_path = st.sidebar.text_input(
        "Question bank",
        value="data/approved/question_bank.sqlite",
    )
    reviewed_by = st.sidebar.text_input("Reviewer", value="local_reviewer")
    try:
        settings = normalize_settings(
            data_dir=data_dir,
            taxonomy_path=taxonomy_path,
            db_path=db_path,
            reviewed_by=reviewed_by,
        )
    except ValueError as exc:
        st.sidebar.error(str(exc))
        settings = normalize_settings()

    with st.sidebar.expander("Normalized paths"):
        st.json(settings.to_dict())
    return settings


def _render_status_view(st: Any, settings: WorkbenchSettings) -> None:
    st.subheader("Estado")
    summary = build_pipeline_summary(settings)

    cols = st.columns(5)
    cols[0].metric("Imports", len(summary.candidate_imports))
    cols[1].metric("Reviewed", len(summary.reviewed_imports))
    cols[2].metric("Pending", summary.review_counts.get("questions_pending", 0))
    cols[3].metric("Approved", summary.review_counts.get("questions_approved", 0))
    cols[4].metric(
        "Bank",
        summary.active_bank_questions
        if summary.active_bank_questions is not None
        else "missing",
    )

    db_status = "found" if summary.db_exists else "missing"
    st.caption(f"SQLite: {settings.db_path} ({db_status})")
    if summary.errors:
        for error in summary.errors:
            st.warning(error)

    with st.expander("Review counts"):
        st.json(summary.review_counts)

    st.subheader("Ultimas generaciones")
    if not summary.recent_generated_pdfs:
        st.info("No generated PDFs found.")
    else:
        st.dataframe(
            [pdf.to_dict() for pdf in summary.recent_generated_pdfs],
            hide_index=True,
            use_container_width=True,
        )


def _render_import_view(st: Any, settings: WorkbenchSettings) -> None:
    st.subheader("Importar ZIP")
    st.info(
        "Todo ZIP importado crea candidatos en review_status=pending. "
        "Nada entra al banco aprobado desde esta vista."
    )
    uploaded_file = st.file_uploader("ChatGPT ZIP package", type=["zip"])
    if uploaded_file is None:
        return

    if st.button("Guardar e importar ZIP", type="primary"):
        try:
            result = import_uploaded_zip(uploaded_file, settings=settings)
        except (OSError, ValueError) as exc:
            st.error(str(exc))
            return

        st.success("Upload guardado e importacion ejecutada.")
        with st.expander("Upload guardado", expanded=False):
            st.json(result.prepared_upload.to_dict())
        _render_import_report(st, result.import_report)


def _render_sync_view(st: Any, settings: WorkbenchSettings) -> None:
    st.subheader("Sincronizar banco")
    st.info(
        "La sincronizacion solo usa preguntas ya revisadas y approved. "
        "No modifica candidates ni reviewed."
    )

    try:
        import_ids = list_reviewed_import_options(settings=settings)
    except (OSError, ValueError) as exc:
        st.error(str(exc))
        return

    if not import_ids:
        st.info("No hay importaciones revisadas para sincronizar.")
        return

    import_id = st.selectbox("Importacion revisada", import_ids)
    if not import_id:
        return

    try:
        preview = build_reviewed_import_preview(import_id, settings=settings)
    except (OSError, ValueError) as exc:
        st.error(str(exc))
        return

    cols = st.columns(3)
    cols[0].metric("Revisadas", preview.questions_reviewed)
    cols[1].metric("Approved", preview.questions_approved)
    cols[2].metric("Omitidas", preview.questions_skipped)
    _render_messages(st, "Errores de revision", preview.errors, level="error")
    _render_messages(st, "Warnings de revision", preview.warnings, level="warning")

    if preview.questions_approved <= 0:
        st.warning("No hay preguntas approved para sincronizar.")

    if st.button("Sincronizar reviewed al banco", type="primary"):
        try:
            report = sync_reviewed_import(import_id, settings=settings)
        except (OSError, ValueError) as exc:
            st.error(str(exc))
            return
        _render_bank_report(st, report)


def _render_bank_view(st: Any, settings: WorkbenchSettings) -> None:
    st.subheader("Banco aprobado")
    summary = build_bank_question_breakdown(settings)
    if summary.errors:
        for error in summary.errors:
            st.warning(error)
        return

    st.metric("Preguntas active/approved", summary.total)
    by_course = [row.to_dict() for row in summary.by_course]
    by_topic = [row.to_dict() for row in summary.by_topic]

    st.subheader("Por curso")
    if by_course:
        st.dataframe(by_course, hide_index=True, use_container_width=True)
    else:
        st.info("No hay preguntas aprobadas por curso.")

    st.subheader("Por tema")
    if by_topic:
        st.dataframe(by_topic, hide_index=True, use_container_width=True)
    else:
        st.info("No hay preguntas aprobadas por tema.")


def _render_review_view(st: Any, settings: WorkbenchSettings) -> None:
    st.subheader("Revisar")
    st.info(
        "Esta vista reutiliza la revision humana existente. "
        "Aprobar aqui no sincroniza automaticamente al banco."
    )
    from admilab.review.app import render_review_view

    render_review_view(
        data_dir=settings.data_dir,
        taxonomy_path=settings.taxonomy_path,
        reviewed_by=settings.reviewed_by,
    )


def _render_generate_view(st: Any, settings: WorkbenchSettings) -> None:
    st.subheader("Generar PDF")
    st.info(
        "La generacion usa filtros sobre preguntas active/approved. "
        "No se puede elegir preguntas por ID."
    )

    if not settings.db_path.is_file():
        st.error(f"No existe el banco SQLite: {settings.db_path}")
        return

    form_state = _render_exam_form(st, settings)
    request = build_exam_request_from_form(form_state)

    try:
        available = _count_available_questions(settings, request)
    except Exception as exc:
        st.warning(f"No se pudo calcular disponibilidad: {exc}")
        available = None

    if available is not None:
        st.metric("Disponibles con filtros", available)

    if st.button("Generar PDF", type="primary"):
        try:
            report = generate_exam_from_workbench(form_state, settings=settings)
        except (OSError, ValueError) as exc:
            st.error(str(exc))
            return
        _render_exam_report(st, report)


def _render_placeholder_view(st: Any, view: str) -> None:
    st.subheader(view)
    st.info("Vista reservada para una task posterior de la spec 004b.")


def _render_import_report(st: Any, report: Any) -> None:
    data = _object_to_dict(report)
    summary = data.get("summary", {})
    status = data.get("status", "unknown")
    import_id = data.get("import_id", "unknown")

    st.write(f"Import ID: `{import_id}`")
    st.write(f"Status: `{status}`")
    if summary:
        st.json(summary)

    st.caption("Las preguntas validas quedaron como candidatos pending.")
    _render_messages(st, "Errores de paquete", data.get("package_errors", []), "error")
    _render_messages(
        st,
        "Warnings de paquete",
        data.get("package_warnings", []),
        "warning",
    )
    _render_question_import_messages(st, data.get("question_results", []))


def _render_bank_report(st: Any, report: Any) -> None:
    data = _object_to_dict(report)
    summary = data.get("summary", {})
    status = data.get("status", "unknown")
    bank_import_id = data.get("bank_import_id", "unknown")

    st.write(f"Bank import ID: `{bank_import_id}`")
    st.write(f"Status: `{status}`")
    if summary:
        st.json(summary)

    _render_messages(st, "Errores de sync", data.get("errors", []), "error")
    _render_messages(st, "Warnings de sync", data.get("warnings", []), "warning")
    if status == "success":
        st.success("Banco sincronizado desde preguntas reviewed approved.")
    elif status == "partial":
        st.warning("Sincronizacion parcial; revisa errores y warnings.")
    else:
        st.error("La sincronizacion no se completo correctamente.")


def _render_exam_form(st: Any, settings: WorkbenchSettings) -> dict[str, Any]:
    options = _load_bank_filter_options(st, settings, {})
    university = _select_optional_values(
        st,
        "Universidad",
        options.get("university", []),
        key="exam_university",
    )
    options = _load_bank_filter_options(
        st,
        settings,
        {"university": university},
    )
    course = _select_optional_values(
        st,
        "Curso",
        options.get("course", []),
        key="exam_course",
    )
    options = _load_bank_filter_options(
        st,
        settings,
        {
            "university": university,
            "course": course,
        },
    )
    topic = _select_optional_values(
        st,
        "Tema",
        options.get("topic", []),
        key="exam_topic",
    )
    options = _load_bank_filter_options(
        st,
        settings,
        {
            "university": university,
            "course": course,
            "topic": topic,
        },
    )
    subtopic = _select_optional_value(
        st,
        "Subtema",
        options.get("subtopic", []),
        key="exam_subtopic",
    )
    options = _load_bank_filter_options(
        st,
        settings,
        {
            "university": university,
            "course": course,
            "topic": topic,
            "subtopic": subtopic,
        },
    )
    difficulty = _select_optional_value(
        st,
        "Dificultad",
        options.get("difficulty", []),
        key="exam_difficulty",
    )

    cols = st.columns(3)
    source_name = cols[0].text_input("Fuente", value="")
    question_year = cols[1].number_input(
        "Anio",
        min_value=0,
        step=1,
        value=0,
    )
    exam_period = cols[2].text_input("Periodo", value="")

    has_correct_answer_label = st.selectbox(
        "Disponibilidad de clave",
        options=["cualquiera", "con clave", "sin clave"],
    )
    question_count = st.number_input(
        "Cantidad de preguntas",
        min_value=1,
        max_value=50,
        value=1,
        step=1,
    )
    include_answer_key = st.checkbox("Incluir clave de respuestas")
    alias = st.text_input("Alias", value="")
    watermark_text = st.text_input("Marca de agua", value="")
    random_seed = st.number_input(
        "Seed interno",
        min_value=0,
        step=1,
        value=0,
    )

    return {
        "university": university,
        "course": course,
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "source_name": source_name,
        "question_year": question_year or None,
        "exam_period": exam_period,
        "has_correct_answer": _answer_key_filter_value(has_correct_answer_label),
        "question_count": int(question_count),
        "include_answer_key": bool(include_answer_key),
        "alias": alias,
        "watermark_text": watermark_text,
        "random_seed": random_seed or None,
    }


def _render_exam_report(st: Any, report: Any) -> None:
    data = _object_to_dict(report)
    status = data.get("status", "unknown")
    generation_id = data.get("generation_id", "unknown")

    st.write(f"Generation ID: `{generation_id}`")
    st.write(f"Status: `{status}`")
    cols = st.columns(2)
    cols[0].metric("Disponibles", data.get("question_count_available", 0))
    cols[1].metric("Seleccionadas", data.get("question_count_selected", 0))

    _render_messages(st, "Errores de generacion", data.get("errors", []), "error")
    _render_messages(
        st,
        "Warnings de generacion",
        data.get("warnings", []),
        "warning",
    )

    if status != "success":
        st.error("La generacion no se completo correctamente.")
        return

    pdf_path = data.get("output_pdf_path")
    if not pdf_path:
        st.success("PDF generado.")
        return

    path = Path(str(pdf_path))
    if path.is_file():
        st.success("PDF generado.")
        st.download_button(
            "Descargar PDF",
            data=path.read_bytes(),
            file_name=path.name,
            mime="application/pdf",
        )
    else:
        st.warning("El reporte indica exito, pero el PDF no se encontro en disco.")


def _load_bank_filter_options(
    st: Any,
    settings: WorkbenchSettings,
    filters: dict[str, Any],
) -> dict[str, list[Any]]:
    from admilab.bank import get_bank_filter_options

    try:
        return get_bank_filter_options(filters, db_path=settings.db_path)
    except Exception as exc:
        st.warning(f"No se pudieron cargar filtros del banco: {exc}")
        return {}


def _count_available_questions(
    settings: WorkbenchSettings,
    request: dict[str, Any],
) -> int:
    from admilab.bank import count_bank_questions

    return count_bank_questions(request, db_path=settings.db_path)


def _select_optional_value(
    st: Any,
    label: str,
    options: list[Any],
    *,
    key: str,
) -> str | None:
    values = [""] + [str(option) for option in options]
    selected = st.selectbox(label, options=values, key=key)
    return selected or None


def _select_optional_values(
    st: Any,
    label: str,
    options: list[Any],
    *,
    key: str,
) -> list[str]:
    values = [str(option) for option in options if str(option).strip()]
    return _unique_texts(st.multiselect(label, options=values, key=key))


def _unique_texts(values: Any) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for value in values or []:
        text = str(value).strip()
        if not text or text in seen:
            continue
        seen.add(text)
        cleaned.append(text)
    return cleaned


def _answer_key_filter_value(label: str) -> bool | None:
    if label == "con clave":
        return True
    if label == "sin clave":
        return False
    return None


def _render_question_import_messages(st: Any, question_results: Any) -> None:
    rows: list[dict[str, Any]] = []
    for result in question_results or []:
        item = _object_to_dict(result)
        errors = item.get("errors", [])
        warnings = item.get("warnings", [])
        if not errors and not warnings:
            continue
        rows.append(
            {
                "external_id": item.get("external_id"),
                "question_number": item.get("question_number"),
                "image_filename": item.get("image_filename"),
                "status": item.get("status"),
                "errors": errors,
                "warnings": warnings,
            }
        )
    if rows:
        with st.expander("Errores y warnings por pregunta", expanded=True):
            st.dataframe(rows, hide_index=True, use_container_width=True)


def _render_messages(
    st: Any,
    title: str,
    messages: Any,
    level: str,
) -> None:
    normalized = [_object_to_dict(message) for message in messages or []]
    if not normalized:
        return

    with st.expander(title, expanded=True):
        for message in normalized:
            text = message.get("message") or str(message)
            code = message.get("code")
            field = message.get("field")
            parts = (
                f"`{code}`" if code else "",
                f"({field})" if field else "",
            )
            suffix = " ".join(
                part
                for part in parts
                if part
            )
            display = f"{text} {suffix}".strip()
            if level == "error":
                st.error(display)
            else:
                st.warning(display)


def _object_to_dict(value: Any) -> dict[str, Any]:
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if isinstance(value, dict):
        return dict(value)
    return {}


if __name__ == "__main__":
    main()


__all__ = [
    "VIEW_GENERATE",
    "VIEW_IMPORT",
    "VIEW_REVIEW",
    "VIEW_STATUS",
    "VIEW_SYNC",
    "VIEWS",
    "main",
]
