"""Storage helpers for imported question packages."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from .report import CandidateRecord, ValidationMessage


OPTIONAL_ROOT_FILES = ("source.pdf", "notes.md")


@dataclass(frozen=True)
class ImportStoragePaths:
    """Filesystem paths for one import attempt."""

    data_dir: Path
    import_id: str

    @property
    def package_path(self) -> Path:
        return self.data_dir / "imports" / "packages" / f"{self.import_id}.zip"

    @property
    def extracted_dir(self) -> Path:
        return self.data_dir / "imports" / "extracted" / self.import_id

    @property
    def questions_json_path(self) -> Path:
        return self.extracted_dir / "questions.json"

    @property
    def import_report_path(self) -> Path:
        return self.extracted_dir / "import_report.json"

    @property
    def candidates_dir(self) -> Path:
        return self.data_dir / "candidates" / self.import_id

    @property
    def candidates_json_path(self) -> Path:
        return self.candidates_dir / "candidates.json"

    @property
    def candidate_images_dir(self) -> Path:
        return self.candidates_dir / "images"


def build_candidate_id(import_id: str, external_id: str) -> str:
    """Build a stable candidate id from an import id and external id."""

    import_key = _required_text(import_id, "import_id")
    external_key = _required_text(external_id, "external_id")
    digest = hashlib.sha256(f"{import_key}:{external_key}".encode("utf-8")).hexdigest()
    return f"candidate_{digest[:16]}"


def create_candidate_record(
    *,
    import_id: str,
    document: dict[str, Any],
    question: dict[str, Any],
    image_path: str | Path | None = None,
    image_sha256: str | None = None,
    validation_errors: list[ValidationMessage] | None = None,
    validation_warnings: list[ValidationMessage] | None = None,
    flags: list[str] | None = None,
    created_at: str | None = None,
    updated_at: str | None = None,
) -> CandidateRecord:
    """Create a pending candidate record without writing it to disk."""

    external_id = _required_text(question.get("external_id"), "external_id")
    warnings = list(validation_warnings or [])
    warnings.extend(_review_status_warnings(question))

    return CandidateRecord(
        candidate_id=build_candidate_id(import_id, external_id),
        import_id=_required_text(import_id, "import_id"),
        external_id=external_id,
        source_name=_optional_text(document.get("source_name")),
        source_type=_optional_text(document.get("source_type")),
        university=_optional_text(document.get("university")),
        license_status=_optional_text(document.get("license_status")),
        question_number=question.get("question_number"),
        question_year=question.get("question_year"),
        exam_period=_optional_text(question.get("exam_period")),
        course=_optional_text(question.get("course")),
        topic=_optional_text(question.get("topic")),
        subtopic=_optional_text(question.get("subtopic")),
        difficulty=_optional_text(question.get("difficulty")),
        correct_answer=_optional_text(question.get("correct_answer")),
        image_path=str(image_path) if image_path is not None else None,
        original_image_filename=_optional_text(question.get("image_filename")),
        image_sha256=image_sha256,
        statement=_optional_text(question.get("statement")),
        alternatives=_optional_list(question.get("alternatives")),
        solution=_optional_text(question.get("solution")),
        extraction_confidence=question.get("extraction_confidence"),
        classification_confidence=question.get("classification_confidence"),
        classification_reason=_optional_text(question.get("classification_reason")),
        review_status="pending",
        flags=_merge_flags(question.get("flags"), flags),
        validation_errors=list(validation_errors or []),
        validation_warnings=warnings,
        created_at=created_at,
        updated_at=updated_at,
    )


def get_import_storage_paths(
    data_dir: str | Path,
    import_id: str,
) -> ImportStoragePaths:
    """Return planned filesystem paths for one import."""

    return ImportStoragePaths(
        data_dir=Path(data_dir),
        import_id=_required_text(import_id, "import_id"),
    )


def ensure_import_storage_dirs(
    data_dir: str | Path,
    import_id: str,
) -> ImportStoragePaths:
    """Create import and candidate directories for one import."""

    paths = get_import_storage_paths(data_dir, import_id)
    paths.package_path.parent.mkdir(parents=True, exist_ok=True)
    paths.extracted_dir.mkdir(parents=True, exist_ok=True)
    paths.candidate_images_dir.mkdir(parents=True, exist_ok=True)
    return paths


def copy_import_package(
    zip_path: str | Path,
    data_dir: str | Path,
    import_id: str,
) -> Path:
    """Copy the original ZIP into data/imports/packages."""

    paths = ensure_import_storage_dirs(data_dir, import_id)
    shutil.copy2(zip_path, paths.package_path)
    return paths.package_path


def copy_extracted_root_files(
    zip_path: str | Path,
    data_dir: str | Path,
    import_id: str,
    *,
    optional_names: tuple[str, ...] = OPTIONAL_ROOT_FILES,
) -> list[Path]:
    """Copy questions.json and optional root files from a ZIP."""

    paths = ensure_import_storage_dirs(data_dir, import_id)
    copied_paths: list[Path] = []
    for member_name in ("questions.json", *optional_names):
        copied_path = copy_root_zip_member(
            zip_path,
            member_name,
            paths.extracted_dir,
            required=member_name == "questions.json",
        )
        if copied_path is not None:
            copied_paths.append(copied_path)
    return copied_paths


def copy_root_zip_member(
    zip_path: str | Path,
    member_name: str,
    destination_dir: str | Path,
    *,
    required: bool = False,
) -> Path | None:
    """Copy one root ZIP member to a destination directory if it exists."""

    _validate_root_filename(member_name)

    destination = Path(destination_dir) / member_name
    try:
        with zipfile.ZipFile(zip_path) as archive:
            try:
                info = archive.getinfo(member_name)
            except KeyError:
                if required:
                    raise FileNotFoundError(member_name)
                return None
            if info.is_dir():
                raise IsADirectoryError(member_name)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, destination.open("wb") as target:
                shutil.copyfileobj(source, target)
    except zipfile.BadZipFile:
        raise

    return destination


def write_import_report(
    data_dir: str | Path,
    import_id: str,
    report: Any,
) -> Path:
    """Write import_report.json with stable formatting."""

    paths = ensure_import_storage_dirs(data_dir, import_id)
    _write_json(paths.import_report_path, _to_json_data(report))
    return paths.import_report_path


def write_candidates_json(
    data_dir: str | Path,
    import_id: str,
    candidates: list[CandidateRecord] | list[dict[str, Any]],
) -> Path:
    """Write candidates.json for importable candidates."""

    paths = ensure_import_storage_dirs(data_dir, import_id)
    _write_json(paths.candidates_json_path, [_to_json_data(item) for item in candidates])
    return paths.candidates_json_path


def write_candidate_image(
    data_dir: str | Path,
    import_id: str,
    image_sha256: str,
    original_name: str,
    image_bytes: bytes,
) -> Path:
    """Write already validated image bytes to the candidate images directory."""

    paths = ensure_import_storage_dirs(data_dir, import_id)
    filename = safe_candidate_image_filename(image_sha256, original_name)
    image_path = paths.candidate_images_dir / filename
    image_path.write_bytes(image_bytes)
    return image_path


def safe_candidate_image_filename(image_sha256: str, original_name: str) -> str:
    """Return a safe image filename based on hash and original basename."""

    image_hash = re.sub(
        r"[^A-Za-z0-9]+",
        "_",
        _required_text(image_sha256, "image_sha256"),
    ).strip("_")
    if not image_hash:
        raise ValueError("image_sha256 must contain filename-safe characters")

    basename = PurePosixPath(_required_text(original_name, "original_name")).name
    safe_basename = re.sub(r"[^A-Za-z0-9._-]+", "_", basename).strip("._")
    if not safe_basename:
        safe_basename = "image"
    return f"{image_hash}_{safe_basename}"


def _review_status_warnings(question: dict[str, Any]) -> list[ValidationMessage]:
    if "review_status" not in question:
        return []

    review_status = question.get("review_status")
    if review_status == "pending":
        return []

    return [
        ValidationMessage(
            severity="warning",
            code="review_status_forced_pending",
            message=(
                "Input review_status was ignored and candidate review_status "
                f"was forced to pending: {review_status}"
            ),
            field="review_status",
        )
    ]


def _merge_flags(
    question_flags: Any,
    extra_flags: list[str] | None,
) -> list[str]:
    merged: list[str] = []
    for flag in _optional_list(question_flags) or []:
        if flag not in merged:
            merged.append(flag)
    for flag in extra_flags or []:
        if flag not in merged:
            merged.append(flag)
    return merged


def _required_text(value: Any, field_name: str) -> str:
    text = _optional_text(value)
    if text is None:
        raise ValueError(f"{field_name} is required")
    return text


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_list(value: Any) -> list[Any] | None:
    if value is None:
        return None
    if isinstance(value, list):
        return list(value)
    return [value]


def _validate_root_filename(filename: str) -> None:
    name = _required_text(filename, "member_name")
    if (
        name in {".", ".."}
        or "/" in name
        or "\\" in name
        or PurePosixPath(name).name != name
    ):
        raise ValueError(f"member_name must be a safe root filename: {filename}")


def _to_json_data(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return value.to_dict()
    return value


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=True, indent=2, sort_keys=True)
        handle.write("\n")


__all__ = [
    "ImportStoragePaths",
    "OPTIONAL_ROOT_FILES",
    "build_candidate_id",
    "copy_extracted_root_files",
    "copy_import_package",
    "copy_root_zip_member",
    "create_candidate_record",
    "ensure_import_storage_dirs",
    "get_import_storage_paths",
    "safe_candidate_image_filename",
    "write_candidate_image",
    "write_candidates_json",
    "write_import_report",
]
