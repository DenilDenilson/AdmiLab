"""Streamlit entry point for the internal AdmiLab workbench."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from admilab.workbench.actions import (
    build_reviewed_import_preview,
    import_uploaded_zip,
    list_reviewed_import_options,
    sync_reviewed_import,
)
from admilab.workbench.settings import WorkbenchSettings, normalize_settings
from admilab.workbench.summaries import build_pipeline_summary


VIEW_STATUS = "Estado"
VIEW_IMPORT = "Importar ZIP"
VIEW_REVIEW = "Revisar"
VIEW_SYNC = "Sincronizar banco"
VIEW_GENERATE = "Generar PDF"
VIEWS = (VIEW_STATUS, VIEW_IMPORT, VIEW_REVIEW, VIEW_SYNC, VIEW_GENERATE)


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
    elif view == VIEW_SYNC:
        _render_sync_view(st, settings)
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
