# Tests for 001-import-chatgpt-package

These tests are the contract for the MVP ZIP importer. They use only Python's
standard `unittest` runner and generate tiny ZIP/image fixtures at runtime.

Run from the project root:

```bash
python -m unittest discover -s tests
```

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
