# Tests for AdmiLab Specs

These tests are contracts for the MVP pipeline. They use only Python's standard
`unittest` runner and generate tiny ZIP/image fixtures at runtime.

Run from the project root:

```bash
python -m unittest discover -s tests
```

## 001-import-chatgpt-package

The expected public API is:

```python
from admilab.imports.package_importer import import_chatgpt_package

report = import_chatgpt_package(
    zip_path,
    data_dir=tmp_data_dir,
    taxonomy_path=tmp_taxonomy_path,
    import_id="test-import",
)
```

`report` may be a plain dict, a dataclass, or an object with `to_dict()`. The
persisted report must be written to
`data/imports/extracted/<import_id>/import_report.json`.

Coverage by area:

- ZIP safety: dangerous absolute, parent-directory, normalized escape, and
  backslash paths are rejected before extraction.
- `questions.json`: missing file, invalid JSON, empty questions, duplicate
  `external_id`, and missing required question fields.
- Images: valid PNG hash/copy, missing image, and corrupt image handling.
- Taxonomy: absent taxonomy warning, valid classification, and invalid
  classification warning/flag.
- Orchestrator/storage: partial success, candidates forced to `pending`, report
  serialization, output layout, optional `source.pdf`/`notes.md`, and no writes
  to `data/approved/`.

## 002-human-review

The human-review tests are API contracts for the non-Streamlit core of the review
feature. They intentionally avoid depending on Streamlit so the review workflow
can be validated with small filesystem fixtures.

Expected public modules:

```python
admilab.review.review_models
admilab.review.candidate_loader
admilab.review.taxonomy_options
admilab.review.review_validator
admilab.review.review_storage
admilab.review.image_replacement
admilab.review.review_report
```

Coverage by area:

- Models: review statuses, `ReviewedCandidate`, image replacement events, and
  `ReviewReport` JSON serialization.
- Loading: import listing, `candidates.json` loading, invalid JSON reporting,
  missing original image reporting, and merge with existing reviews.
- Taxonomy: course/topic/subtopic/difficulty options derived only from
  `taxonomy/uni.yaml`, with empty options when taxonomy is absent.
- Validation: approval requires taxonomy-valid fields and readable current
  image; `rejected` and `needs_fix` allow incomplete classification;
  `correct_answer: null` is allowed but visible.
- Persistence: writes only under `data/reviewed/<import_id>/`, preserves
  `data/candidates/`, writes `reviewed_candidates.json` and
  `review_report.json`, and never writes approved-bank files.
- Image replacement: validates readable images, copies replacements into the
  reviewed images directory, records traceability, and rejects corrupt uploads.

Automated tests do not exercise the interactive Streamlit runtime. Keep UI
coverage manual unless a behavior can be tested through the pure review modules.

Manual Streamlit verification for T009/T012:

```bash
venv/bin/streamlit run src/admilab/workbench/app.py
```

- Start from the project root with a small import under
  `data/candidates/<import_id>/`.
- Open the `Revisar` view.
- Confirm the app lists only imports with `candidates.json` and lets the reviewer
  open one import.
- Confirm the question selector identifies records by `candidate_id`,
  `external_id`, and original question number when available.
- Confirm the main view shows the full current image, not only OCR or helper
  text.
- Confirm metadata, flags, validation errors/warnings, confidence fields,
  classification reason, and `license_status` are visible to the reviewer.
- Confirm editable fields include `course`, `topic`, `subtopic`, `difficulty`,
  `correct_answer`, and `review_notes`.
- Confirm topic options change after selecting a course, and subtopic options
  change after selecting a topic.
- Confirm missing or invalid taxonomy is visible and blocks approval.
- Confirm invalid approval attempts show validation errors before persistence.
- Save one candidate as `approved`, one as `rejected`, and one as `needs_fix`;
  then reload the app and confirm those decisions persist.
- Replace an image with a valid file and confirm the displayed image changes,
  the replacement is copied under `data/reviewed/<import_id>/images/`, and
  traceability records the original path, previous path, new path, reviewer, and
  reason.
- Try an invalid replacement image and confirm it is rejected without changing
  `current_image_path`.
- Review `data/reviewed/<import_id>/reviewed_candidates.json` and
  `review_report.json` for stable JSON, updated counts, `reviewed_at`, and
  `reviewed_by`.
- Confirm `data/candidates/` remains unchanged and no files are written under
  `data/approved/`.
- Confirm the app does not expose PDF generation, Telegram, credits, payments,
  B2B workflows, or approved-bank insertion.

## 003-question-bank

The first bank contracts cover T002 model/report serialization, T003 reviewed
candidate loading, T004 SQLite schema initialization, and T005 approved-candidate
validation, T006 approved-image storage, T007 initial sync, T008 idempotent
updates/deactivation, T009 active-bank queries, T010 counts/filter options,
T011 import report JSON plus `bank_imports` persistence, and T012 local CLI
contracts. T013 has a focused integration contract for reviewed sync, approved
SQLite rows, query filters, idempotent re-sync, deactivation, and preservation
of `data/candidates/` plus `data/reviewed/`.
T014 is treated as an audit/closure checklist over the existing contracts; it
does not add a separate runtime feature.

## 004-exam-pdf-generation

The initial exam contracts cover T001 preparation: `admilab.exams` is importable,
the package avoids legacy generation aliases/root CLI exports, and `requirements.txt`
declares PyMuPDF. T002 covers JSON-ready serialization for generation requests,
filters, selected questions, reports, manifests, and exam messages. T003 covers
request validation, normalization, local limits, text sanitization, and rejection
of exact question-ID selectors. T004 covers the exam question pool over the
approved bank, including filters and exclusion of restricted licenses. T005
covers deterministic question selection, duplicate suppression, insufficient
availability, and local positions. T006 covers selected-image validation for
valid, missing, nonexistent, and corrupt image paths without creating PDFs. T007
covers generation identity and output folder/path preparation without writing
`exam.pdf` or `manifest.json`. T008 covers base PDF creation/openability, cover
metadata, alias/watermark text, and avoiding internal path/question-ID leaks.
T009 covers rendering selected question images into the PDF, local numbering,
different image sizes, hidden internal IDs/paths, and invalid-image failures.
T010 covers optional answer-key rendering, local answer numbering, `sin clave`
for missing answers, and no internal IDs/paths in the key.
T011 covers writing the internal manifest JSON with stable serialization,
selected-question traceability, status/messages, and no PDF creation.
T012 covers the local generation orchestrator over a temporary SQLite bank,
including successful PDF/manifest creation, clean failures, and read-only bank use.
T013 covers the local generator CLI, core arguments, summary/exit behavior,
module help under warnings-as-errors, and avoiding Streamlit/server startup.
T014 covers focused end-to-end PDF generation with active/inactive/restricted
bank rows, manifest/PDF checks, insufficient availability, and read-only bank use.
T015 audits anti-extraction guardrails: exact-ID selectors, local count limits,
public PDF redaction, and internal manifest traceability.
T016 is treated as a closure audit over the existing PDF generation contracts;
it does not add a separate runtime feature.

## 004b-internal-streamlit-workbench

The first workbench contracts cover T003 settings/path helpers, T004 compact
status summaries, T005 safe ZIP upload helpers, T006 import orchestration from
the workbench, T009 approved bank sync orchestration, and T010-T012 exam
filters/PDF generation from the workbench. They intentionally avoid importing
Streamlit.

Expected public modules:

```python
admilab.workbench.settings
admilab.workbench.uploads
admilab.workbench.actions
admilab.workbench.summaries
```

Coverage by area:

- Settings: project defaults for `data`, `taxonomy/uni.yaml`, and
  `data/approved/question_bank.sqlite`; normalization of strings/path objects;
  local DB filenames resolved under `data/approved/`; unsafe `data_dir` values
  rejected.
- Safe identifiers: `import_id` and `generation_id` style values reject blanks,
  separators, and `..`.
- Uploads: `.zip` filenames are sanitized; non-ZIP, empty, ambiguous, or
  path-like names are rejected; uploaded bytes are saved only under
  `data/imports/packages/_workbench_uploads/` and are not extracted by the UI
  helper.
- Summaries: generated PDF artifacts are summarized compactly by generation
  folder/path metadata without exposing bank question IDs or selected-question
  lists.
- Import action: `import_uploaded_zip(upload, settings, ...)` stores the
  uploaded ZIP through the safe upload helper, delegates to
  `import_chatgpt_package(zip_path, data_dir, taxonomy_path)`, exposes the
  importer report with `import_id`, `status`, and `summary`, and does not write
  into `data/approved/` by itself.
- Bank sync action: `sync_reviewed_import(import_id, settings, ...)` validates
  `import_id` as a safe local identifier, delegates to
  `sync_reviewed_import_to_bank(import_id, data_dir, taxonomy_path, db_path)`,
  returns a report/summary object, and does not directly modify
  `data/candidates/` or `data/reviewed/`.
- Exam request action: `build_exam_request_from_form(form_state)` builds a
  generation request only from the allowed UI fields, trims string values,
  normalizes blank optional filters/labels to `None`, ignores UI-only fields,
  and removes exact question selectors such as `bank_question_id`,
  `bank_question_ids`, `question_ids`, and `selected_questions`.
- Exam generation action: `generate_exam_from_workbench(form_state, settings,
  ...)` builds the safe request, delegates to `generate_exam_pdf(request,
  db_path=settings.db_path, output_dir=settings.data_dir / "generated")`, and
  returns the generator report without exposing exact IDs or selected-question
  lists in the public request.
