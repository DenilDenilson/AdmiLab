"""Streamlit entry point for the internal AdmiLab workbench."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from admilab.workbench.settings import WorkbenchSettings, normalize_settings
from admilab.workbench.summaries import build_pipeline_summary
from admilab.workbench.uploads import prepare_zip_upload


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
    st.info("Esta tarea solo prepara el upload; la importacion real queda para T006.")
    uploaded_file = st.file_uploader("ChatGPT ZIP package", type=["zip"])
    if uploaded_file is None:
        return

    if st.button("Preparar upload", type="primary"):
        try:
            prepared = prepare_zip_upload(uploaded_file, data_dir=settings.data_dir)
        except (OSError, ValueError) as exc:
            st.error(str(exc))
            return
        st.success("Upload stored without extracting ZIP contents.")
        st.json(prepared.to_dict())


def _render_placeholder_view(st: Any, view: str) -> None:
    st.subheader(view)
    st.info("Vista reservada para una task posterior de la spec 004b.")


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
