from __future__ import annotations


def render_landing_form_html() -> str:
    return """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>AdmiLab | Simulacros personalizados por temas</title>
  <style>
    :root {
      --bg: #f6f8f5;
      --surface: #ffffff;
      --surface-soft: #eef3ee;
      --text: #16211c;
      --muted: #5f6e66;
      --line: #d6dfd8;
      --line-strong: #aebeb3;
      --green: #0b6b45;
      --green-strong: #074d33;
      --green-soft: #dcebe2;
      --warning: #8a5a00;
      --error: #9d2525;
      --error-soft: #f8e7e7;
      --success-soft: #e4f2ea;
      --shadow: 0 18px 45px rgba(22, 33, 28, 0.08);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    * { box-sizing: border-box; }

    html { scroll-behavior: smooth; }

    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-size: 16px;
      line-height: 1.5;
    }

    a { color: var(--green); }

    main {
      width: min(1120px, 100%);
      margin: 0 auto;
      padding: 24px 18px 48px;
    }

    .topbar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      margin-bottom: 36px;
    }

    .brand {
      color: var(--green);
      font-size: 24px;
      font-weight: 800;
      letter-spacing: 0;
    }

    .topbar-note {
      color: var(--muted);
      font-size: 14px;
      text-align: right;
    }

    .hero {
      display: grid;
      gap: 24px;
      margin-bottom: 34px;
    }

    .eyebrow {
      margin: 0 0 10px;
      color: var(--green);
      font-size: 13px;
      font-weight: 800;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    h1,
    h2,
    h3,
    p { margin-top: 0; }

    h1 {
      max-width: 760px;
      margin-bottom: 16px;
      font-size: clamp(38px, 9vw, 68px);
      line-height: 0.98;
      letter-spacing: 0;
    }

    h2 {
      margin-bottom: 14px;
      font-size: 26px;
      line-height: 1.15;
      letter-spacing: 0;
    }

    h3 {
      margin-bottom: 8px;
      font-size: 18px;
      line-height: 1.25;
      letter-spacing: 0;
    }

    .lede {
      max-width: 760px;
      margin-bottom: 12px;
      color: #2d3a33;
      font-size: 19px;
    }

    .plain-note {
      max-width: 760px;
      color: var(--muted);
    }

    .hero-side {
      border-left: 4px solid var(--green);
      padding: 14px 0 14px 18px;
      color: #27342e;
    }

    .hero-side p:last-child,
    .workflow p:last-child,
    .result-panel p:last-child,
    .contact p:last-child { margin-bottom: 0; }

    .workflow {
      margin: 0 0 32px;
      padding: 22px 0;
      border-top: 1px solid var(--line);
      border-bottom: 1px solid var(--line);
    }

    .steps {
      display: grid;
      grid-template-columns: 1fr;
      gap: 12px;
      margin: 0;
      padding: 0;
      list-style: none;
    }

    .steps li {
      display: grid;
      grid-template-columns: 34px 1fr;
      gap: 12px;
      align-items: start;
      color: #27342e;
    }

    .step-number {
      display: inline-grid;
      width: 34px;
      height: 34px;
      place-items: center;
      border-radius: 999px;
      background: var(--green-soft);
      color: var(--green-strong);
      font-weight: 800;
    }

    .builder {
      display: grid;
      gap: 24px;
      align-items: start;
      margin-top: 28px;
    }

    .form-surface,
    .result-panel,
    .delivery,
    .contact {
      border: 1px solid var(--line);
      border-radius: 8px;
      background: var(--surface);
      box-shadow: var(--shadow);
    }

    .form-surface {
      padding: 20px;
    }

    .result-panel,
    .delivery,
    .contact {
      padding: 18px;
    }

    form {
      display: grid;
      gap: 18px;
    }

    label,
    .label-text {
      display: grid;
      gap: 6px;
      font-weight: 700;
    }

    .field-help {
      margin: 6px 0 0;
      color: var(--muted);
      font-size: 14px;
      font-weight: 400;
    }

    select,
    button,
    .summary-button {
      font: inherit;
    }

    select {
      width: 100%;
      min-height: 44px;
      border: 1px solid var(--line-strong);
      border-radius: 6px;
      background: #fff;
      color: var(--text);
      padding: 9px 10px;
    }

    select:disabled {
      color: #7c8981;
      background: #f2f5f2;
    }

    fieldset {
      min-width: 0;
      margin: 0;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 16px;
    }

    legend {
      padding: 0 8px;
      font-weight: 800;
    }

    button {
      min-height: 44px;
      border: 0;
      border-radius: 6px;
      padding: 10px 15px;
      background: var(--green);
      color: #fff;
      cursor: pointer;
      font-weight: 800;
    }

    button:hover { background: var(--green-strong); }

    button:disabled {
      cursor: not-allowed;
      background: #9db2a5;
    }

    .button-secondary {
      border: 1px solid var(--line-strong);
      background: #fff;
      color: var(--green-strong);
    }

    .button-secondary:hover {
      background: var(--surface-soft);
    }

    :focus-visible {
      outline: 3px solid #f0b429;
      outline-offset: 3px;
    }

    .state {
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 10px 12px;
      background: var(--surface-soft);
      color: #304039;
      font-weight: 650;
    }

    .state[data-kind="loading"] { color: var(--green-strong); }
    .state[data-kind="ready"],
    .state[data-kind="success"] { background: var(--success-soft); }
    .state[data-kind="empty"],
    .state[data-kind="warning"] { color: var(--warning); }
    .state[data-kind="error"] {
      border-color: #edb7b7;
      background: var(--error-soft);
      color: var(--error);
    }

    .course-list {
      display: grid;
      gap: 0;
      margin-top: 12px;
    }

    .course {
      display: grid;
      gap: 14px;
      padding: 16px 0;
      border-top: 1px solid var(--line);
    }

    .course:first-child {
      padding-top: 4px;
      border-top: 0;
    }

    .course-header {
      display: grid;
      gap: 4px;
    }

    .course-title {
      font-size: 18px;
      font-weight: 800;
    }

    .course-meta {
      color: var(--muted);
      font-size: 14px;
    }

    .mode-controls {
      display: grid;
      gap: 12px;
    }

    .range-controls {
      display: grid;
      grid-template-columns: 1fr;
      gap: 12px;
    }

    .topic-picker[hidden],
    .range-controls[hidden],
    .preview-block[hidden],
    .generated-block[hidden],
    .copy-note[hidden] {
      display: none;
    }

    details.topic-picker {
      border: 1px solid var(--line);
      border-radius: 6px;
      background: #fbfcfb;
    }

    details.topic-picker summary {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      min-height: 44px;
      padding: 10px 12px;
      cursor: pointer;
      color: var(--green-strong);
      font-weight: 800;
      list-style: none;
    }

    details.topic-picker summary::-webkit-details-marker { display: none; }

    .topic-summary {
      color: var(--muted);
      font-size: 14px;
      font-weight: 700;
      text-align: right;
    }

    .topic-options {
      display: grid;
      max-height: 260px;
      overflow: auto;
      border-top: 1px solid var(--line);
      padding: 8px;
    }

    .topic-option {
      display: grid;
      grid-template-columns: 20px 1fr;
      gap: 9px;
      align-items: start;
      padding: 8px;
      border-radius: 6px;
      font-weight: 600;
    }

    .topic-option:hover {
      background: var(--surface-soft);
    }

    .topic-option input {
      width: 18px;
      height: 18px;
      margin: 2px 0 0;
      accent-color: var(--green);
    }

    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }

    .result-panel {
      display: grid;
      gap: 16px;
    }

    .generated-code {
      display: block;
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 6px;
      background: #17231d;
      color: #f7fbf8;
      padding: 14px;
      overflow-wrap: anywhere;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 14px;
      line-height: 1.45;
      user-select: all;
    }

    .preview-block {
      display: grid;
      gap: 12px;
    }

    .summary-list {
      display: grid;
      gap: 10px;
      margin: 0;
      padding: 0;
      list-style: none;
    }

    .summary-list li {
      border-top: 1px solid var(--line);
      padding-top: 10px;
    }

    .summary-list li:first-child {
      border-top: 0;
      padding-top: 0;
    }

    .summary-label {
      display: block;
      color: var(--muted);
      font-size: 13px;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.06em;
    }

    .summary-value {
      display: block;
      margin-top: 2px;
      color: #213029;
      overflow-wrap: anywhere;
    }

    .warning-list {
      margin: 0;
      padding-left: 18px;
      color: var(--warning);
    }

    .delivery,
    .contact {
      margin-top: 24px;
    }

    .delivery {
      background: #fbfcfb;
    }

    .copy-note {
      color: var(--muted);
      font-size: 14px;
    }

    .muted {
      color: var(--muted);
    }

    .sr-only {
      position: absolute;
      width: 1px;
      height: 1px;
      padding: 0;
      margin: -1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
      white-space: nowrap;
      border: 0;
    }

    @media (min-width: 720px) {
      main { padding: 32px 28px 60px; }

      .hero {
        grid-template-columns: minmax(0, 1fr) 310px;
        align-items: end;
      }

      .steps {
        grid-template-columns: repeat(4, minmax(0, 1fr));
      }

      .steps li {
        grid-template-columns: 34px minmax(0, 1fr);
      }

      .builder {
        grid-template-columns: minmax(0, 1.18fr) minmax(320px, 0.82fr);
      }

      .form-surface { padding: 24px; }

      .range-controls {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
    }
  </style>
</head>
<body>
  <main>
    <div class="topbar" aria-label="Identidad del sitio">
      <div class="brand">AdmiLab</div>
      <div class="topbar-note">MVP publico de seleccion academica</div>
    </div>

    <header class="hero">
      <div>
        <p class="eyebrow">AdmiLab</p>
        <h1>Simulacros personalizados por temas para admision.</h1>
        <p class="lede">Elige universidad, tipo de examen y temas que ya estudiaste. AdmiLab genera un codigo academico compacto para preparar tu simulacro en PDF desde el canal de entrega.</p>
        <p class="plain-note">AdmiLab no es un quiz online: el entregable principal es un PDF de practica. El codigo de esta pagina representa solo tu seleccion academica.</p>
      </div>
      <aside class="hero-side" aria-label="Aclaracion sobre codigos y creditos">
        <h2>Codigo academico</h2>
        <p>No es cupon, no es permiso de pago y no consume creditos. Los creditos de bienvenida se usaran en el canal de generacion cuando corresponda; esta landing solo prepara la seleccion.</p>
      </aside>
    </header>

    <section class="workflow" aria-labelledby="workflow-title">
      <h2 id="workflow-title">Como funciona</h2>
      <ol class="steps">
        <li><span class="step-number">1</span><span>Elige tu universidad y examen.</span></li>
        <li><span class="step-number">2</span><span>Selecciona cursos y temas.</span></li>
        <li><span class="step-number">3</span><span>Copia tu codigo academico.</span></li>
        <li><span class="step-number">4</span><span>Usalo en Telegram cuando el bot este disponible.</span></li>
      </ol>
    </section>

    <section class="builder" aria-labelledby="builder-title">
      <div class="form-surface">
        <h2 id="builder-title">Arma tu seleccion</h2>
        <p class="plain-note">Las opciones se cargan desde el catalogo publico de AdmiLab. No se muestran preguntas individuales ni datos internos del banco.</p>

        <form id="academic-form" novalidate>
          <div id="catalog-state" class="state" data-kind="loading" role="status" aria-live="polite">Cargando catalogo academico...</div>

          <label for="university">Universidad
            <select id="university" name="university" disabled>
              <option value="">Cargando universidades...</option>
            </select>
          </label>

          <label for="exam">Examen
            <select id="exam" name="exam_type" disabled>
              <option value="">Selecciona una universidad primero</option>
            </select>
          </label>

          <fieldset id="courses-fieldset" disabled>
            <legend>Cursos y temas</legend>
            <p class="field-help">Cada curso conserva la cuota definida para el examen. Ajusta si quieres todos los temas, un rango o temas especificos. La opcion de temas especificos abre una lista desplegable de multiseleccion con checkboxes.</p>
            <div id="courses-root" class="course-list"></div>
          </fieldset>

          <div class="actions">
            <button id="generate-button" type="submit" disabled>Generar codigo academico</button>
            <button id="retry-catalog-button" class="button-secondary" type="button" hidden>Reintentar catalogo</button>
          </div>
        </form>
      </div>

      <section class="result-panel" aria-labelledby="result-title">
        <h2 id="result-title">Codigo y resumen</h2>
        <div id="result-state" class="state" data-kind="empty" role="status" aria-live="polite">Completa la seleccion para generar un codigo academico.</div>

        <div id="generated-block" class="generated-block" hidden>
          <span class="summary-label">Codigo generado</span>
          <code id="generated-code" class="generated-code" tabindex="0"></code>
          <div class="actions">
            <button id="copy-code-button" type="button" class="button-secondary" disabled>Copiar codigo</button>
          </div>
          <p id="copy-code-note" class="copy-note" aria-live="polite" hidden></p>
        </div>

        <div id="preview-block" class="preview-block" hidden>
          <h3>Resumen academico</h3>
          <div id="preview-root"></div>
        </div>
      </section>
    </section>

    <section class="delivery" aria-labelledby="delivery-title">
      <h2 id="delivery-title">Telegram</h2>
      <p id="delivery-copy">El bot de Telegram todavia no esta anunciado como canal listo. Por ahora, copia y guarda tu codigo academico para usarlo cuando el canal de entrega este disponible.</p>
      <div class="actions">
        <button id="copy-instructions-button" class="button-secondary" type="button" disabled>Copiar instrucciones</button>
      </div>
      <p id="copy-instructions-note" class="copy-note" aria-live="polite" hidden></p>
    </section>

    <section class="contact" aria-labelledby="contact-title">
      <h2 id="contact-title">Contacto u observaciones</h2>
      <p>Si notas un problema en la landing o en el catalogo, escribe una observacion breve a <a href="mailto:contacto@admilab.pe?subject=Observacion%20AdmiLab">contacto@admilab.pe</a>. Esta pagina no envia feedback por API ni solicita datos personales.</p>
    </section>
  </main>

  <script>
    const state = {
      catalog: null,
      universities: [],
      university: null,
      exam: null,
      lastPayload: null,
      lastCode: null,
    };

    const endpoints = {
      catalog: '/api/catalog',
      encode: '/api/codes/encode',
    };

    const modeLabels = {
      all_topics: 'Todos los temas',
      topic_range: 'Rango de temas',
      explicit_topics: 'Temas especificos',
    };

    const $ = (id) => document.getElementById(id);
    const list = (value) => Array.isArray(value) ? value : [];
    const text = (value) => typeof value === 'string' ? value.trim() : '';

    function setCatalogState(kind, message) {
      const node = $('catalog-state');
      node.dataset.kind = kind;
      node.textContent = message;
    }

    function setResultState(kind, message) {
      const node = $('result-state');
      node.dataset.kind = kind;
      node.textContent = message;
    }

    function resetGeneratedResult() {
      state.lastPayload = null;
      state.lastCode = null;
      $('generated-block').hidden = true;
      $('preview-block').hidden = true;
      $('preview-root').replaceChildren();
      $('generated-code').textContent = '';
      $('copy-code-button').disabled = true;
      hideCopyNote('copy-code-note');
      updateDelivery(null);
    }

    function option(value, label) {
      return new Option(label || value, value);
    }

    function setSelectPlaceholder(select, label) {
      select.replaceChildren(option('', label));
      select.value = '';
    }

    async function loadCatalog() {
      resetGeneratedResult();
      setFormEnabled(false);
      $('retry-catalog-button').hidden = true;
      setCatalogState('loading', 'Cargando catalogo academico...');
      setSelectPlaceholder($('university'), 'Cargando universidades...');
      setSelectPlaceholder($('exam'), 'Selecciona una universidad primero');
      $('courses-root').replaceChildren();

      try {
        const response = await fetch(endpoints.catalog);
        const payload = await parseJsonResponse(response);
        if (!response.ok) {
          throw new Error(readApiMessage(payload) || 'No se pudo cargar el catalogo publico.');
        }
        state.catalog = payload;
        state.universities = list(payload.universities).filter((item) => item && typeof item === 'object');
        renderUniversities();
      } catch (error) {
        state.catalog = null;
        state.universities = [];
        state.university = null;
        state.exam = null;
        setCatalogState('error', readableError(error, 'No se pudo cargar el catalogo. Intentalo de nuevo.'));
        setSelectPlaceholder($('university'), 'Catalogo no disponible');
        setSelectPlaceholder($('exam'), 'Catalogo no disponible');
        $('retry-catalog-button').hidden = false;
      }
    }

    function setFormEnabled(enabled) {
      $('university').disabled = !enabled;
      $('exam').disabled = !enabled || !state.university;
      $('courses-fieldset').disabled = !enabled || !state.exam;
      $('generate-button').disabled = !enabled || !state.exam;
    }

    function renderUniversities() {
      const select = $('university');
      setSelectPlaceholder(select, 'Selecciona una universidad');
      $('exam').disabled = true;
      setSelectPlaceholder($('exam'), 'Selecciona una universidad primero');
      $('courses-root').replaceChildren();
      state.university = null;
      state.exam = null;

      if (!state.universities.length) {
        select.disabled = true;
        $('courses-fieldset').disabled = true;
        $('generate-button').disabled = true;
        $('retry-catalog-button').hidden = false;
        setCatalogState('empty', 'Catalogo vacio: no hay universidades publicadas por ahora.');
        return;
      }

      for (const university of state.universities) {
        select.add(option(text(university.id), text(university.label) || text(university.id)));
      }
      select.disabled = false;
      $('courses-fieldset').disabled = true;
      $('generate-button').disabled = true;
      setCatalogState('ready', 'Catalogo listo. Selecciona universidad y examen.');
    }

    function handleUniversityChange() {
      resetGeneratedResult();
      const selectedId = $('university').value;
      state.university = state.universities.find((item) => text(item.id) === selectedId) || null;
      state.exam = null;
      renderExams();
    }

    function renderExams() {
      const select = $('exam');
      setSelectPlaceholder(select, 'Selecciona un tipo de examen');
      $('courses-root').replaceChildren();
      $('courses-fieldset').disabled = true;
      $('generate-button').disabled = true;

      if (!state.university) {
        select.disabled = true;
        setCatalogState('ready', 'Selecciona universidad y examen.');
        return;
      }

      const exams = list(state.university.exams).filter((item) => item && typeof item === 'object');
      if (!exams.length) {
        select.disabled = true;
        setCatalogState('empty', 'Universidad sin examenes: no hay examenes disponibles para esta universidad.');
        return;
      }

      for (const exam of exams) {
        const total = Number.isFinite(exam.total_questions) ? `, ${exam.total_questions} preguntas` : '';
        select.add(option(text(exam.id), `${text(exam.label) || text(exam.id)}${total}`));
      }
      select.disabled = false;
      setCatalogState('ready', 'Selecciona el examen y ajusta los temas por curso.');
    }

    function handleExamChange() {
      resetGeneratedResult();
      const selectedId = $('exam').value;
      const exams = state.university ? list(state.university.exams) : [];
      state.exam = exams.find((item) => text(item.id) === selectedId) || null;
      renderCourses();
    }

    function renderCourses() {
      const root = $('courses-root');
      root.replaceChildren();
      $('courses-fieldset').disabled = true;
      $('generate-button').disabled = true;

      if (!state.exam) {
        setCatalogState('ready', 'Selecciona un tipo de examen para ver cursos y temas.');
        return;
      }

      const courses = list(state.exam.courses).filter((item) => item && typeof item === 'object');
      if (!courses.length) {
        setCatalogState('empty', 'Este examen no tiene cursos publicados en el catalogo.');
        return;
      }

      for (const course of courses) {
        root.appendChild(renderCourse(course));
      }

      $('courses-fieldset').disabled = false;
      $('generate-button').disabled = false;
      setCatalogState('ready', 'Formulario listo. Puedes generar tu codigo academico.');
    }

    function renderCourse(course) {
      const courseId = text(course.id);
      const topics = list(course.topics).filter((item) => item && typeof item === 'object');
      const node = document.createElement('section');
      node.className = 'course';
      node.dataset.course = courseId;

      const header = document.createElement('div');
      header.className = 'course-header';

      const title = document.createElement('div');
      title.className = 'course-title';
      title.textContent = text(course.label) || courseId;

      const meta = document.createElement('div');
      meta.className = 'course-meta';
      const quota = Number.isFinite(course.quota) ? `${course.quota} preguntas` : 'cuota del perfil';
      meta.textContent = `${quota} | ${topics.length} temas disponibles`;
      header.append(title, meta);

      const controls = document.createElement('div');
      controls.className = 'mode-controls';

      const modeLabel = document.createElement('label');
      modeLabel.htmlFor = `mode-${safeId(courseId)}`;
      modeLabel.textContent = 'Modo de temas';

      const modeSelect = document.createElement('select');
      modeSelect.id = `mode-${safeId(courseId)}`;
      modeSelect.className = 'mode-select';
      modeSelect.name = `mode-${courseId}`;
      for (const mode of ['all_topics', 'topic_range', 'explicit_topics']) {
        const modeOption = option(mode, modeLabels[mode]);
        if (!topics.length && mode !== 'all_topics') {
          modeOption.disabled = true;
        }
        modeSelect.add(modeOption);
      }
      modeLabel.appendChild(modeSelect);

      const rangeControls = document.createElement('div');
      rangeControls.className = 'range-controls';
      rangeControls.hidden = true;

      const fromLabel = document.createElement('label');
      fromLabel.htmlFor = `from-${safeId(courseId)}`;
      fromLabel.textContent = 'Desde';
      const fromSelect = document.createElement('select');
      fromSelect.id = `from-${safeId(courseId)}`;
      fromSelect.className = 'from-topic';
      fromSelect.name = `from_topic-${courseId}`;

      const toLabel = document.createElement('label');
      toLabel.htmlFor = `to-${safeId(courseId)}`;
      toLabel.textContent = 'Hasta';
      const toSelect = document.createElement('select');
      toSelect.id = `to-${safeId(courseId)}`;
      toSelect.className = 'to-topic';
      toSelect.name = `to_topic-${courseId}`;

      for (const topic of topics) {
        fromSelect.add(option(text(topic.id), text(topic.label) || text(topic.id)));
        toSelect.add(option(text(topic.id), text(topic.label) || text(topic.id)));
      }
      if (topics.length) {
        fromSelect.value = text(topics[0].id);
        toSelect.value = text(topics[topics.length - 1].id);
      }
      fromLabel.appendChild(fromSelect);
      toLabel.appendChild(toSelect);
      rangeControls.append(fromLabel, toLabel);

      const picker = renderTopicPicker(courseId, topics);
      controls.append(modeLabel, rangeControls, picker);
      node.append(header, controls);

      modeSelect.addEventListener('change', () => {
        updateCourseControls(node);
        resetGeneratedResult();
      });
      node.addEventListener('change', (event) => {
        if (event.target.matches('input[type="checkbox"], .from-topic, .to-topic')) {
          updateExplicitSummary(node);
          resetGeneratedResult();
        }
      });
      updateCourseControls(node);
      updateExplicitSummary(node);
      return node;
    }

    function renderTopicPicker(courseId, topics) {
      const picker = document.createElement('details');
      picker.className = 'topic-picker';
      picker.hidden = true;

      const summary = document.createElement('summary');
      const label = document.createElement('span');
      label.textContent = 'Elegir temas';
      const compact = document.createElement('span');
      compact.className = 'topic-summary';
      compact.textContent = 'Selecciona temas';
      summary.append(label, compact);

      const options = document.createElement('div');
      options.className = 'topic-options';
      options.setAttribute('role', 'group');
      options.setAttribute('aria-label', `Temas de ${courseId}`);

      if (!topics.length) {
        const empty = document.createElement('p');
        empty.className = 'muted';
        empty.textContent = 'Este curso no tiene temas disponibles en el catalogo.';
        options.appendChild(empty);
      }

      topics.forEach((topic, index) => {
        const topicId = text(topic.id);
        const checkboxId = `topic-${safeId(courseId)}-${index}`;
        const item = document.createElement('label');
        item.className = 'topic-option';
        item.htmlFor = checkboxId;

        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.id = checkboxId;
        checkbox.className = 'topic-checkbox';
        checkbox.name = `topics-${courseId}`;
        checkbox.value = topicId;
        checkbox.dataset.label = text(topic.label) || topicId;

        const label = document.createElement('span');
        label.textContent = text(topic.label) || topicId;
        item.append(checkbox, label);
        options.appendChild(item);
      });

      picker.append(summary, options);
      return picker;
    }

    function updateCourseControls(courseNode) {
      const mode = courseNode.querySelector('.mode-select').value;
      const range = courseNode.querySelector('.range-controls');
      const picker = courseNode.querySelector('.topic-picker');
      const rangeInputs = range.querySelectorAll('select');
      const checkboxes = picker.querySelectorAll('input[type="checkbox"]');

      range.hidden = mode !== 'topic_range';
      picker.hidden = mode !== 'explicit_topics';
      rangeInputs.forEach((input) => { input.disabled = mode !== 'topic_range'; });
      checkboxes.forEach((input) => { input.disabled = mode !== 'explicit_topics'; });
    }

    function updateExplicitSummary(courseNode) {
      const summary = courseNode.querySelector('.topic-summary');
      if (!summary) {
        return;
      }
      const checked = selectedTopicInputs(courseNode);
      if (!checked.length) {
        summary.textContent = 'Selecciona temas';
        return;
      }
      const labels = checked.map((input) => input.dataset.label || input.value);
      summary.textContent = compactTopicSummary(labels);
    }

    function selectedTopicInputs(courseNode) {
      return [...courseNode.querySelectorAll('.topic-checkbox:checked')];
    }

    function compactTopicSummary(labels) {
      if (labels.length <= 2) {
        return labels.join(', ');
      }
      return `${labels.length} temas seleccionados`;
    }

    function buildSelectionPayload() {
      const errors = [];
      if (!state.university) {
        errors.push('Selecciona una universidad.');
      }
      if (!state.exam) {
        errors.push('Selecciona un tipo de examen.');
      }

      const courseSelections = [...document.querySelectorAll('.course')].map((node) => {
        const mode = node.querySelector('.mode-select').value;
        const selection = {
          course: node.dataset.course,
          mode,
        };

        if (mode === 'topic_range') {
          selection.from_topic = node.querySelector('.from-topic').value;
          selection.to_topic = node.querySelector('.to-topic').value;
          if (!selection.from_topic || !selection.to_topic) {
            errors.push(`${courseLabel(node.dataset.course)} necesita rango desde y hasta.`);
          }
        }

        if (mode === 'explicit_topics') {
          selection.topics = selectedTopicInputs(node).map((input) => input.value);
          if (!selection.topics.length) {
            errors.push(`${courseLabel(node.dataset.course)} necesita al menos un tema especifico.`);
          }
        }

        return selection;
      });

      if (!courseSelections.length) {
        errors.push('El examen seleccionado no tiene cursos disponibles.');
      }

      if (errors.length) {
        const error = new Error(errors.join(' '));
        error.validationMessages = errors;
        throw error;
      }

      return {
        university: text(state.university.id),
        exam_type: text(state.exam.id),
        course_selections: courseSelections,
      };
    }

    async function handleSubmit(event) {
      event.preventDefault();
      hideCopyNote('copy-code-note');
      $('preview-block').hidden = true;
      $('preview-root').replaceChildren();

      let payload;
      try {
        payload = buildSelectionPayload();
      } catch (error) {
        renderValidationErrors(error.validationMessages || [readableError(error, 'Revisa la seleccion.')]);
        return;
      }

      state.lastPayload = payload;
      state.lastCode = null;
      $('generated-block').hidden = true;
      $('generated-code').textContent = '';
      $('copy-code-button').disabled = true;
      updateDelivery(null);
      $('generate-button').disabled = true;
      setResultState('loading', 'Generando codigo academico...');

      try {
        const response = await fetch(endpoints.encode, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        });
        const encoded = await parseJsonResponse(response);
        if (!response.ok) {
          throw new Error(readApiMessage(encoded) || 'No se pudo generar el codigo con esa seleccion.');
        }

        const code = text(encoded.code);
        if (!code) {
          throw new Error('La API no devolvio un codigo academico.');
        }

        state.lastCode = code;
        showGeneratedCode(code);
        setResultState('success', 'Codigo generado. Copialo y guardalo para el canal de entrega.');
        updateDelivery(code);

        if (isSafePreviewUrl(encoded.preview_url)) {
          await loadPreview(encoded.preview_url, payload);
        } else {
          renderLocalSummary(payload, 'La API no devolvio preview publico. Se muestra un resumen local.');
        }
      } catch (error) {
        state.lastCode = null;
        setResultState('error', readableError(error, 'No se pudo generar el codigo. Revisa la seleccion e intentalo de nuevo.'));
      } finally {
        $('generate-button').disabled = !state.exam;
      }
    }

    function renderValidationErrors(messages) {
      setResultState('error', 'Revisa la seleccion antes de generar el codigo.');
      $('generated-block').hidden = true;
      $('preview-block').hidden = false;
      const root = $('preview-root');
      root.replaceChildren();
      const listNode = document.createElement('ul');
      listNode.className = 'warning-list';
      for (const message of messages) {
        const item = document.createElement('li');
        item.textContent = message;
        listNode.appendChild(item);
      }
      root.appendChild(listNode);
    }

    function showGeneratedCode(code) {
      $('generated-code').textContent = code;
      $('generated-block').hidden = false;
      $('copy-code-button').disabled = false;
    }

    async function loadPreview(preview_url, payload) {
      try {
        setResultState('loading', 'Codigo generado. Preparando resumen...');
        const response = await fetch(preview_url);
        const preview = await parseJsonResponse(response);
        if (!response.ok || preview.ok === false) {
          renderLocalSummary(payload, 'No se pudo cargar preview publico. Se muestra un resumen local.');
          return;
        }
        renderPreview(preview);
        setResultState('success', 'Codigo generado con resumen academico.');
      } catch (error) {
        renderLocalSummary(payload, 'No se pudo cargar preview publico. Se muestra un resumen local.');
      }
    }

    function renderPreview(preview) {
      $('preview-block').hidden = false;
      const root = $('preview-root');
      root.replaceChildren();

      const listNode = document.createElement('ul');
      listNode.className = 'summary-list';
      appendSummaryItem(listNode, 'Universidad', preview.university && preview.university.label);
      appendSummaryItem(listNode, 'Examen', preview.exam && preview.exam.label);
      if (Number.isFinite(preview.total_questions)) {
        appendSummaryItem(listNode, 'Formato', `${preview.total_questions} preguntas segun el perfil del examen`);
      }

      for (const course of list(preview.courses)) {
        const parts = [
          modeLabels[course.mode] || course.mode,
          Number.isFinite(course.quota) ? `${course.quota} preguntas` : '',
          previewTopicText(course),
        ].filter(Boolean);
        appendSummaryItem(listNode, text(course.label) || 'Curso', parts.join(' | '));
      }

      root.appendChild(listNode);
      renderPreviewWarnings(root, preview.warnings);
    }

    function renderLocalSummary(payload, note) {
      $('preview-block').hidden = false;
      const root = $('preview-root');
      root.replaceChildren();

      const listNode = document.createElement('ul');
      listNode.className = 'summary-list';
      appendSummaryItem(listNode, 'Universidad', state.university && (text(state.university.label) || text(state.university.id)));
      appendSummaryItem(listNode, 'Examen', state.exam && (text(state.exam.label) || text(state.exam.id)));
      if (Number.isFinite(state.exam && state.exam.total_questions)) {
        appendSummaryItem(listNode, 'Formato', `${state.exam.total_questions} preguntas segun el perfil del examen`);
      }

      for (const selection of payload.course_selections) {
        appendSummaryItem(listNode, courseLabel(selection.course), localSelectionText(selection));
      }

      root.appendChild(listNode);
      if (note) {
        const warning = document.createElement('p');
        warning.className = 'muted';
        warning.textContent = note;
        root.appendChild(warning);
      }
      setResultState('success', 'Codigo generado con resumen local.');
    }

    function appendSummaryItem(listNode, label, value) {
      const item = document.createElement('li');
      const labelNode = document.createElement('span');
      labelNode.className = 'summary-label';
      labelNode.textContent = label;
      const valueNode = document.createElement('span');
      valueNode.className = 'summary-value';
      valueNode.textContent = text(value) || 'No disponible';
      item.append(labelNode, valueNode);
      listNode.appendChild(item);
    }

    function renderPreviewWarnings(root, warnings) {
      const messages = list(warnings)
        .map((warning) => readableWarning(warning))
        .filter(Boolean);
      if (!messages.length) {
        return;
      }
      const title = document.createElement('p');
      title.className = 'muted';
      title.textContent = 'Advertencias del preview:';
      const listNode = document.createElement('ul');
      listNode.className = 'warning-list';
      for (const message of messages.slice(0, 4)) {
        const item = document.createElement('li');
        item.textContent = message;
        listNode.appendChild(item);
      }
      root.append(title, listNode);
    }

    function previewTopicText(course) {
      const labels = list(course.topics)
        .map((topic) => text(topic.label))
        .filter(Boolean);
      if (!labels.length) {
        return '';
      }
      return topicSummaryText(labels);
    }

    function localSelectionText(selection) {
      if (selection.mode === 'all_topics') {
        return modeLabels.all_topics;
      }
      if (selection.mode === 'topic_range') {
        return `${modeLabels.topic_range}: ${topicLabel(selection.course, selection.from_topic)} a ${topicLabel(selection.course, selection.to_topic)}`;
      }
      if (selection.mode === 'explicit_topics') {
        return `${modeLabels.explicit_topics}: ${topicSummaryText(selection.topics.map((topicId) => topicLabel(selection.course, topicId)))}`;
      }
      return modeLabels[selection.mode] || selection.mode;
    }

    function topicSummaryText(labels) {
      const clean = labels.map(text).filter(Boolean);
      if (clean.length <= 3) {
        return clean.join(', ');
      }
      return `${clean.slice(0, 3).join(', ')} y ${clean.length - 3} temas mas`;
    }

    function courseLabel(courseId) {
      const course = currentCourses().find((item) => text(item.id) === courseId);
      return course ? text(course.label) || courseId : courseId;
    }

    function topicLabel(courseId, topicId) {
      const course = currentCourses().find((item) => text(item.id) === courseId);
      const topic = course ? list(course.topics).find((item) => text(item.id) === topicId) : null;
      return topic ? text(topic.label) || topicId : topicId;
    }

    function currentCourses() {
      return state.exam ? list(state.exam.courses) : [];
    }

    function updateDelivery(code) {
      const copy = $('delivery-copy');
      const button = $('copy-instructions-button');
      hideCopyNote('copy-instructions-note');
      if (!code) {
        copy.textContent = 'El bot de Telegram todavia no esta anunciado como canal listo. Por ahora, copia y guarda tu codigo academico para usarlo cuando el canal de entrega este disponible.';
        button.disabled = true;
        return;
      }
      copy.textContent = 'Tu codigo esta listo. Guardalo para enviarlo por Telegram cuando el bot este disponible; la generacion del PDF y el consumo de creditos ocurriran en ese canal, no en esta landing.';
      button.disabled = false;
    }

    function deliveryInstructions() {
      if (!state.lastCode) {
        return '';
      }
      return `Codigo academico AdmiLab: ${state.lastCode}\\nUsalo en Telegram cuando el bot este disponible para pedir tu simulacro PDF. Este codigo no es cupon y no consume creditos por si solo.`;
    }

    async function copyCode() {
      if (!state.lastCode) {
        return;
      }
      await copyText(state.lastCode, 'copy-code-note', 'Codigo copiado.', 'No se pudo copiar automaticamente. Selecciona el codigo y copialo manualmente.');
    }

    async function copyInstructions() {
      const instructions = deliveryInstructions();
      if (!instructions) {
        return;
      }
      await copyText(instructions, 'copy-instructions-note', 'Instrucciones copiadas.', 'No se pudo copiar automaticamente. Copia el codigo manualmente.');
    }

    async function copyText(value, noteId, successMessage, failureMessage) {
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(value);
        } else {
          fallbackCopy(value);
        }
        showCopyNote(noteId, successMessage);
      } catch (error) {
        showCopyNote(noteId, failureMessage);
        $('generated-code').focus();
      }
    }

    function fallbackCopy(value) {
      const area = document.createElement('textarea');
      area.value = value;
      area.setAttribute('readonly', '');
      area.style.position = 'fixed';
      area.style.top = '-1000px';
      area.style.left = '-1000px';
      document.body.appendChild(area);
      area.focus();
      area.select();
      const copied = document.execCommand && document.execCommand('copy');
      area.remove();
      if (!copied) {
        throw new Error('copy_failed');
      }
    }

    function showCopyNote(id, message) {
      const node = $(id);
      node.hidden = false;
      node.textContent = message;
    }

    function hideCopyNote(id) {
      const node = $(id);
      node.hidden = true;
      node.textContent = '';
    }

    async function parseJsonResponse(response) {
      const raw = await response.text();
      if (!raw) {
        return {};
      }
      try {
        return JSON.parse(raw);
      } catch (error) {
        return {};
      }
    }

    function readApiMessage(payload) {
      if (!payload || typeof payload !== 'object') {
        return '';
      }
      const detail = payload.detail;
      if (typeof detail === 'string') {
        return detail;
      }
      if (detail && typeof detail === 'object') {
        return text(detail.message) || text(detail.code);
      }
      return text(payload.message);
    }

    function readableWarning(warning) {
      if (!warning || typeof warning !== 'object') {
        return '';
      }
      return sanitizeMessage(text(warning.message) || text(warning.code));
    }

    function readableError(error, fallback) {
      return sanitizeMessage(error && error.message) || fallback;
    }

    function sanitizeMessage(message) {
      const firstLine = text(message).split('\\n')[0].trim();
      const internalMarker = 'trace' + 'back';
      const markerIndex = firstLine.toLowerCase().indexOf(internalMarker);
      const clean = markerIndex >= 0 ? firstLine.slice(0, markerIndex).trim() : firstLine;
      if (!clean) {
        return '';
      }
      return clean.length > 180 ? `${clean.slice(0, 177)}...` : clean;
    }

    function isSafePreviewUrl(value) {
      const url = text(value);
      const previewPrefix = `${endpoints.encode.slice(0, endpoints.encode.lastIndexOf('/'))}/`;
      return url.startsWith(previewPrefix) && url.endsWith('/preview') && !url.includes('..');
    }

    function safeId(value) {
      return String(value || 'item').replace(/[^a-zA-Z0-9_-]/g, '-');
    }

    $('university').addEventListener('change', handleUniversityChange);
    $('exam').addEventListener('change', handleExamChange);
    $('academic-form').addEventListener('submit', handleSubmit);
    $('retry-catalog-button').addEventListener('click', loadCatalog);
    $('copy-code-button').addEventListener('click', copyCode);
    $('copy-instructions-button').addEventListener('click', copyInstructions);

    loadCatalog();
  </script>
</body>
</html>
"""
