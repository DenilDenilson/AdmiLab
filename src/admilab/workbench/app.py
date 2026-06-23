"""Streamlit entry point for the internal AdmiLab workbench."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from admilab.workbench.actions import (
    build_dynamic_exam_generation_preview,
    build_pdf_download_report,
    build_reviewed_import_preview,
    generate_dynamic_exam_from_workbench,
    import_uploaded_zip,
    list_reviewed_import_options,
    normalize_dynamic_exam_wizard_state,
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
        "La generacion usa perfiles de examen y disponibilidad agregada. "
        "No se muestran preguntas individuales."
    )

    if not settings.db_path.is_file():
        st.error(f"No existe el banco SQLite: {settings.db_path}")
        return

    taxonomy = _load_dynamic_taxonomy(st, settings)
    profiles = _load_dynamic_exam_profiles(st, settings)
    if taxonomy is None or profiles is None:
        return

    wizard_state = _render_dynamic_exam_wizard(st, profiles, taxonomy)
    preview = build_dynamic_exam_generation_preview(
        wizard_state,
        settings,
        profiles,
        taxonomy,
    )
    _render_dynamic_exam_preview(st, preview)

    disabled = bool(preview.get("generation_disabled", True))
    if st.button("Generar PDF", type="primary", disabled=disabled):
        try:
            report = generate_dynamic_exam_from_workbench(
                wizard_state,
                settings,
                profiles,
                taxonomy,
            )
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


def _load_dynamic_taxonomy(
    st: Any,
    settings: WorkbenchSettings,
) -> dict[str, Any] | None:
    from admilab.imports import load_taxonomy

    result = load_taxonomy(settings.taxonomy_path)
    for warning in getattr(result, "warnings", []):
        st.warning(_object_to_dict(warning).get("message") or str(warning))
    for error in getattr(result, "errors", []):
        st.error(_object_to_dict(error).get("message") or str(error))

    taxonomy = getattr(result, "taxonomy", None)
    if not isinstance(taxonomy, dict):
        st.error("Taxonomia no disponible.")
        return None
    return taxonomy


def _load_dynamic_exam_profiles(
    st: Any,
    settings: WorkbenchSettings,
) -> dict[str, Any] | None:
    from admilab.exams.profiles import DEFAULT_EXAM_PROFILES_PATH, load_exam_profiles

    profiles_path = settings.taxonomy_path.parent / "exam_profiles.yaml"
    if not profiles_path.is_file():
        profiles_path = DEFAULT_EXAM_PROFILES_PATH

    result = _object_to_dict(
        load_exam_profiles(
            profiles_path,
            taxonomy_path=settings.taxonomy_path,
        )
    )
    _render_messages(st, "Errores de perfiles", result.get("errors", []), "error")
    _render_messages(
        st,
        "Warnings de perfiles",
        result.get("warnings", []),
        "warning",
    )
    if not result.get("ok"):
        return None

    profiles = result.get("profiles")
    if not isinstance(profiles, dict):
        st.error("Perfiles de examen no disponibles.")
        return None
    return profiles


def _render_dynamic_exam_wizard(
    st: Any,
    profiles: dict[str, Any],
    taxonomy: dict[str, Any],
) -> dict[str, Any]:
    session_state = getattr(st, "session_state", {})
    saved_state = session_state.get("dynamic_exam_wizard_state", {})
    wizard_state = normalize_dynamic_exam_wizard_state(saved_state, profiles)

    st.markdown("**Paso 1: Universidad**")
    universities = _profile_university_options(profiles)
    if not universities:
        st.error("No hay universidades configuradas en perfiles.")
        return wizard_state
    university = st.selectbox(
        "Universidad",
        options=universities,
        index=_option_index(universities, wizard_state.get("university")),
        format_func=lambda value: _university_label(profiles, value),
        key="dynamic_exam_university",
    )
    wizard_state = normalize_dynamic_exam_wizard_state(
        {
            **wizard_state,
            "university": university,
        },
        profiles,
    )

    st.markdown("**Paso 2: Tipo de examen**")
    exams = _profile_exam_options(profiles, university)
    if not exams:
        st.error("No hay tipos de examen para la universidad seleccionada.")
        return wizard_state
    exam_type = st.selectbox(
        "Tipo de examen",
        options=exams,
        index=_option_index(exams, wizard_state.get("exam_type")),
        format_func=lambda value: _exam_label(profiles, university, value),
        key="dynamic_exam_type",
    )
    wizard_state = normalize_dynamic_exam_wizard_state(
        {
            **wizard_state,
            "exam_type": exam_type,
        },
        profiles,
    )

    exam_profile = _profile_exam(profiles, university, exam_type)
    course_entries = _profile_course_entries(exam_profile)
    st.markdown("**Paso 3: Cursos y cuotas**")
    st.dataframe(
        [_course_quota_row(taxonomy, entry) for entry in course_entries],
        hide_index=True,
        use_container_width=True,
    )

    st.markdown("**Paso 4: Temas**")
    topic_selections = _render_dynamic_topic_selections(
        st,
        taxonomy,
        course_entries,
        wizard_state.get("topic_selections"),
    )

    include_answer_key = st.checkbox(
        "Incluir clave de respuestas",
        value=bool(wizard_state.get("include_answer_key")),
        key="dynamic_exam_include_answer_key",
    )
    alias = st.text_input(
        "Alias",
        value=wizard_state.get("alias") or "",
        key="dynamic_exam_alias",
    )
    watermark_text = st.text_input(
        "Marca de agua",
        value=wizard_state.get("watermark_text") or "",
        key="dynamic_exam_watermark_text",
    )
    random_seed_value = st.number_input(
        "Seed interno",
        min_value=0,
        step=1,
        value=int(wizard_state.get("random_seed") or 0),
        key="dynamic_exam_random_seed",
    )

    wizard_state = normalize_dynamic_exam_wizard_state(
        {
            **wizard_state,
            "topic_selections": topic_selections,
            "include_answer_key": include_answer_key,
            "alias": alias,
            "watermark_text": watermark_text,
            "random_seed": int(random_seed_value) or None,
        },
        profiles,
    )
    session_state["dynamic_exam_wizard_state"] = wizard_state
    return wizard_state


def _render_dynamic_topic_selections(
    st: Any,
    taxonomy: dict[str, Any],
    course_entries: list[dict[str, Any]],
    current_selections: Any,
) -> dict[str, dict[str, Any]]:
    selections = _selection_map(current_selections)
    next_selections: dict[str, dict[str, Any]] = {}

    for entry in course_entries:
        course = _optional_text(entry.get("course"))
        if course is None:
            continue
        course_label = _course_label(taxonomy, course)
        quota = _course_quota(entry)
        with st.expander(f"{course_label} - {quota} preguntas", expanded=True):
            current = selections.get(course, {})
            mode = st.radio(
                "Seleccion",
                options=["all_topics", "topic_range"],
                index=0 if current.get("mode") != "topic_range" else 1,
                format_func=lambda value: (
                    "Todos los temas"
                    if value == "all_topics"
                    else "Rango desde/hasta"
                ),
                horizontal=True,
                key=f"dynamic_exam_topic_mode_{course}",
            )
            if mode == "topic_range":
                topic_range = _render_topic_range_controls(
                    st,
                    taxonomy,
                    course,
                    current,
                )
                next_selections[course] = {
                    "mode": "topic_range",
                    **topic_range,
                }
            else:
                next_selections[course] = {"mode": "all_topics"}

    return next_selections


def _render_topic_range_controls(
    st: Any,
    taxonomy: dict[str, Any],
    course: str,
    current: dict[str, Any],
) -> dict[str, str]:
    topic_result = _ordered_topics(taxonomy, course)
    _render_messages(st, "Errores de topics", topic_result.get("errors", []), "error")
    _render_messages(
        st,
        "Warnings de topics",
        topic_result.get("warnings", []),
        "warning",
    )
    topics = topic_result.get("topics")
    if not topic_result.get("ok") or not isinstance(topics, list) or not topics:
        return {}

    topic_ids = [
        str(topic["topic"])
        for topic in topics
        if isinstance(topic, dict) and topic.get("topic")
    ]
    if not topic_ids:
        return {}

    cols = st.columns(2)
    from_topic = cols[0].selectbox(
        "Desde",
        options=topic_ids,
        index=_option_index(topic_ids, current.get("from_topic")),
        format_func=lambda value: _topic_label(topics, value),
        key=f"dynamic_exam_from_topic_{course}",
    )
    to_topic = cols[1].selectbox(
        "Hasta",
        options=topic_ids,
        index=_option_index(topic_ids, current.get("to_topic"), default_last=True),
        format_func=lambda value: _topic_label(topics, value),
        key=f"dynamic_exam_to_topic_{course}",
    )
    return {
        "from_topic": from_topic,
        "to_topic": to_topic,
    }


def _render_dynamic_exam_preview(st: Any, preview: dict[str, Any]) -> None:
    st.markdown("**Paso 5: Disponibilidad**")
    availability = preview.get("availability")
    if not isinstance(availability, dict):
        st.error("No se pudo calcular disponibilidad.")
        return

    cols = st.columns(3)
    cols[0].metric("Requeridas", availability.get("total_required", 0))
    cols[1].metric("Disponibles", availability.get("total_available", 0))
    cols[2].metric(
        "Estado",
        "Listo" if preview.get("can_generate") else "Bloqueado",
    )

    course_rows = [
        {
            "course": course.get("course"),
            "quota": course.get("quota"),
            "available": course.get("available"),
            "can_fill_quota": course.get("can_fill_quota"),
        }
        for course in availability.get("courses", [])
        if isinstance(course, dict)
    ]
    if course_rows:
        st.dataframe(course_rows, hide_index=True, use_container_width=True)

    topic_rows = _availability_topic_rows(availability)
    if topic_rows:
        with st.expander("Disponibilidad por tema", expanded=False):
            st.dataframe(topic_rows, hide_index=True, use_container_width=True)

    _render_messages(st, "Errores de generacion", preview.get("errors", []), "error")
    _render_messages(
        st,
        "Warnings de generacion",
        preview.get("warnings", []),
        "warning",
    )

    st.markdown("**Paso 6: Generacion**")


def _profile_university_options(profiles: dict[str, Any]) -> list[str]:
    universities = profiles.get("universities")
    if not isinstance(universities, dict):
        return []
    return [
        str(university)
        for university in universities
        if isinstance(university, str) and university.strip()
    ]


def _profile_exam_options(profiles: dict[str, Any], university: str) -> list[str]:
    university_profile = _profile_university(profiles, university)
    if university_profile is None:
        return []
    exams = university_profile.get("exams")
    if not isinstance(exams, dict):
        return []
    return [
        str(exam)
        for exam in exams
        if isinstance(exam, str) and exam.strip()
    ]


def _profile_university(
    profiles: dict[str, Any],
    university: str,
) -> dict[str, Any] | None:
    universities = profiles.get("universities")
    if not isinstance(universities, dict):
        return None
    university_profile = universities.get(university)
    if not isinstance(university_profile, dict):
        return None
    return university_profile


def _profile_exam(
    profiles: dict[str, Any],
    university: str,
    exam_type: str,
) -> dict[str, Any] | None:
    university_profile = _profile_university(profiles, university)
    if university_profile is None:
        return None
    exams = university_profile.get("exams")
    if not isinstance(exams, dict):
        return None
    exam_profile = exams.get(exam_type)
    if not isinstance(exam_profile, dict):
        return None
    return exam_profile


def _profile_course_entries(exam_profile: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not isinstance(exam_profile, dict):
        return []
    courses = exam_profile.get("courses")
    if not isinstance(courses, list):
        return []
    return [dict(course) for course in courses if isinstance(course, dict)]


def _university_label(profiles: dict[str, Any], university: str) -> str:
    university_profile = _profile_university(profiles, university)
    if university_profile is None:
        return university
    return str(university_profile.get("label") or university)


def _exam_label(profiles: dict[str, Any], university: str, exam_type: str) -> str:
    exam_profile = _profile_exam(profiles, university, exam_type)
    if exam_profile is None:
        return exam_type
    return str(exam_profile.get("label") or exam_type)


def _course_quota_row(
    taxonomy: dict[str, Any],
    entry: dict[str, Any],
) -> dict[str, Any]:
    course = _optional_text(entry.get("course")) or ""
    return {
        "course": course,
        "curso": _course_label(taxonomy, course),
        "quota": _course_quota(entry),
        "allocation": entry.get("allocation") or "course_quota",
    }


def _course_quota(entry: dict[str, Any]) -> int:
    quota = _positive_int(entry.get("quota"))
    if quota is not None:
        return quota
    topic_quotas = entry.get("topics")
    if not isinstance(topic_quotas, list):
        return 0
    return sum(
        quota
        for quota in (_positive_int(topic.get("quota")) for topic in topic_quotas if isinstance(topic, dict))
        if quota is not None
    )


def _course_label(taxonomy: dict[str, Any], course: str) -> str:
    courses = taxonomy.get("courses")
    if not isinstance(courses, dict):
        return course
    payload = courses.get(course)
    if not isinstance(payload, dict):
        return course
    return str(payload.get("name") or course)


def _topic_label(topics: list[dict[str, Any]], topic_id: str) -> str:
    for topic in topics:
        if not isinstance(topic, dict):
            continue
        if topic.get("topic") == topic_id:
            return str(topic.get("name") or topic_id)
    return topic_id


def _ordered_topics(taxonomy: dict[str, Any], course: str) -> dict[str, Any]:
    from admilab.exams.topic_ranges import get_ordered_topics

    return _object_to_dict(get_ordered_topics(taxonomy, course))


def _selection_map(value: Any) -> dict[str, dict[str, Any]]:
    if isinstance(value, dict):
        return {
            str(course): selection
            for course, selection in value.items()
            if isinstance(selection, dict)
        }
    if isinstance(value, list):
        selections: dict[str, dict[str, Any]] = {}
        for selection in value:
            if not isinstance(selection, dict):
                continue
            course = _optional_text(selection.get("course"))
            if course is not None:
                selections[course] = selection
        return selections
    return {}


def _availability_topic_rows(availability: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for course in availability.get("courses", []):
        if not isinstance(course, dict):
            continue
        course_id = course.get("course")
        for topic in course.get("topics", []):
            if not isinstance(topic, dict):
                continue
            row = {
                "course": course_id,
                "topic": topic.get("topic"),
                "available": topic.get("available"),
            }
            if "quota_required" in topic:
                row["quota_required"] = topic.get("quota_required")
            rows.append(row)
    return rows


def _option_index(
    options: list[str],
    value: Any,
    *,
    default_last: bool = False,
) -> int:
    text = _optional_text(value)
    if text in options:
        return options.index(text)
    if default_last and options:
        return len(options) - 1
    return 0


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _positive_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    if number <= 0:
        return None
    return number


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

    download_report = build_pdf_download_report(data)
    downloads = download_report.get("pdf_downloads", [])
    if not downloads:
        st.success("PDF generado.")
        return

    st.success("PDF generado.")
    for download in downloads:
        _render_pdf_download_button(st, download)


def _render_pdf_download_button(st: Any, download: dict[str, Any]) -> None:
    path = Path(str(download.get("path") or ""))
    role = download.get("role")
    label = (
        "Descargar clave de respuestas"
        if role == "answer_key_pdf"
        else "Descargar PDF principal"
    )
    public_filename = str(download.get("public_filename") or path.name)
    if not path.is_file():
        st.warning(f"No se encontro el archivo para {label.lower()}.")
        return

    st.caption(public_filename)
    st.download_button(
        label,
        data=path.read_bytes(),
        file_name=public_filename,
        mime=str(download.get("mime") or "application/pdf"),
    )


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
