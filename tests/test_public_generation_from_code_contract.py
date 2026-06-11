from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import bank_db_path, object_to_dict
from tests.test_dynamic_exam_generation_e2e_contract import (
    _insert_question,
    _rows,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
UNI_TAXONOMY_PATH = PROJECT_ROOT / "taxonomy" / "uni.yaml"
EXAM_PROFILES_PATH = PROJECT_ROOT / "taxonomy" / "exam_profiles.yaml"


class PublicGenerationFromCodeContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.bank_db_path = bank_db_path(self.tmp_path)
        self.public_db_path = self.tmp_path / "data" / "public" / "public.sqlite"
        self.output_dir = self.tmp_path / "data" / "generated"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_generates_pdf_pair_from_code_and_consumes_one_credit(self) -> None:
        from admilab.credits import create_or_get_user, get_credit_balance
        from admilab.public_generations import generate_public_exam_from_code

        self._initialize_bank(_sufficient_uni_matematica_rows(self.tmp_path))
        user = create_or_get_user(
            provider="telegram",
            provider_user_id="tg-public-gen",
            db_path=self.public_db_path,
        )

        result = generate_public_exam_from_code(
            code=_public_code(),
            user_id=user["id"],
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
            bank_db_path=self.bank_db_path,
            public_db_path=self.public_db_path,
            output_dir=self.output_dir,
            alias="Dnl",
            random_seed=5010,
        )
        balance = get_credit_balance(user["id"], db_path=self.public_db_path)

        self.assertEqual("success", result["status"], result)
        self.assertEqual(40, result["question_count_selected"])
        self.assertEqual(6, balance["balance"])
        self.assertEqual("consume", result["credit"]["event_type"])
        self.assertEqual(
            "success",
            _generation_record(self.public_db_path, result["generation_id"])["status"],
        )
        self.assertTrue(
            (self.output_dir / result["generation_id"]).is_dir(),
            result,
        )
        self.assertTrue(result["main_pdf_url"].endswith("/files/main"))
        self.assertTrue(result["answer_key_pdf_url"].endswith("/files/answer-key"))

    def test_insufficient_availability_fails_before_reserving_credit(self) -> None:
        from admilab.bank import initialize_question_bank
        from admilab.credits import create_or_get_user, get_credit_balance
        from admilab.public_generations import generate_public_exam_from_code

        initialize_question_bank(self.bank_db_path)
        user = create_or_get_user(
            provider="telegram",
            provider_user_id="tg-public-empty-bank",
            db_path=self.public_db_path,
        )

        result = generate_public_exam_from_code(
            code=_public_code(),
            user_id=user["id"],
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
            bank_db_path=self.bank_db_path,
            public_db_path=self.public_db_path,
            output_dir=self.output_dir,
        )
        balance = get_credit_balance(user["id"], db_path=self.public_db_path)

        self.assertEqual("failed", result["status"])
        self.assertFalse(result["credit_reserved"], result)
        self.assertEqual(7, balance["balance"])
        self.assertEqual(0, _ledger_count(self.public_db_path, "reserve"))
        self.assertEqual(
            "failed",
            _generation_record(self.public_db_path, result["generation_id"])["status"],
        )

    def test_explicit_topics_code_builds_dynamic_request_with_only_selected_topics(
        self,
    ) -> None:
        from admilab.public_codes.preview import encode_public_selection_request
        from admilab.public_generations.service import (
            build_dynamic_request_from_public_code,
        )

        code = encode_public_selection_request(
            {
                "university": "uni",
                "exam_type": "matematica",
                "course_selections": [
                    {
                        "course": "algebra",
                        "mode": "explicit_topics",
                        "topics": ["factorizacion", "ecuaciones"],
                    },
                    {"course": "aritmetica", "mode": "all_topics"},
                    {"course": "geometria", "mode": "all_topics"},
                    {"course": "trigonometria", "mode": "all_topics"},
                ],
            },
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
        )["code"]

        request = build_dynamic_request_from_public_code(
            code,
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
        )
        algebra_selection = _topic_selection(request, "algebra")

        self.assertEqual("explicit_topics", algebra_selection["mode"])
        self.assertEqual(
            ["factorizacion", "ecuaciones"],
            _selected_topic_ids(algebra_selection),
        )
        self.assertNotIn(
            "numeros_complejos",
            _selected_topic_ids(algebra_selection),
        )

    def _initialize_bank(self, rows: list[dict[str, Any]]) -> None:
        from admilab.bank import initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.bank_db_path))
        self.assertTrue(result["ok"], result)
        with closing(sqlite3.connect(self.bank_db_path)) as connection:
            for row in rows:
                _insert_question(connection, row)
            connection.commit()


def _sufficient_uni_matematica_rows(tmp_path: Path) -> list[dict[str, Any]]:
    from admilab.public_catalog import build_public_catalog

    catalog = build_public_catalog(
        taxonomy_path=UNI_TAXONOMY_PATH,
        profiles_path=EXAM_PROFILES_PATH,
    )
    uni = _entry_by_id(catalog["universities"], "uni")
    matematica = _entry_by_id(uni["exams"], "matematica")
    rows: list[dict[str, Any]] = []
    for course in matematica["courses"]:
        topic = course["topics"][0]["id"]
        rows.extend(_rows(tmp_path, course["id"], topic, 10))
    return rows


def _public_code() -> str:
    from admilab.public_codes.preview import encode_public_selection_request

    return encode_public_selection_request(
        {
            "university": "uni",
            "exam_type": "matematica",
            "course_selections": [
                {"course": "algebra", "mode": "all_topics"},
                {"course": "aritmetica", "mode": "all_topics"},
                {"course": "geometria", "mode": "all_topics"},
                {"course": "trigonometria", "mode": "all_topics"},
            ],
        },
        taxonomy_path=UNI_TAXONOMY_PATH,
        profiles_path=EXAM_PROFILES_PATH,
    )["code"]


def _ledger_count(db_path: Path, event_type: str) -> int:
    with closing(sqlite3.connect(db_path)) as connection:
        row = connection.execute(
            "SELECT COUNT(*) FROM credit_ledger WHERE event_type = ?",
            (event_type,),
        ).fetchone()
    return int(row[0])


def _generation_record(db_path: Path, generation_id: str) -> dict[str, object]:
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            "SELECT * FROM public_generations WHERE generation_id = ?",
            (generation_id,),
        ).fetchone()
    if row is None:
        raise AssertionError(f"Expected generation record {generation_id}")
    return dict(row)


def _entry_by_id(entries: list[dict[str, Any]], expected_id: str) -> dict[str, Any]:
    for entry in entries:
        if entry["id"] == expected_id:
            return entry
    raise AssertionError(f"Expected entry {expected_id!r}: {entries!r}")


def _topic_selection(request: dict[str, Any], course: str) -> dict[str, Any]:
    selections = request.get("topic_selections")
    if not isinstance(selections, list):
        raise AssertionError(f"Expected topic_selections list: {request}")
    for selection in selections:
        if isinstance(selection, dict) and selection.get("course") == course:
            return selection
    raise AssertionError(f"Expected topic selection for {course}: {request}")


def _selected_topic_ids(selection: dict[str, Any]) -> list[str]:
    topics = selection.get("selected_topics")
    if not isinstance(topics, list):
        raise AssertionError(f"Expected selected_topics list: {selection}")
    ids: list[str] = []
    for topic in topics:
        if not isinstance(topic, dict) or not isinstance(topic.get("id"), str):
            raise AssertionError(f"Expected selected topic id: {selection}")
        ids.append(topic["id"])
    return ids
