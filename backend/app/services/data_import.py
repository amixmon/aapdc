from __future__ import annotations

import csv
import hashlib
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from uuid import UUID

from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.importers.docx_extractor import extract_docx
from app.models.bank import Bank
from app.models.data_import import ImportBatch, ImportBatchStatus, ImportRow, ImportRowStatus
from app.models.statistic import CalendarSystem, MetricDefinition, QualityConfidence, Unit
from app.models.user import User
from app.schemas.data_import import ImportBatchRead
from app.schemas.statistic import StatisticCreate
from app.services.audit import AuditService
from app.services.statistic import StatisticService

TEMPLATE_COLUMNS = [
    "bank_code",
    "year",
    "metric_code",
    "value",
    "unit_code",
    "calendar_system",
    "confidence",
    "notes",
]


class DataImportService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.audit = AuditService(session)

    async def list_batches(self) -> list[ImportBatchRead]:
        batches = list(
            (
                await self.session.execute(
                    select(ImportBatch)
                    .options(selectinload(ImportBatch.rows))
                    .order_by(ImportBatch.created_at.desc())
                    .limit(30)
                )
            )
            .scalars()
            .all()
        )
        return [ImportBatchRead.model_validate(batch) for batch in batches]

    async def preview(self, *, filename: str, content: bytes, actor: User) -> ImportBatchRead:
        extension = Path(filename).suffix.lower()
        if extension not in {".csv", ".xlsx", ".docx"}:
            raise ConflictError("UNSUPPORTED_IMPORT_FILE", "Use a CSV, Excel, or DOCX file")
        digest = hashlib.sha256(content).hexdigest()
        existing = (
            await self.session.execute(
                select(ImportBatch)
                .where(ImportBatch.source_sha256 == digest)
                .options(selectinload(ImportBatch.rows))
            )
        ).scalar_one_or_none()
        if existing:
            return ImportBatchRead.model_validate(existing)
        raw_rows = (
            self._docx_rows(content)
            if extension == ".docx"
            else self._tabular_rows(content, extension)
        )
        banks = {
            bank.code: bank for bank in (await self.session.execute(select(Bank))).scalars().all()
        }
        metrics = {
            metric.code: metric
            for metric in (await self.session.execute(select(MetricDefinition))).scalars().all()
        }
        units = {
            unit.code: unit for unit in (await self.session.execute(select(Unit))).scalars().all()
        }
        batch = ImportBatch(
            source_type=extension[1:].upper(),
            source_name=filename,
            source_path=filename,
            source_sha256=digest,
            status=ImportBatchStatus.EXTRACTED,
            total_rows=0,
            ready_rows=0,
            review_rows=0,
            error_rows=0,
            imported_rows=0,
            created_by_id=actor.id,
        )
        self.session.add(batch)
        await self.session.flush()
        for index, raw in enumerate(raw_rows, start=1):
            normalized, issues = self._validate(raw, banks, metrics, units, actor)
            status = ImportRowStatus.READY if not issues else ImportRowStatus.ERROR
            row = ImportRow(
                batch_id=batch.id,
                row_number=index,
                record_type="STATISTIC",
                bank_source_name=None,
                bank_code=str(raw.get("bank_code", "")).strip().upper() or None,
                source_locator=f"Row {index}",
                raw_label=str(raw.get("metric_code", "")),
                raw_year=str(raw.get("year", "")),
                raw_value=str(raw.get("value", "")),
                raw_unit=str(raw.get("unit_code", "")),
                normalized_data=normalized,
                issues=issues,
                status=status,
            )
            self.session.add(row)
            batch.total_rows += 1
            if status == ImportRowStatus.READY:
                batch.ready_rows += 1
            else:
                batch.error_rows += 1
        await self.session.flush()
        await self.session.refresh(batch, ["rows"])
        return ImportBatchRead.model_validate(batch)

    async def commit(self, batch_id: UUID, actor: User) -> ImportBatchRead:
        batch = await self._batch(batch_id)
        if batch.status == ImportBatchStatus.IMPORTED:
            return ImportBatchRead.model_validate(batch)
        service = StatisticService(self.session)
        for row in batch.rows:
            if row.status != ImportRowStatus.READY or not row.normalized_data:
                continue
            data = row.normalized_data
            try:
                statistic = await service.create(
                    StatisticCreate(
                        bank_id=UUID(str(data["bank_id"])),
                        calendar_system=CalendarSystem(str(data["calendar_system"])),
                        year=int(str(data["year"])),
                        metric_code=str(data["metric_code"]),
                        value=data["value"],
                        is_missing=False,
                        unit_code=str(data["unit_code"]),
                        quality_confidence=QualityConfidence(str(data["confidence"])),
                        notes=str(data["notes"]) if data.get("notes") else None,
                    ),
                    actor=actor,
                    ip_address=None,
                )
                row.status = ImportRowStatus.IMPORTED
                row.imported_entity_type = "StatisticValue"
                row.imported_entity_id = str(statistic.id)
                batch.imported_rows += 1
            except Exception as exc:
                row.status = ImportRowStatus.ERROR
                row.issues = [*row.issues, str(exc)]
                batch.error_rows += 1
        batch.status = (
            ImportBatchStatus.IMPORTED
            if batch.imported_rows == batch.ready_rows
            else ImportBatchStatus.PARTIAL
        )
        self.audit.record(
            action="DATA_IMPORT_COMMITTED",
            entity_type="import_batch",
            entity_id=batch.id,
            actor_user_id=actor.id,
            new_values={"drafts_created": batch.imported_rows, "errors": batch.error_rows},
        )
        await self.session.flush()
        return ImportBatchRead.model_validate(batch)

    async def error_csv(self, batch_id: UUID) -> bytes:
        batch = await self._batch(batch_id)
        output = StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(["row", "bank_code", "year", "metric", "value", "unit", "errors"])
        for row in batch.rows:
            if row.issues:
                writer.writerow(
                    [
                        row.row_number,
                        row.bank_code,
                        row.raw_year,
                        row.raw_label,
                        row.raw_value,
                        row.raw_unit,
                        "; ".join(row.issues),
                    ]
                )
        return ("\ufeff" + output.getvalue()).encode()

    async def _batch(self, batch_id: UUID) -> ImportBatch:
        batch = (
            await self.session.execute(
                select(ImportBatch)
                .where(ImportBatch.id == batch_id)
                .options(selectinload(ImportBatch.rows))
            )
        ).scalar_one_or_none()
        if batch is None:
            raise NotFoundError("import batch", batch_id)
        return batch

    @staticmethod
    def _tabular_rows(content: bytes, extension: str) -> list[dict[str, Any]]:
        if extension == ".csv":
            return [dict(row) for row in csv.DictReader(StringIO(content.decode("utf-8-sig")))]
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
        rows = list(workbook.active.iter_rows(values_only=True))
        if not rows:
            return []
        headers = [str(value or "").strip().lower() for value in rows[0]]
        return [
            dict(zip(headers, values, strict=False))
            for values in rows[1:]
            if any(value is not None for value in values)
        ]

    @staticmethod
    def _docx_rows(content: bytes) -> list[dict[str, Any]]:
        with NamedTemporaryFile(suffix=".docx") as temp:
            temp.write(content)
            temp.flush()
            extracted = extract_docx(Path(temp.name))
        return [
            {
                "bank_code": row.bank_code,
                "year": row.normalized_data.get("year") if row.normalized_data else row.raw_year,
                "metric_code": row.normalized_data.get("metric_code")
                if row.normalized_data
                else row.raw_label,
                "value": row.normalized_data.get("value") if row.normalized_data else row.raw_value,
                "unit_code": row.normalized_data.get("unit_code")
                if row.normalized_data
                else row.raw_unit,
                "calendar_system": row.normalized_data.get("calendar_system", "ETHIOPIAN")
                if row.normalized_data
                else "ETHIOPIAN",
                "confidence": "LOW" if row.issues else "HIGH",
                "notes": "; ".join(row.issues),
            }
            for row in extracted
            if row.record_type == "STATISTIC"
        ]

    @staticmethod
    def _validate(
        raw: dict[str, Any],
        banks: dict[str, Bank],
        metrics: dict[str, MetricDefinition],
        units: dict[str, Unit],
        actor: User,
    ) -> tuple[dict[str, object] | None, list[str]]:
        issues: list[str] = []
        bank_code = str(raw.get("bank_code", "")).strip().upper()
        metric_code = str(raw.get("metric_code", "")).strip().upper()
        unit_code = str(raw.get("unit_code", "")).strip().upper()
        bank = banks.get(bank_code)
        metric = metrics.get(metric_code)
        if not bank:
            issues.append("Unknown bank code")
        if bank and actor.bank_id and actor.bank_id != bank.id:
            issues.append("Bank is outside your assigned scope")
        if not metric:
            issues.append("Unknown metric code")
        if unit_code not in units:
            issues.append("Unknown unit code")
        try:
            year = int(str(raw.get("year", "")))
        except (TypeError, ValueError):
            year = 0
            issues.append("Year must be a number")
        if year and not 1900 <= year <= 2500:
            issues.append("Year is outside the supported range")
        try:
            value = float(str(raw.get("value", "")))
        except (TypeError, ValueError):
            value = 0.0
            issues.append("Value must be numeric")
        calendar = str(raw.get("calendar_system") or "ETHIOPIAN").strip().upper()
        if calendar not in {"ETHIOPIAN", "GREGORIAN"}:
            issues.append("Invalid calendar system")
        confidence = str(raw.get("confidence") or "LOW").strip().upper()
        if confidence not in {"LOW", "MEDIUM", "HIGH"}:
            issues.append("Invalid confidence")
        if issues:
            return None, issues
        assert bank is not None
        return {
            "bank_id": str(bank.id),
            "bank_code": bank_code,
            "year": year,
            "metric_code": metric_code,
            "value": value,
            "unit_code": unit_code,
            "calendar_system": calendar,
            "confidence": confidence,
            "notes": str(raw.get("notes") or ""),
        }, []
