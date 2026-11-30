from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from io import BytesIO, StringIO
from typing import Literal
from uuid import UUID
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog
from app.models.statistic import QualityConfidence, StatisticValue
from app.models.user import User
from app.repositories.report import ReportRepository
from app.schemas.report import ReportFiltersRead, ReportHistoryRead, ReportSummaryRead
from app.services.audit import AuditService
from app.utils.formatting import format_compact_number, format_number

ReportFormat = Literal["csv", "xlsx", "pdf"]
TELEGRAM_BLUE = "229ED9"
EXPORT_HEADERS = [
    "Bank code",
    "Bank",
    "Period",
    "Calendar",
    "Metric code",
    "Metric",
    "Value",
    "Missing",
    "Unit",
    "Currency",
    "Source",
    "Source type",
    "Document",
    "Page or section",
    "Confidence",
    "Version",
    "Approved at",
]


@dataclass(frozen=True, slots=True)
class ReportFilters:
    bank_id: UUID | None = None
    year_from: int | None = None
    year_to: int | None = None
    metric_code: str | None = None
    confidence: QualityConfidence | None = None

    def as_schema(self) -> ReportFiltersRead:
        return ReportFiltersRead(
            bank_id=self.bank_id,
            year_from=self.year_from,
            year_to=self.year_to,
            metric_code=self.metric_code,
            confidence=self.confidence.value if self.confidence else None,
        )


@dataclass(frozen=True, slots=True)
class ReportFile:
    content: bytes
    filename: str
    media_type: str
    record_count: int


def _decimal_text(value: Decimal | None) -> str:
    if value is None:
        return ""
    text = format(value, "f")
    normalized = text.rstrip("0").rstrip(".") if "." in text else text
    return normalized or "0"


def _row(value: StatisticValue) -> list[object]:
    return [
        value.bank.code,
        value.bank.name_en,
        value.reporting_period.label,
        value.reporting_period.calendar_system.value,
        value.metric.code,
        value.metric.name_en,
        _decimal_text(value.value),
        value.is_missing,
        value.unit.code,
        value.currency.code if value.currency else "",
        value.source.title if value.source else "",
        value.source.source_type.value if value.source else "",
        value.source.document_name if value.source else "",
        value.source.page_or_section if value.source else "",
        value.quality_confidence.value if value.quality_confidence else "",
        value.version,
        value.approved_at.isoformat() if value.approved_at else "",
    ]


class ReportService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = ReportRepository(session)
        self.audit = AuditService(session)

    async def _values(self, filters: ReportFilters) -> list[StatisticValue]:
        return await self.repository.list_verified_values(
            bank_id=filters.bank_id,
            year_from=filters.year_from,
            year_to=filters.year_to,
            metric_code=filters.metric_code,
            confidence=filters.confidence,
        )

    async def summary(self, filters: ReportFilters) -> ReportSummaryRead:
        return self._summary(await self._values(filters), filters)

    def _summary(self, values: list[StatisticValue], filters: ReportFilters) -> ReportSummaryRead:
        confidence = Counter(
            value.quality_confidence.value
            for value in values
            if value.quality_confidence is not None
        )
        return ReportSummaryRead(
            approved_records=len(values),
            banks=len({value.bank_id for value in values}),
            metrics=len({value.metric_id for value in values}),
            sources=len({value.source_id for value in values if value.source_id is not None}),
            available_years=sorted({value.reporting_period.year for value in values}),
            confidence_counts={level.value: confidence[level.value] for level in QualityConfidence},
            filters=filters.as_schema(),
        )

    async def export(
        self,
        export_format: ReportFormat,
        filters: ReportFilters,
        *,
        actor: User,
        ip_address: str | None,
    ) -> ReportFile:
        values = await self._values(filters)
        generated_at = datetime.now(UTC)
        date_part = generated_at.date().isoformat()
        filename = f"aapdc-banking-report-{date_part}.{export_format}"
        if export_format == "csv":
            content = self._csv(values)
            media_type = "text/csv; charset=utf-8"
        elif export_format == "xlsx":
            content = self._xlsx(values)
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        else:
            content = self._pdf(values, filters, generated_at, actor.full_name)
            media_type = "application/pdf"
        self.audit.record(
            action="REPORT_EXPORTED",
            entity_type="report",
            entity_id=filename,
            actor_user_id=actor.id,
            new_values={
                "format": export_format.upper(),
                "filename": filename,
                "record_count": len(values),
                "filters": filters.as_schema().model_dump(mode="json"),
            },
            ip_address=ip_address,
        )
        return ReportFile(
            content=content,
            filename=filename,
            media_type=media_type,
            record_count=len(values),
        )

    async def history(self) -> list[ReportHistoryRead]:
        return [self._history_item(log) for log in await self.repository.list_recent_exports()]

    @staticmethod
    def _history_item(log: AuditLog) -> ReportHistoryRead:
        values = log.new_values or {}
        raw_filters = values.get("filters")
        filters = raw_filters if isinstance(raw_filters, dict) else {}
        raw_record_count = values.get("record_count")
        record_count = raw_record_count if isinstance(raw_record_count, int) else 0
        return ReportHistoryRead(
            id=log.id,
            format=str(values.get("format", "")),
            filename=str(values.get("filename", log.entity_id or "report")),
            record_count=record_count,
            filters=ReportFiltersRead.model_validate(filters),
            generated_by_user_id=log.actor_user_id,
            generated_at=log.occurred_at,
        )

    @staticmethod
    def _csv(values: list[StatisticValue]) -> bytes:
        output = StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(EXPORT_HEADERS)
        writer.writerows(_row(value) for value in values)
        return ("\ufeff" + output.getvalue()).encode("utf-8")

    @staticmethod
    def _xlsx(values: list[StatisticValue]) -> bytes:
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Verified statistics"
        sheet.append(EXPORT_HEADERS)
        for cell in sheet[1]:
            cell.fill = PatternFill("solid", fgColor=TELEGRAM_BLUE)
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(vertical="center")
        for value in values:
            row = _row(value)
            row[6] = float(value.value) if value.value is not None else None
            sheet.append(row)
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet["G"][1:]:
            cell.number_format = "#,##0.00"
        widths = [14, 28, 15, 14, 20, 28, 18, 10, 12, 12, 28, 16, 24, 18, 14, 10, 24]
        for index, width in enumerate(widths, start=1):
            sheet.column_dimensions[sheet.cell(row=1, column=index).column_letter].width = width
        output = BytesIO()
        workbook.save(output)
        return output.getvalue()

    def _pdf(
        self,
        values: list[StatisticValue],
        filters: ReportFilters,
        generated_at: datetime,
        generated_by: str,
    ) -> bytes:
        output = BytesIO()
        document = SimpleDocTemplate(
            output,
            pagesize=A4,
            rightMargin=18 * mm,
            leftMargin=18 * mm,
            topMargin=16 * mm,
            bottomMargin=16 * mm,
            title="AAPDC Banking Statistics Report",
            author="Addis Ababa City Administration Plan and Development Bureau",
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "AAPDCTitle",
            parent=styles["Title"],
            textColor=colors.HexColor(f"#{TELEGRAM_BLUE}"),
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            alignment=TA_CENTER,
            spaceAfter=5 * mm,
        )
        heading_style = ParagraphStyle(
            "AAPDCHeading",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#17212B"),
            fontSize=11,
            leading=14,
            spaceBefore=4 * mm,
            spaceAfter=2 * mm,
        )
        summary = self._summary(values, filters)
        story: list[object] = [
            Paragraph("AAPDC", title_style),
            Paragraph(
                "Addis Ababa City Administration Plan and Development Bureau",
                ParagraphStyle("Agency", parent=styles["Normal"], alignment=TA_CENTER),
            ),
            Spacer(1, 3 * mm),
            Paragraph("Banking Statistics Report", heading_style),
            Paragraph(
                f"Generated {generated_at:%Y-%m-%d %H:%M UTC} by {escape(generated_by)}. "
                "Only current approved values are included.",
                styles["BodyText"],
            ),
            Spacer(1, 4 * mm),
        ]
        kpis = Table(
            [
                ["Approved records", "Banks", "Metrics", "Sources"],
                [summary.approved_records, summary.banks, summary.metrics, summary.sources],
            ],
            colWidths=[42 * mm] * 4,
        )
        kpis.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(f"#{TELEGRAM_BLUE}")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D8E5EC")),
                    ("TOPPADDING", (0, 0), (-1, -1), 7),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        story.extend([kpis, Paragraph("Selected scope", heading_style)])
        filter_rows = [
            ["Year range", f"{filters.year_from or 'First'} - {filters.year_to or 'Latest'} E.C."],
            ["Metric", filters.metric_code or "All metrics"],
            ["Confidence", filters.confidence.value if filters.confidence else "All levels"],
        ]
        if values and filters.bank_id:
            filter_rows.insert(0, ["Bank", values[0].bank.name_en])
        scope = Table(filter_rows, colWidths=[38 * mm, 128 * mm])
        scope.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F1F7FA")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D8E5EC")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.extend([scope, Paragraph("Approved record coverage by year", heading_style)])
        story.append(self._year_chart(values))
        ranking = self._ranking_table(values, filters.metric_code)
        if ranking is not None:
            story.extend([Paragraph("Latest-year bank ranking", heading_style), ranking])
        forecast = self._forecast_table(values, filters)
        if forecast is not None:
            story.extend([Paragraph("Three-year linear forecast", heading_style), forecast])
        document.build(story)
        return output.getvalue()

    @staticmethod
    def _year_chart(values: list[StatisticValue]) -> Drawing:
        counts = Counter(value.reporting_period.year for value in values)
        height = max(48, len(counts) * 20 + 12)
        drawing = Drawing(470, height)
        maximum = max(counts.values(), default=1)
        for index, (year, count) in enumerate(sorted(counts.items())):
            y = height - 18 - index * 20
            width = (count / maximum) * 330
            drawing.add(String(0, y + 2, str(year), fontName="Helvetica", fontSize=8))
            drawing.add(
                Rect(
                    38,
                    y,
                    width,
                    11,
                    fillColor=colors.HexColor(f"#{TELEGRAM_BLUE}"),
                    strokeColor=None,
                )
            )
            drawing.add(
                String(
                    44 + width,
                    y + 2,
                    format_number(count),
                    fontName="Helvetica",
                    fontSize=8,
                )
            )
        if not counts:
            drawing.add(String(0, 20, "No approved records match this scope.", fontSize=9))
        return drawing

    @staticmethod
    def _ranking_table(values: list[StatisticValue], requested_metric: str | None) -> Table | None:
        metric_code = requested_metric
        if metric_code is None and any(value.metric.code == "TOTAL_REVENUE" for value in values):
            metric_code = "TOTAL_REVENUE"
        matching = [
            value
            for value in values
            if (metric_code is None or value.metric.code == metric_code)
            and not value.is_missing
            and value.value is not None
        ]
        if not matching:
            return None
        latest_year = max(value.reporting_period.year for value in matching)
        latest = [value for value in matching if value.reporting_period.year == latest_year]
        latest.sort(key=lambda value: value.value or Decimal(0), reverse=True)
        metric_name = latest[0].metric.name_en
        rows: list[list[object]] = [[f"{metric_name} · {latest_year} E.C.", "Value"]]
        rows.extend(
            [
                value.bank.name_en,
                f"{format_compact_number(value.value or Decimal(0))} {value.unit.code}",
            ]
            for value in latest[:10]
        )
        table = Table(rows, colWidths=[110 * mm, 56 * mm])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F7FA")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D8E5EC")),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        return table

    @staticmethod
    def _forecast_table(values: list[StatisticValue], filters: ReportFilters) -> Table | None:
        if filters.bank_id is None or filters.metric_code is None:
            return None
        matching = sorted(
            [value for value in values if value.value is not None and not value.is_missing],
            key=lambda value: value.reporting_period.year,
        )
        if len(matching) < 2:
            return None
        points = [(item.reporting_period.year, float(item.value or 0)) for item in matching]
        mean_year = sum(year for year, _ in points) / len(points)
        mean_value = sum(value for _, value in points) / len(points)
        denominator = sum((year - mean_year) ** 2 for year, _ in points)
        slope = (
            sum((year - mean_year) * (value - mean_value) for year, value in points) / denominator
            if denominator
            else 0
        )
        intercept = mean_value - slope * mean_year
        last_year = points[-1][0]
        unit = matching[-1].unit.code
        rows: list[list[object]] = [["Year", "Projected value"]]
        rows.extend(
            [
                [
                    f"{last_year + step} E.C.",
                    f"{format_compact_number(intercept + slope * (last_year + step))} {unit}",
                ]
                for step in range(1, 4)
            ]
        )
        table = Table(rows, colWidths=[60 * mm, 106 * mm])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F7FA")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D8E5EC")),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        return table
