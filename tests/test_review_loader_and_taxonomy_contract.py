from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.review_factory import (
    TEST_IMPORT_ID,
    all_review_text,
    as_reviewed_candidate,
    call_list_candidate_imports,
    call_load_candidate_import,
    call_load_taxonomy_options,
    call_merge_candidate_reviews,
    candidate_record,
    data_dir,
    option_ids,
    write_candidate_workspace,
    write_existing_reviews,
    write_review_taxonomy,
)


class CandidateLoaderContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_lists_only_imports_that_have_candidates_json(self) -> None:
        first = candidate_record(self.tmp_path, external_id="q001")
        second = candidate_record(self.tmp_path, import_id="second-import", external_id="q001")
        write_candidate_workspace(self.tmp_path, candidates=[first], import_id=TEST_IMPORT_ID)
        write_candidate_workspace(self.tmp_path, candidates=[second], import_id="second-import")
        (data_dir(self.tmp_path) / "candidates" / "empty-import").mkdir(parents=True)

        import_ids = call_list_candidate_imports(data_dir(self.tmp_path))

        self.assertEqual(["second-import", TEST_IMPORT_ID], sorted(import_ids))
        self.assertNotIn("empty-import", import_ids)

    def test_load_candidate_import_reports_invalid_json_without_candidates(self) -> None:
        import_dir = data_dir(self.tmp_path) / "candidates" / TEST_IMPORT_ID
        import_dir.mkdir(parents=True)
        (import_dir / "candidates.json").write_text("{not valid json", encoding="utf-8")

        result = call_load_candidate_import(data_dir(self.tmp_path), TEST_IMPORT_ID)

        self.assertFalse(result["ok"])
        self.assertEqual([], result["candidates"])
        self.assertIn("json", all_review_text(result))

    def test_load_candidate_import_reports_missing_original_image(self) -> None:
        missing_image = candidate_record(self.tmp_path, include_image=False)
        write_candidate_workspace(self.tmp_path, candidates=[missing_image])

        result = call_load_candidate_import(data_dir(self.tmp_path), TEST_IMPORT_ID)

        self.assertEqual(1, len(result["candidates"]))
        self.assertIn("image", all_review_text(result))

    def test_merge_preserves_imported_source_fields_and_existing_review_fields(self) -> None:
        imported = candidate_record(self.tmp_path)
        existing = as_reviewed_candidate(
            imported,
            review_status="needs_fix",
            review_notes="Revisar recorte antes de aprobar.",
            extra={
                "source_name": "stale source from old review",
                "image_path": "/tmp/stale-image.png",
                "custom_review_field": "preserve me",
            },
        )
        write_existing_reviews(self.tmp_path, [existing])

        merged = call_merge_candidate_reviews([imported], [existing])

        self.assertEqual(1, len(merged))
        self.assertEqual(imported["source_name"], merged[0]["source_name"])
        self.assertEqual(imported["image_path"], merged[0]["image_path"])
        self.assertEqual(imported["image_path"], merged[0]["original_image_path"])
        self.assertEqual("needs_fix", merged[0]["review_status"])
        self.assertEqual("Revisar recorte antes de aprobar.", merged[0]["review_notes"])
        self.assertEqual("preserve me", merged[0]["custom_review_field"])

    def test_load_candidate_import_can_merge_existing_review_file(self) -> None:
        imported = candidate_record(self.tmp_path)
        existing = as_reviewed_candidate(
            imported,
            review_status="rejected",
            review_notes="Imagen incompleta.",
        )
        write_candidate_workspace(self.tmp_path, candidates=[imported])
        write_existing_reviews(self.tmp_path, [existing])

        result = call_load_candidate_import(data_dir(self.tmp_path), TEST_IMPORT_ID)

        self.assertTrue(result["ok"])
        self.assertEqual(1, len(result["candidates"]))
        self.assertEqual("rejected", result["candidates"][0]["review_status"])
        self.assertEqual("Imagen incompleta.", result["candidates"][0]["review_notes"])


class TaxonomyOptionsContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_options_are_derived_from_taxonomy_hierarchy(self) -> None:
        taxonomy_path = write_review_taxonomy(self.tmp_path)

        options = call_load_taxonomy_options(taxonomy_path)

        self.assertTrue(options["taxonomy_available"])
        self.assertIn("matematica", option_ids(options["courses"]))
        self.assertIn("fisica", option_ids(options["courses"]))
        self.assertEqual(
            ["algebra", "geometria"],
            option_ids(options["topics_by_course"]["matematica"]),
        )
        self.assertEqual(
            ["ecuaciones", "funciones"],
            option_ids(options["subtopics_by_topic"]["matematica"]["algebra"]),
        )
        self.assertEqual(
            ["basico", "intermedio", "avanzado"],
            option_ids(options["difficulty_levels"]),
        )

    def test_missing_taxonomy_returns_empty_options_without_inventing_values(self) -> None:
        missing_taxonomy = self.tmp_path / "taxonomy" / "uni.yaml"

        options = call_load_taxonomy_options(missing_taxonomy)

        self.assertFalse(options["taxonomy_available"])
        self.assertEqual([], options["courses"])
        self.assertEqual({}, options["topics_by_course"])
        self.assertEqual({}, options["subtopics_by_topic"])
        self.assertEqual([], options["difficulty_levels"])
        self.assertIn("taxonomy", all_review_text(options))

    def test_options_contract_uses_stable_ids_and_human_labels(self) -> None:
        taxonomy_path = write_review_taxonomy(self.tmp_path)

        options = call_load_taxonomy_options(taxonomy_path)
        matematica = options["courses"][0]

        self.assertIn("id", matematica)
        self.assertIn("name", matematica)
        self.assertEqual("matematica", matematica["id"])
        self.assertEqual("Matematica", matematica["name"])


if __name__ == "__main__":
    unittest.main()
