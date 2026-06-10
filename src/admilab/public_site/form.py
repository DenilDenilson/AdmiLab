from __future__ import annotations


def render_landing_form_html() -> str:
    return """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>AdmiLab</title>
  <style>
    :root { color-scheme: light dark; font-family: Inter, system-ui, sans-serif; }
    body { margin: 0; background: #f7f8f6; color: #18211d; }
    main { max-width: 960px; margin: 0 auto; padding: 32px 20px 48px; }
    header { display: flex; justify-content: space-between; align-items: baseline; }
    h1 { margin: 0; font-size: 32px; letter-spacing: 0; }
    .brand { color: #087443; font-weight: 700; }
    form { display: grid; gap: 18px; margin-top: 28px; }
    fieldset { border: 1px solid #ccd6cf; border-radius: 8px; padding: 16px; }
    label { display: grid; gap: 6px; font-weight: 650; }
    select, button, pre { font: inherit; border-radius: 6px; }
    select { padding: 10px; border: 1px solid #b7c3bb; background: white; }
    button { width: max-content; border: 0; padding: 11px 16px; background: #087443; color: white; }
    .course { display: grid; gap: 10px; padding: 12px 0; border-top: 1px solid #e1e7e3; }
    .course:first-child { border-top: 0; }
    .range { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
    pre { white-space: pre-wrap; background: #18211d; color: #f7f8f6; padding: 16px; }
  </style>
</head>
<body>
  <main>
    <header>
      <h1><span class="brand">AdmiLab</span></h1>
      <span>AdmiLab.pe</span>
    </header>

    <form id="selector">
      <label>Universidad
        <select id="university"></select>
      </label>
      <label>Examen
        <select id="exam"></select>
      </label>
      <fieldset>
        <legend>Cursos y temas</legend>
        <div id="courses"></div>
      </fieldset>
      <button type="submit">Generar codigo</button>
    </form>

    <pre id="result"></pre>
  </main>

  <script>
    const state = { catalog: null, university: null, exam: null };
    const $ = (id) => document.getElementById(id);

    async function loadCatalog() {
      const response = await fetch('/api/catalog');
      state.catalog = await response.json();
      renderUniversities();
    }

    function renderUniversities() {
      const select = $('university');
      select.innerHTML = '';
      for (const university of state.catalog.universities) {
        select.add(new Option(university.label, university.id));
      }
      select.onchange = renderExams;
      renderExams();
    }

    function renderExams() {
      state.university = state.catalog.universities.find(
        (item) => item.id === $('university').value
      );
      const select = $('exam');
      select.innerHTML = '';
      for (const exam of state.university.exams) {
        select.add(new Option(`${exam.label} (${exam.total_questions})`, exam.id));
      }
      select.onchange = renderCourses;
      renderCourses();
    }

    function renderCourses() {
      state.exam = state.university.exams.find((item) => item.id === $('exam').value);
      const root = $('courses');
      root.innerHTML = '';
      for (const course of state.exam.courses) {
        const div = document.createElement('div');
        div.className = 'course';
        div.dataset.course = course.id;
        div.innerHTML = `
          <strong>${course.label} (${course.quota})</strong>
          <label>Modo
            <select class="mode">
              <option value="all_topics">Todos los temas</option>
              <option value="topic_range">Rango de temas</option>
              <option value="explicit_topics">Temas especificos</option>
            </select>
          </label>
          <div class="range">
            <label>Desde <select class="from_topic"></select></label>
            <label>Hasta <select class="to_topic"></select></label>
          </div>
        `;
        for (const topic of course.topics) {
          div.querySelector('.from_topic').add(new Option(topic.label, topic.id));
          div.querySelector('.to_topic').add(new Option(topic.label, topic.id));
        }
        root.appendChild(div);
      }
    }

    function selectionPayload() {
      return {
        university: state.university.id,
        exam_type: state.exam.id,
        course_selections: [...document.querySelectorAll('.course')].map((node) => {
          const mode = node.querySelector('.mode').value;
          const payload = { course: node.dataset.course, mode };
          if (mode === 'topic_range') {
            payload.from_topic = node.querySelector('.from_topic').value;
            payload.to_topic = node.querySelector('.to_topic').value;
          }
          if (mode === 'explicit_topics') {
            payload.topics = [node.querySelector('.from_topic').value];
          }
          return payload;
        }),
      };
    }

    $('selector').addEventListener('submit', async (event) => {
      event.preventDefault();
      const encoded = await fetch('/api/codes/encode', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(selectionPayload()),
      }).then((response) => response.json());
      const preview = await fetch(encoded.preview_url).then((response) => response.json());
      $('result').textContent = JSON.stringify({ code: encoded.code, preview }, null, 2);
    });

    loadCatalog().catch((error) => { $('result').textContent = String(error); });
  </script>
</body>
</html>
"""
