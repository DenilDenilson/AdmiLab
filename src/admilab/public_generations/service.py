from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from admilab.credits import (
    CreditError,
    finalize_credit_reservation,
    refund_credit_reservation,
    reserve_credit,
)
from admilab.exams.availability import calculate_dynamic_exam_availability
from admilab.exams.dynamic_request import build_dynamic_exam_request
from admilab.exams.generator import generate_dynamic_exam_pdf
from admilab.exams.output import generate_exam_generation_id
from admilab.public_codes import decode_public_code

from .repository import record_public_generation


def generate_public_exam_from_code(
    *,
    code: str,
    user_id: int,
    taxonomy_path: str | Path,
    profiles_path: str | Path,
    bank_db_path: str | Path,
    public_db_path: str | Path,
    output_dir: str | Path,
    alias: str | None = None,
    random_seed: Any = None,
) -> dict[str, Any]:
    generation_id = generate_exam_generation_id()
    decoded_selection = decode_public_code(
        code,
        taxonomy_path=taxonomy_path,
        profiles_path=profiles_path,
    )
    dynamic_request = build_dynamic_request_from_public_code(
        code,
        taxonomy_path=taxonomy_path,
        profiles_path=profiles_path,
        alias=alias,
        random_seed=random_seed,
    )

    availability = calculate_dynamic_exam_availability(
        dynamic_request,
        db_path=bank_db_path,
    )
    if not availability.get("can_generate"):
        response = _failed_response(
            generation_id,
            errors=_messages(availability.get("errors")),
            warnings=_messages(availability.get("warnings")),
            availability=availability,
            credit_reserved=False,
        )
        record_public_generation(
            db_path=public_db_path,
            user_id=user_id,
            generation_id=generation_id,
            public_code=code.strip().upper(),
            decoded_selection=decoded_selection,
            status="failed",
        )
        return response

    reservation: dict[str, Any] | None = None
    try:
        reservation = reserve_credit(
            user_id,
            generation_id=generation_id,
            db_path=public_db_path,
        )
    except CreditError as exc:
        response = _failed_response(
            generation_id,
            errors=[exc.to_dict()],
            warnings=[],
            availability=availability,
            credit_reserved=False,
        )
        record_public_generation(
            db_path=public_db_path,
            user_id=user_id,
            generation_id=generation_id,
            public_code=code.strip().upper(),
            decoded_selection=decoded_selection,
            status="failed",
        )
        return response

    report = generate_dynamic_exam_pdf(
        request=dynamic_request,
        db_path=bank_db_path,
        output_dir=output_dir,
        generation_id=generation_id,
    )
    report_payload = _json_ready(report)
    if isinstance(report_payload, dict) and report_payload.get("status") == "success":
        finalized = finalize_credit_reservation(
            reservation["reservation_id"],
            db_path=public_db_path,
        )
        response = _success_response(
            generation_id,
            report_payload,
            reservation=reservation,
            credit_event=finalized,
        )
        record_public_generation(
            db_path=public_db_path,
            user_id=user_id,
            generation_id=generation_id,
            public_code=code.strip().upper(),
            decoded_selection=decoded_selection,
            status="success",
            main_pdf_url=response["main_pdf_url"],
            answer_key_pdf_url=response["answer_key_pdf_url"],
            credit_ledger_id=finalized["ledger_id"],
        )
        return response

    refunded = refund_credit_reservation(
        reservation["reservation_id"],
        db_path=public_db_path,
    )
    response = _failed_response(
        generation_id,
        errors=_messages(report_payload.get("errors") if isinstance(report_payload, dict) else []),
        warnings=_messages(
            report_payload.get("warnings") if isinstance(report_payload, dict) else []
        ),
        availability=availability,
        credit_reserved=True,
        credit_event=refunded,
    )
    record_public_generation(
        db_path=public_db_path,
        user_id=user_id,
        generation_id=generation_id,
        public_code=code.strip().upper(),
        decoded_selection=decoded_selection,
        status="failed",
        credit_ledger_id=refunded["ledger_id"],
    )
    return response


def build_dynamic_request_from_public_code(
    code: str,
    *,
    taxonomy_path: str | Path,
    profiles_path: str | Path,
    alias: str | None = None,
    random_seed: Any = None,
) -> dict[str, Any]:
    decoded = decode_public_code(
        code,
        taxonomy_path=taxonomy_path,
        profiles_path=profiles_path,
    )
    taxonomy = _load_yaml_mapping(taxonomy_path)
    profiles = _load_yaml_mapping(profiles_path)
    payload: dict[str, Any] = {
        "university": decoded["university"],
        "exam_type": decoded["exam_type"],
        "include_answer_key": True,
        "topic_selections": [
            _dynamic_topic_selection(selection)
            for selection in decoded["course_selections"]
        ],
    }
    if alias is not None:
        payload["alias"] = alias
    if random_seed is not None:
        payload["random_seed"] = random_seed

    result = build_dynamic_exam_request(payload, profiles, taxonomy)
    request = result.get("request")
    if not result.get("ok") or request is None:
        errors = _messages(result.get("errors"))
        message = errors[0]["message"] if errors else "invalid public code selection"
        raise ValueError(message)
    request_payload = _json_ready(request)
    if not isinstance(request_payload, dict):
        raise ValueError("dynamic request could not be built from public code")
    return request_payload


def _dynamic_topic_selection(selection: dict[str, Any]) -> dict[str, Any]:
    payload = {
        "course": selection["course"],
        "mode": selection["mode"],
    }
    if selection["mode"] == "topic_range":
        payload["from_topic"] = selection["from_topic"]
        payload["to_topic"] = selection["to_topic"]
    if selection["mode"] == "explicit_topics":
        payload["topics"] = list(selection["topics"])
    return payload


def _success_response(
    generation_id: str,
    report: dict[str, Any],
    *,
    reservation: dict[str, Any],
    credit_event: dict[str, Any],
) -> dict[str, Any]:
    return {
        "status": "success",
        "generation_id": generation_id,
        "question_count_selected": report.get("question_count_selected"),
        "main_pdf_url": f"/api/generations/{generation_id}/files/main",
        "answer_key_pdf_url": f"/api/generations/{generation_id}/files/answer-key",
        "credit": {
            "reservation_id": reservation["reservation_id"],
            "event_type": credit_event["event_type"],
            "balance_after": credit_event["balance_after"],
        },
        "errors": [],
        "warnings": _messages(report.get("warnings")),
    }


def _failed_response(
    generation_id: str,
    *,
    errors: list[dict[str, Any]],
    warnings: list[dict[str, Any]],
    availability: dict[str, Any] | None,
    credit_reserved: bool,
    credit_event: dict[str, Any] | None = None,
) -> dict[str, Any]:
    response: dict[str, Any] = {
        "status": "failed",
        "generation_id": generation_id,
        "credit_reserved": credit_reserved,
        "availability": availability,
        "errors": errors,
        "warnings": warnings,
    }
    if credit_event is not None:
        response["credit"] = {
            "event_type": credit_event["event_type"],
            "balance_after": credit_event["balance_after"],
            "reservation_id": credit_event["reservation_id"],
        }
    return response


def _load_yaml_mapping(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)
    if isinstance(payload, dict):
        return payload
    return {}


def _messages(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _json_ready(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return _json_ready(value.to_dict())
    if isinstance(value, dict):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_ready(item) for item in value]
    if isinstance(value, tuple):
        return [_json_ready(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    return value
