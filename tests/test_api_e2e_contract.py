from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import bank_db_path, object_to_dict
from tests.test_dynamic_exam_generation_e2e_contract import _insert_question
from tests.test_public_generation_from_code_contract import (
    _sufficient_uni_matematica_rows,
)


class ApiEndToEndContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.bank_db_path = bank_db_path(self.tmp_path)
        self.public_db_path = self.tmp_path / "data" / "public" / "public.sqlite"
        self.generated_dir = self.tmp_path / "data" / "generated"
        self._initialize_bank(_sufficient_uni_matematica_rows(self.tmp_path))

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_api_flow_from_catalog_to_downloadable_pdfs(self) -> None:
        from admilab.api.app import create_app
        from admilab.public_generations import get_public_generation

        app = create_app()
        catalog = _endpoint(app, "/api/catalog")
        encode = _endpoint(app, "/api/codes/encode")
        preview = _endpoint(app, "/api/codes/{code}/preview")
        create_user = _endpoint(app, "/api/users")
        user_credits = _endpoint(app, "/api/users/{user_id}/credits")
        generate = _endpoint(app, "/api/generations/from-code")
        main_file = _endpoint(app, "/api/generations/{generation_id}/files/main")
        answer_key_file = _endpoint(
            app,
            "/api/generations/{generation_id}/files/answer-key",
        )

        app_settings = _patch_app_settings(
            app,
            bank_db_path=self.bank_db_path,
            public_db_path=self.public_db_path,
            generated_dir=self.generated_dir,
        )
        self.assertEqual(self.bank_db_path, app_settings.bank_db_path)

        catalog_payload = catalog()
        self.assertIn("universities", catalog_payload)

        encoded = encode(_selection_payload())
        preview_payload = preview(encoded["code"])
        self.assertTrue(preview_payload["ok"], preview_payload)
        self.assertEqual(40, preview_payload["total_questions"])

        user = create_user(
            {
                "provider": "telegram",
                "provider_user_id": "tg-e2e",
                "display_name": "Dnl",
            }
        )["user"]
        self.assertEqual(7, user["credits"])

        generation = generate(
            {
                "user_id": user["id"],
                "code": encoded["code"],
                "alias": "Dnl",
                "random_seed": 5150,
            }
        )
        self.assertEqual("success", generation["status"], generation)
        self.assertEqual(6, user_credits(user["id"])["balance"])

        record = get_public_generation(
            generation["generation_id"],
            db_path=self.public_db_path,
        )
        self.assertEqual("success", record["status"])
        self.assertEqual(user["id"], record["user_id"])

        main_response = main_file(generation["generation_id"])
        answer_response = answer_key_file(generation["generation_id"])
        self.assertTrue(Path(main_response.path).is_file())
        self.assertTrue(Path(answer_response.path).is_file())

        public_text = str({"generation": generation, "record": record}).lower()
        self.assertNotIn("manifest_path", public_text)
        self.assertNotIn("main_pdf_path", public_text)
        self.assertNotIn("answer_key_pdf_path", public_text)
        self.assertNotIn(str(self.generated_dir).lower(), public_text)

    def _initialize_bank(self, rows: list[dict[str, Any]]) -> None:
        from admilab.bank import initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.bank_db_path))
        self.assertTrue(result["ok"], result)
        with closing(sqlite3.connect(self.bank_db_path)) as connection:
            for row in rows:
                _insert_question(connection, row)
            connection.commit()


def _patch_app_settings(app: Any, **overrides: Any) -> Any:
    route = _route(app, "/api/generations/from-code")
    settings = route.endpoint.__closure__[0].cell_contents
    for key, value in overrides.items():
        object.__setattr__(settings, key, value)
    return settings


def _endpoint(app: Any, path: str) -> Any:
    return _route(app, path).endpoint


def _route(app: Any, path: str) -> Any:
    for route in app.routes:
        if getattr(route, "path", None) == path:
            return route
    raise AssertionError(f"Route {path} not found")


def _selection_payload() -> dict[str, Any]:
    return {
        "university": "uni",
        "exam_type": "matematica",
        "course_selections": [
            {"course": "algebra", "mode": "all_topics"},
            {"course": "aritmetica", "mode": "all_topics"},
            {"course": "geometria", "mode": "all_topics"},
            {"course": "trigonometria", "mode": "all_topics"},
        ],
    }
