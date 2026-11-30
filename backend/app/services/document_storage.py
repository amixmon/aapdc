from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid4

from app.core.exceptions import AppError
from app.models.statistic import SourceType

DOCUMENT_TYPES: dict[str, tuple[str, SourceType]] = {
    ".pdf": ("application/pdf", SourceType.PDF),
    ".docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        SourceType.DOCX,
    ),
    ".xlsx": (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        SourceType.EXCEL,
    ),
    ".csv": ("text/csv", SourceType.CSV),
}


@dataclass(frozen=True, slots=True)
class StoredDocument:
    relative_path: str
    original_filename: str
    mime_type: str
    source_type: SourceType
    size_bytes: int


class DocumentStorage:
    def __init__(self, root: Path, max_upload_bytes: int) -> None:
        self.root = root
        self.max_upload_bytes = max_upload_bytes

    def store(self, bank_id: UUID, content: bytes, filename: str) -> StoredDocument:
        safe_name = Path(filename).name
        extension = Path(safe_name).suffix.lower()
        type_info = DOCUMENT_TYPES.get(extension)
        if type_info is None:
            raise AppError(
                code="UNSUPPORTED_DOCUMENT_TYPE",
                message="Documents must be PDF, DOCX, XLSX, or CSV files",
            )
        if not content:
            raise AppError(code="EMPTY_DOCUMENT", message="The uploaded document is empty")
        if len(content) > self.max_upload_bytes:
            raise AppError(
                code="DOCUMENT_TOO_LARGE",
                message=(
                    f"Documents must be no larger than {self.max_upload_bytes // 1_048_576} MB"
                ),
            )
        if extension == ".pdf" and not content.startswith(b"%PDF"):
            raise AppError(code="INVALID_DOCUMENT", message="The PDF file is invalid")
        if extension in {".docx", ".xlsx"} and not content.startswith(b"PK"):
            raise AppError(code="INVALID_DOCUMENT", message="The Office document is invalid")
        if extension == ".csv":
            try:
                content.decode("utf-8-sig")
            except UnicodeDecodeError:
                raise AppError(
                    code="INVALID_DOCUMENT", message="CSV documents must use UTF-8 encoding"
                ) from None

        mime_type, source_type = type_info
        destination_dir = self.root / "documents" / str(bank_id)
        destination_dir.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid4().hex}{extension}"
        destination = destination_dir / stored_name
        temporary = destination_dir / f".{stored_name}.tmp"
        try:
            temporary.write_bytes(content)
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
        return StoredDocument(
            relative_path=f"documents/{bank_id}/{stored_name}",
            original_filename=safe_name,
            mime_type=mime_type,
            source_type=source_type,
            size_bytes=len(content),
        )

    def resolve(self, relative_path: str) -> Path:
        root = self.root.resolve()
        candidate = (root / relative_path).resolve()
        if not candidate.is_relative_to(root) or not candidate.is_file():
            raise AppError(code="DOCUMENT_FILE_MISSING", message="The document file is missing")
        return candidate

    def delete(self, relative_path: str | None) -> None:
        if not relative_path:
            return
        candidate = (self.root / relative_path).resolve()
        if candidate.is_relative_to(self.root.resolve()):
            candidate.unlink(missing_ok=True)
