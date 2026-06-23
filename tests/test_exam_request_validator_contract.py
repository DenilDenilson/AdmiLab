from __future__ import annotations

import unittest

from tests.fixtures.bank_factory import all_bank_text, object_to_dict


class ExamRequestValidatorContractTests(unittest.TestCase):
    def test_exams_exports_request_validator_api(self) -> None:
        import admilab.exams as exams

        self.assertTrue(hasattr(exams, "DEFAULT_MAX_QUESTIONS_PER_EXAM"))
        self.assertIsInstance(exams.DEFAULT_MAX_QUESTIONS_PER_EXAM, int)
        self.assertGreater(exams.DEFAULT_MAX_QUESTIONS_PER_EXAM, 0)
        self.assertTrue(hasattr(exams, "validate_exam_generation_request"))

    def test_valid_request_returns_ok_with_normalized_request(self) -> None:
        result = _validate(
            self,
            {
                "university": "UNI",
                "question_count": 5,
                "course": "matematica",
                "topic": "algebra",
                "subtopic": "ecuaciones",
                "difficulty": "intermedio",
                "source_name": "UNI 2024-I",
                "question_year": 2024,
                "exam_period": "2024-I",
                "has_correct_answer": False,
                "include_answer_key": True,
                "alias": "Grupo A",
                "watermark_text": "AdmiLab",
                "random_seed": 123,
                "output_dir": "data/generated",
            }
        )

        self.assertTrue(result["ok"], result)
        self.assertEqual([], result["errors"])
        request = _normalized_request(result)
        self.assertEqual("UNI", request["university"])
        self.assertEqual(5, request["question_count"])
        self.assertEqual("matematica", request["course"])
        self.assertFalse(request["has_correct_answer"])
        self.assertTrue(request["include_answer_key"])
        self.assertEqual("Grupo A", request["alias"])
        self.assertEqual("AdmiLab", request["watermark_text"])
        self.assertEqual(123, request["random_seed"])

    def test_valid_request_accepts_multiple_universities(self) -> None:
        result = _validate(
            self,
            _valid_payload(university=[" UNI ", "UNMSM", "", "UNI"]),
        )

        self.assertTrue(result["ok"], result)
        request = _normalized_request(result)
        self.assertEqual(["UNI", "UNMSM"], request["university"])

    def test_valid_request_accepts_multiple_courses_and_topics(self) -> None:
        result = _validate(
            self,
            _valid_payload(
                course=["matematica", "fisica"],
                topic=["algebra", "cinematica"],
            ),
        )

        self.assertTrue(result["ok"], result)
        request = _normalized_request(result)
        self.assertEqual(["matematica", "fisica"], request["course"])
        self.assertEqual(["algebra", "cinematica"], request["topic"])

    def test_empty_filter_lists_are_normalized_to_none(self) -> None:
        result = _validate(
            self,
            _valid_payload(university=[], course=[], topic=[]),
        )

        self.assertTrue(result["ok"], result)
        request = _normalized_request(result)
        self.assertIsNone(request["university"])
        self.assertIsNone(request["course"])
        self.assertIsNone(request["topic"])

    def test_blank_university_is_normalized_to_unfiltered(self) -> None:
        for university in [None, "", "   "]:
            with self.subTest(university=university):
                payload = _valid_payload(university=university)

                result = _validate(self, payload)

                self.assertTrue(result["ok"], result)
                request = _normalized_request(result)
                self.assertIsNone(request["university"])

    def test_question_count_must_be_positive_integer_within_limit(self) -> None:
        invalid_counts = [0, -1, "5", 1.5, None]
        for question_count in invalid_counts:
            with self.subTest(question_count=question_count):
                result = _validate(self, _valid_payload(question_count=question_count))

                self.assertFalse(result["ok"], result)
                self.assertIn("question_count", all_bank_text(result["errors"]))

        result = _validate(
            self,
            _valid_payload(
                question_count=_default_max_questions_per_exam(self) + 1
            )
        )

        self.assertFalse(result["ok"], result)
        self.assertIn("question_count", all_bank_text(result["errors"]))
        self.assertIn("max", all_bank_text(result["errors"]))

    def test_blank_filter_strings_are_normalized_to_none(self) -> None:
        result = _validate(
            self,
            _valid_payload(
                course="",
                topic="   ",
                subtopic="",
                difficulty="   ",
                source_name="",
                exam_period="",
            )
        )

        self.assertTrue(result["ok"], result)
        request = _normalized_request(result)
        for field_name in [
            "course",
            "topic",
            "subtopic",
            "difficulty",
            "source_name",
            "exam_period",
        ]:
            self.assertIsNone(request[field_name], field_name)
        self.assertNotIn("", request.values())

    def test_include_answer_key_must_be_boolean_when_provided(self) -> None:
        for include_answer_key in ["yes", 1, None]:
            with self.subTest(include_answer_key=include_answer_key):
                result = _validate(
                    self,
                    _valid_payload(include_answer_key=include_answer_key)
                )

                self.assertFalse(result["ok"], result)
                self.assertIn("include_answer_key", all_bank_text(result["errors"]))

    def test_alias_and_watermark_are_sanitized_and_bounded(self) -> None:
        result = _validate(
            self,
            _valid_payload(
                alias=" Grupo\nA\t\x00" + "x" * 200,
                watermark_text="Marca\r\n\x1b" + "y" * 200,
            )
        )

        self.assertTrue(result["ok"], result)
        request = _normalized_request(result)
        for field_name in ["alias", "watermark_text"]:
            value = request[field_name]
            self.assertIsInstance(value, str)
            self.assertLessEqual(len(value), 120)
            self.assertTrue(value.strip())
            self.assertNotRegex(value, r"[\x00-\x1f\x7f]")

    def test_exact_question_id_selectors_are_rejected(self) -> None:
        forbidden_selectors = {
            "bank_question_id": "test-import:candidate-q001",
            "bank_question_ids": ["test-import:candidate-q001"],
            "question_ids": ["q001"],
            "selected_questions": ["test-import:candidate-q001"],
        }

        for selector_name, selector_value in forbidden_selectors.items():
            with self.subTest(selector_name=selector_name):
                result = _validate(
                    self,
                    _valid_payload(**{selector_name: selector_value})
                )

                self.assertFalse(result["ok"], result)
                self.assertIn(selector_name, all_bank_text(result["errors"]))


def _valid_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "university": "UNI",
        "question_count": 5,
        "course": "matematica",
        "topic": "algebra",
        "subtopic": "ecuaciones",
        "difficulty": "intermedio",
        "source_name": "UNI 2024-I",
        "question_year": 2024,
        "exam_period": "2024-I",
        "has_correct_answer": True,
        "include_answer_key": False,
        "alias": "Grupo A",
        "watermark_text": "AdmiLab",
        "random_seed": 123,
        "output_dir": "data/generated",
    }
    payload.update(overrides)
    return payload


def _validate(
    test_case: unittest.TestCase,
    payload: dict[str, object],
) -> dict[str, object]:
    import admilab.exams as exams

    validator = getattr(exams, "validate_exam_generation_request", None)
    if validator is None:
        test_case.skipTest(
            "Expected admilab.exams.validate_exam_generation_request"
        )
    return object_to_dict(validator(payload))


def _default_max_questions_per_exam(test_case: unittest.TestCase) -> int:
    import admilab.exams as exams

    value = getattr(exams, "DEFAULT_MAX_QUESTIONS_PER_EXAM", None)
    if not isinstance(value, int):
        test_case.skipTest(
            "Expected admilab.exams.DEFAULT_MAX_QUESTIONS_PER_EXAM as int"
        )
    return value


def _normalized_request(result: dict[str, object]) -> dict[str, object]:
    request = result.get("request")
    if request is None:
        raise AssertionError(f"Expected normalized request in result: {result}")
    return object_to_dict(request)


if __name__ == "__main__":
    unittest.main()
