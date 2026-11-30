from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from docx import Document
from docx.document import Document as DocumentType
from docx.oxml.ns import qn
from lxml import etree


@dataclass(slots=True)
class ExtractedRow:
    record_type: str
    bank_source_name: str | None
    bank_code: str | None
    source_locator: str
    raw_label: str | None
    raw_year: str | None
    raw_value: str | None
    raw_unit: str | None
    normalized_data: dict[str, object] | None
    issues: list[str]
    status: str = "READY"

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


BANKS: tuple[dict[str, Any], ...] = (
    {
        "code": "DBE",
        "name_en": "Development Bank of Ethiopia",
        "name_am": "የኢትዮጵያ ልማት ባክ",
        "short_name": "DBE",
        "bank_type": "DEVELOPMENT",
        "ownership_type": "GOVERNMENT",
    },
    {
        "code": "WEGAGEN",
        "name_en": "Wegagen Bank",
        "name_am": "ወጋገን ባክ",
        "short_name": "Wegagen",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "TSEHAY",
        "name_en": "Tsehay Bank",
        "name_am": "ፀሐይ ባክ",
        "short_name": "Tsehay",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "LION",
        "name_en": "Lion International Bank",
        "name_am": "አንበሳ ኢንተርናሽናል ባክ",
        "short_name": "Lion",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "GADAA",
        "name_en": "Gadaa Bank",
        "name_am": "ገዳ ባክ",
        "short_name": "Gadaa",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "NIB",
        "name_en": "Nib International Bank",
        "name_am": "ንብ ኢንተርናሽናል ባክ",
        "short_name": "NIB",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "DASHEN",
        "name_en": "Dashen Bank",
        "name_am": "ዳሸን ባክ",
        "short_name": "Dashen",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "RAMIS",
        "name_en": "Ramis Bank",
        "name_am": "ራሚስ ባክ",
        "short_name": "Ramis",
        "bank_type": "INTEREST_FREE",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "AWASH",
        "name_en": "Awash Bank",
        "name_am": "አዋሽ ባክ",
        "short_name": "Awash",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "SOUTH_GLOBAL",
        "name_en": "South Global Bank",
        "name_am": "ደቡብ ግሎባል ባክ",
        "short_name": "South Global",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "ENAT",
        "name_en": "Enat Bank",
        "name_am": "እናት ባክ",
        "short_name": "Enat",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "AHADU",
        "name_en": "Ahadu Bank",
        "name_am": "አሐዱ ባክ",
        "short_name": "Ahadu",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "ADDIS_INTL",
        "name_en": "Addis International Bank",
        "name_am": "አዲስ ኢንተርናሽናል ባክ",
        "short_name": "Addis",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "TSEDEY",
        "name_en": "Tsedey Bank",
        "name_am": "ፀደይ ባክ",
        "short_name": "Tsedey",
        "bank_type": "COMMERCIAL",
        "ownership_type": "OTHER",
    },
    {
        "code": "BERHAN",
        "name_en": "Berhan Bank",
        "name_am": "ብርሃን ባክ",
        "short_name": "Berhan",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "ABYSSINIA",
        "name_en": "Bank of Abyssinia",
        "name_am": "አቢሲንያ ባክ",
        "short_name": "BOA",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "HIBRET",
        "name_en": "Hibret Bank",
        "name_am": "ህብረት ባክ",
        "short_name": "Hibret",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "ZAMZAM",
        "name_en": "ZamZam Bank",
        "name_am": "ዘምዘም ባክ",
        "short_name": "ZamZam",
        "bank_type": "INTEREST_FREE",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "SIINQEE",
        "name_en": "Siinqee Bank",
        "name_am": "ስንቄ ባክ",
        "short_name": "Siinqee",
        "bank_type": "COMMERCIAL",
        "ownership_type": "OTHER",
    },
    {
        "code": "ZEMEN",
        "name_en": "Zemen Bank",
        "name_am": "ዘመን ባክ",
        "short_name": "Zemen",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "GOH",
        "name_en": "Goh Betoch Bank",
        "name_am": "ጎህ ቤቶች ባክ",
        "short_name": "Goh",
        "bank_type": "HOUSING",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "BUNNA",
        "name_en": "Bunna Bank",
        "name_am": "ቡና ባክ",
        "short_name": "Bunna",
        "bank_type": "COMMERCIAL",
        "ownership_type": "PRIVATE",
    },
    {
        "code": "HIJRA",
        "name_en": "Hijra Bank",
        "name_am": "ሂጅራ ባክ",
        "short_name": "Hijra",
        "bank_type": "INTEREST_FREE",
        "ownership_type": "PRIVATE",
    },
)

BANK_BY_CODE = {bank["code"]: bank for bank in BANKS}

PROFILES: dict[str, dict[str, object]] = {
    "WEGAGEN": {
        "year_established": 1997,
        "establishment_calendar": "ETHIOPIAN",
        "headquarters_address": "Kirkos Sub-city, opposite National Stadium, Addis Ababa",
    },
    "TSEHAY": {
        "year_established": 2014,
        "establishment_calendar": "ETHIOPIAN",
        "headquarters_address": (
            "Kirkos Sub-city, Woreda 04, Sierra Leone Street, Meaza Desalegn Building, Addis Ababa"
        ),
    },
    "LION": {
        "year_established": 2006,
        "establishment_calendar": "ETHIOPIAN",
        "headquarters_address": "Lex Plaza Building, 22 area, Addis Ababa",
    },
    "GADAA": {
        "year_established": 2022,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Kirkos Sub-city, Woreda 03, Addis Ababa",
    },
    "NIB": {"year_established": 1999, "establishment_calendar": "ETHIOPIAN"},
    "DASHEN": {
        "year_established": 1995,
        "establishment_calendar": "ETHIOPIAN",
        "headquarters_address": "Sudan Street, opposite Nib, Addis Ababa",
    },
    "RAMIS": {
        "year_established": 2022,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Flamingo area, Africa Avenue, Addis Ababa",
    },
    "AWASH": {
        "year_established": 1994,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Awash Towers, Sengatera, Addis Ababa",
    },
    "SOUTH_GLOBAL": {
        "year_established": 2012,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": (
            "National Tower, behind Ethiopia Hotel, Kirkos Sub-city, Addis Ababa"
        ),
    },
    "ENAT": {
        "year_established": 2013,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Enat Tower, Jomo Kenyatta Street, Addis Ababa",
    },
    "ADDIS_INTL": {
        "year_established": 2011,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Zekuala Complex, Jomo Kenyatta Street, Addis Ababa",
    },
    "TSEDEY": {
        "year_established": 2022,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Lideta Sub-city, Woreda 07, Sudan Street, Addis Ababa",
    },
    "BERHAN": {
        "year_established": 2022,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "TK Building, Bole Airport area, Addis Ababa",
    },
    "ABYSSINIA": {
        "year_established": 1996,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Leghar, Addis Ababa",
    },
    "HIBRET": {
        "year_established": 1998,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Lideta Sub-city, Addis Ababa",
    },
    "ZAMZAM": {
        "year_established": 2013,
        "establishment_calendar": "ETHIOPIAN",
        "headquarters_address": "Bole Wollo Sefer, Addis Ababa",
    },
    "SIINQEE": {
        "year_established": 2023,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Kazanchis, Addis Ababa",
    },
    "ZEMEN": {
        "year_established": 2008,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Mexico, Ras Abebe Aregay Avenue, Addis Ababa",
    },
    "BUNNA": {
        "year_established": 2009,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Rwanda Road, Wollo Sefer, Bole Sub-city, Woreda 02, Addis Ababa",
    },
    "HIJRA": {
        "year_established": 2021,
        "establishment_calendar": "GREGORIAN",
        "headquarters_address": "Bole Olympia, Africa Avenue, Addis Ababa",
    },
}

BRANCHES: dict[str, tuple[int, int, int]] = {
    "TSEHAY": (37, 54, 91),
    "LION": (97, 34, 131),
    "GADAA": (40, 60, 100),
    "NIB": (188, 45, 233),
    "RAMIS": (8, 4, 12),
    "SOUTH_GLOBAL": (139, 98, 237),
    "ENAT": (78, 140, 218),
    "ADDIS_INTL": (77, 90, 167),
    "TSEDEY": (68, 627, 695),
    "BERHAN": (156, 221, 377),
    "ABYSSINIA": (294, 349, 643),
    "HIBRET": (221, 279, 500),
    "ZAMZAM": (48, 14, 62),
    "SIINQEE": (82, 506, 588),
    "ZEMEN": (88, 50, 138),
    "BUNNA": (140, 306, 446),
}

INFRASTRUCTURE: dict[str, dict[str, object]] = {
    "WEGAGEN": {
        "headquarters_ownership": "OWNED",
        "building_name": "Wegagen Tower",
        "cost": "859000000",
        "number_of_floors": 23,
    },
    "LION": {
        "headquarters_ownership": "OWNED",
        "building_name": "Seket and Mekelle Adihaki buildings",
        "cost": "133638337",
        "height_meters": "30",
        "notes": "Combined construction cost; the second building is 18 meters high.",
    },
    "GADAA": {"headquarters_ownership": "PURCHASED", "cost": "295417349.71", "number_of_floors": 9},
    "NIB": {
        "headquarters_ownership": "OWNED",
        "cost": "2000000000",
        "number_of_floors": 37,
        "basement_floors": 4,
    },
    "RAMIS": {"headquarters_ownership": "PURCHASED", "number_of_floors": 9},
    "AWASH": {
        "headquarters_ownership": "OWNED",
        "building_name": "Awash Towers",
        "cost": "167974000",
        "number_of_floors": 18,
        "basement_floors": 2,
    },
    "SOUTH_GLOBAL": {"headquarters_ownership": "RENTED", "building_name": "National Tower"},
    "ADDIS_INTL": {"headquarters_ownership": "RENTED", "building_name": "Zekuala Complex"},
    "TSEDEY": {
        "headquarters_ownership": "UNDER_CONSTRUCTION",
        "cost": "3951414947.41",
        "number_of_floors": 31,
        "basement_floors": 4,
        "status": "Under construction",
    },
    "BERHAN": {"headquarters_ownership": "RENTED", "building_name": "TK Building"},
    "ABYSSINIA": {
        "headquarters_ownership": "OWNED",
        "building_name": "Head Office",
        "number_of_floors": 15,
    },
    "HIBRET": {
        "headquarters_ownership": "OWNED",
        "cost": "2500000000",
        "number_of_floors": 32,
        "basement_floors": 1,
    },
    "ZAMZAM": {"headquarters_ownership": "RENTED"},
    "SIINQEE": {"headquarters_ownership": "OWNED", "building_name": "Odaa Tower"},
    "ZEMEN": {
        "headquarters_ownership": "OWNED",
        "cost": "2000000000",
        "number_of_floors": 31,
        "basement_floors": 3,
        "notes": "The document states construction cost is more than ETB 2 billion.",
    },
    "BUNNA": {"headquarters_ownership": "OWNED", "cost": "440100000", "number_of_floors": 8},
    "HIJRA": {"headquarters_ownership": "PURCHASED", "cost": "158497676", "number_of_floors": 9},
}

BOUNDARIES = (
    (19, "DBE"),
    (39, "WEGAGEN"),
    (104, "TSEHAY"),
    (197, "LION"),
    (229, "GADAA"),
    (269, "NIB"),
    (311, "DASHEN"),
    (348, "RAMIS"),
    (361, "AWASH"),
    (382, "SOUTH_GLOBAL"),
    (424, "ENAT"),
    (462, "AHADU"),
    (480, "ADDIS_INTL"),
    (533, "TSEDEY"),
    (570, "BERHAN"),
    (610, "ABYSSINIA"),
    (664, "HIBRET"),
    (688, "ZAMZAM"),
    (733, "SIINQEE"),
    (748, "ZEMEN"),
    (782, "GOH"),
    (798, "BUNNA"),
    (841, "HIJRA"),
)

MISSING_VALUES = {"", "-", "—", "–", "n/a", "na", "የለም", "none"}  # noqa: RUF001


def _compact(value: object) -> str:
    return " ".join(str(value).replace("\xa0", " ").split()) if value is not None else ""


def _parse_decimal(raw: object) -> Decimal | None:
    text = _compact(raw).lower()
    if text in MISSING_VALUES or "#ref!" in text:
        return None
    negative = text.startswith("(") and text.endswith(")")
    bare_number = text.strip("()%")
    try:
        value = Decimal(bare_number)
        return -value if negative else value
    except InvalidOperation:
        pass
    text = re.sub(r"[^0-9,\.\-]", "", text.strip("()"))
    if not text or text == "-":
        return None
    if re.fullmatch(r"\d{1,3}(?:\.\d{3}){1,}", text):
        text = text.replace(".", "")
    elif "," in text and "." not in text and re.fullmatch(r"\d+,\d", text):
        text = text.replace(",", ".")
    else:
        text = text.replace(",", "")
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    return -value if negative else value


def _metric_for_label(label: str) -> str | None:
    key = re.sub(r"\s+", "", label).lower()
    if "#ref" in key:
        return None
    if "ጠቅላላገቢ" in key or "totalrevenue" in key:
        return "TOTAL_REVENUE"
    if "ጠቅላላወጪ" in key or "totalexpense" in key:
        return "TOTAL_EXPENSE"
    if "ሌሎችአጠቃላይገቢ" in key or "othercomprehensive" in key:
        return "OTHER_COMPREHENSIVE_INCOME"
    if "ከታክስበኋላ" in key or "ከግብርበኋላ" in key or "aftertax" in key:
        return "PROFIT_AFTER_TAX"
    if "ከታክስበፊት" in key or "ከግብርበፊት" in key or "beforetax" in key:
        return "PROFIT_BEFORE_TAX"
    if "የተጣራገቢ" in key or "netincome" in key:
        return "NET_INCOME"
    if "ትርፍ" in key or key == "profit":
        return "PROFIT"
    if "ጠቅላላካፒታል" in key or "totalcapital" in key:
        return "TOTAL_CAPITAL"
    if "አጠቃላይካፒታል" in key:
        return "TOTAL_CAPITAL"
    if "ደንበኞች" in key and ("ብዛት" in key or "ቁጥር" in key):
        return "CUSTOMER_COUNT"
    if "የደንበኛ" in key and "ተቀማጭ" in key:
        return "CUSTOMER_DEPOSITS"
    if "የደንበኞች" in key and "ተቀማጭ" in key:
        return "CUSTOMER_DEPOSITS"
    if "የባንክተቀማጭ" in key or "bankdeposit" in key:
        return "BANK_DEPOSITS"
    if "ያልተሰበ" in key or "የማይሰበ" in key or "(npl)" in key:
        return "NPL"
    if key == "npl":
        return "NPL"
    if "ያልተከፈለብድር" in key:
        return "LOANS_IN_ARREARS"
    if key == "ብድር" or "outstandingloans" in key:
        return "LOANS"
    if "ውጤታማ" in key and "ወለድ" in key:
        return "EFFECTIVE_LOAN_INTEREST_RATE"
    if "የባንክወለድ" in key or "የባንኩወለድ" in key or "bankinterest" in key:
        return "BANK_INTEREST_RATE"
    if "የወለድገቢ" in key or "የኢንተርኔትገቢ" in key or "interestincome" in key or "ትርፍገቢ" in key:
        return "INTEREST_INCOME"
    if "ውጭምንዛ" in key or "foreignexchange" in key:
        return "FOREIGN_EXCHANGE"
    if "ታክስ" in key or "ግብር" in key or "ግብሮ" in key or "tax" in key:
        return "TAX_PAID"
    if "eps" in key or "አንድአክሲዮን" in key:
        return "EPS"
    if "ጠቅላላሀብት" in key:
        return "TOTAL_ASSETS"
    return None


def _source_unit(label: str, default: str) -> str:
    key = label.lower()
    if "%" in key or "መቶኛ" in key or "ወለድ መጠን" in key or "ወለድ ተመን" in key:
        return "PERCENT"
    if "ቢሊዮን" in key or "billion" in key:
        return "BILLION_ETB"
    if "ሚሊ" in key or "million" in key:
        return "MILLION_ETB"
    if "በቁጥር" in key or "ብዛት" in key:
        return "COUNT"
    return default


def _base_value(value: Decimal, unit: str) -> Decimal:
    if unit == "THOUSAND_ETB":
        return value * Decimal(1000)
    if unit == "MILLION_ETB":
        return value * Decimal(1000000)
    if unit == "BILLION_ETB":
        return value * Decimal(1000000000)
    if unit == "PERCENT" and abs(value) <= Decimal("1"):
        return value * Decimal(100)
    return value


def _stat_row(
    *,
    code: str,
    locator: str,
    label: str,
    year: int,
    raw: object,
    unit: str,
    issues: list[str] | None = None,
    force_missing: bool = False,
) -> ExtractedRow:
    problems = list(issues or [])
    value = None if force_missing else _parse_decimal(raw)
    raw_text = _compact(raw)
    is_missing = force_missing or raw_text.lower() in MISSING_VALUES
    metric = _metric_for_label(label)
    if metric is None:
        problems.append("No deterministic metric mapping exists for the source label.")
    if value is None and not is_missing:
        problems.append("The source value is invalid or cannot be parsed safely.")
    normalized: dict[str, object] | None = None
    if metric is not None and (value is not None or is_missing):
        base = None if value is None else _base_value(value, unit)
        normalized = {
            "metric_code": metric,
            "calendar_system": "ETHIOPIAN",
            "year": year,
            "value": None if base is None else str(base),
            "is_missing": value is None,
            "unit_code": "PERCENT"
            if unit == "PERCENT"
            else ("COUNT" if unit == "COUNT" else "ETB"),
        }
    return ExtractedRow(
        record_type="STATISTIC",
        bank_source_name=BANK_BY_CODE[code]["name_en"],
        bank_code=code,
        source_locator=locator,
        raw_label=label,
        raw_year=str(year),
        raw_value=raw_text,
        raw_unit=unit,
        normalized_data=normalized,
        issues=problems,
        status="READY" if not problems else ("ERROR" if normalized is None else "NEEDS_REVIEW"),
    )


def _foundation_rows() -> list[ExtractedRow]:
    rows: list[ExtractedRow] = []
    for bank in BANKS:
        code = str(bank["code"])
        rows.append(
            ExtractedRow(
                "BANK",
                str(bank["name_en"]),
                code,
                f"bank-section:{code}",
                "bank",
                None,
                str(bank["name_en"]),
                None,
                dict(bank),
                [],
                "READY",
            )
        )
        profile = PROFILES.get(code)
        if profile:
            rows.append(
                ExtractedRow(
                    "BANK_PROFILE",
                    str(bank["name_en"]),
                    code,
                    f"bank-section:{code}:profile",
                    "profile",
                    None,
                    None,
                    None,
                    profile,
                    [],
                    "READY",
                )
            )
        branch = BRANCHES.get(code)
        if branch:
            aa, regional, total = branch
            rows.append(
                ExtractedRow(
                    "BRANCH",
                    str(bank["name_en"]),
                    code,
                    f"bank-section:{code}:branches",
                    "branch distribution",
                    "2026",
                    f"{aa}/{regional}/{total}",
                    "COUNT",
                    {
                        "calendar_system": "GREGORIAN",
                        "year": 2026,
                        "addis_ababa_branches": aa,
                        "regional_branches": regional,
                        "nationwide_total_branches": total,
                    },
                    [
                        "The document describes these as current counts; reporting year "
                        "2026 is inferred from its analysis date."
                    ],
                    "NEEDS_REVIEW",
                )
            )
        infrastructure = INFRASTRUCTURE.get(code)
        if infrastructure:
            rows.append(
                ExtractedRow(
                    "INFRASTRUCTURE",
                    str(bank["name_en"]),
                    code,
                    f"bank-section:{code}:infrastructure",
                    "headquarters infrastructure",
                    None,
                    None,
                    "ETB",
                    infrastructure,
                    [],
                    "READY",
                )
            )
    rows.extend(
        [
            ExtractedRow(
                "BRANCH",
                "Wegagen Bank",
                "WEGAGEN",
                "paragraphs:42,46,51",
                "conflicting current branch totals",
                "2026",
                "387 / 455",
                "COUNT",
                None,
                ["The document gives two conflicting totals; human confirmation is required."],
                "NEEDS_REVIEW",
            ),
            ExtractedRow(
                "BRANCH",
                "Dashen Bank",
                "DASHEN",
                "paragraphs:317-318",
                "branch distribution",
                "2026",
                "total=296; Addis Ababa=16 floors",
                "COUNT",
                None,
                ["The Addis Ababa value is explicitly described as a likely source-column error."],
                "NEEDS_REVIEW",
            ),
        ]
    )
    return rows


TABLE_SPECS: dict[int, tuple[str, int, str, int, int]] = {
    0: ("DBE", 0, "BILLION_ETB", 1, 5),
    8: ("TSEHAY", 0, "ETB", 1, 3),
    13: ("RAMIS", 0, "ETB", 1, 3),
    15: ("AWASH", 1, "MILLION_ETB", 2, 5),
    17: ("SOUTH_GLOBAL", 0, "THOUSAND_ETB", 1, 5),
    19: ("ENAT", 0, "ETB", 1, 5),
    21: ("AHADU", 0, "ETB", 1, 5),
    25: ("HIBRET", 0, "THOUSAND_ETB", 1, 5),
    28: ("SIINQEE", 0, "ETB", 1, 3),
    32: ("BUNNA", 0, "ETB", 1, 5),
}


def _native_table_rows(document: DocumentType) -> list[ExtractedRow]:
    result: list[ExtractedRow] = []
    for table_index, (
        code,
        label_column,
        default_unit,
        first_value_column,
        count,
    ) in TABLE_SPECS.items():
        table = document.tables[table_index]
        headers = [_compact(cell.text) for cell in table.rows[0].cells]
        years: list[int] = []
        for header in headers[first_value_column : first_value_column + count]:
            match = re.search(r"20(?:13|14|15|16|17)", header)
            years.append(int(match.group()) if match else 0)
        for row_index, row in enumerate(table.rows[1:], start=1):
            cells = [_compact(cell.text) for cell in row.cells]
            label = cells[label_column]
            if not label:
                continue
            combined: tuple[str, str] | None = None
            if code == "BUNNA" and " / " in label:
                if "ደንበኞች" in label:
                    combined = ("የደንበኞች ተቀማጭ", "የባንክ ተቀማጭ")
                elif "ውጭ ምንዛሬ" in label:
                    combined = ("የውጭ ምንዛሬ ክምችት", "የተጣራ ገቢ")
                elif "EPS" in label:
                    combined = ("EPS", "ለመንግስት የተከፈለ ታክስ")
            for offset, year in enumerate(years):
                if year == 0:
                    continue
                raw = cells[first_value_column + offset]
                locator = (
                    f"table:{table_index}:row:{row_index}:column:{first_value_column + offset}"
                )
                if combined:
                    parts = [part.strip() for part in raw.split("/")]
                    if len(parts) != 2:
                        result.append(
                            _stat_row(
                                code=code,
                                locator=locator,
                                label=label,
                                year=year,
                                raw=raw,
                                unit=default_unit,
                                issues=[
                                    "Combined source field could not be split into its "
                                    "two named metrics."
                                ],
                            )
                        )
                        continue
                    for part_label, part in zip(combined, parts, strict=True):
                        result.append(
                            _stat_row(
                                code=code,
                                locator=locator,
                                label=part_label,
                                year=year,
                                raw=part,
                                unit="ETB",
                            )
                        )
                    continue
                issues: list[str] = []
                unit = _source_unit(label, default_unit)
                if (
                    code == "SOUTH_GLOBAL"
                    and unit != "PERCENT"
                    and _metric_for_label(label) != "CUSTOMER_COUNT"
                ):
                    issues.append(
                        "Unit is not stated in the table; thousand ETB is inferred "
                        "from the magnitude and narrative values."
                    )
                if code == "RAMIS" and ("ውጤታማ" in label or "NPL" in label):
                    issues.append(
                        "The source label/value pairing duplicates or conflicts with "
                        "another row and requires review."
                    )
                if code == "SIINQEE" and "በሚሊዮን" in label:
                    unit = "MILLION_ETB"
                if (
                    code == "SIINQEE"
                    and _metric_for_label(label) == "TAX_PAID"
                    and raw.startswith("-")
                ):
                    issues.append(
                        "Negative tax paid is questionable and requires source verification."
                    )
                if code == "SOUTH_GLOBAL" and "የኢንተርኔት ገቢ" in label:
                    issues.append(
                        "The Amharic label literally says internet income; it is mapped "
                        "to interest income based on the report's banking metric template."
                    )
                result.append(
                    _stat_row(
                        code=code,
                        locator=locator,
                        label=label,
                        year=year,
                        raw=raw,
                        unit=unit,
                        issues=issues,
                    )
                )
    return result


def _special_stat_rows() -> list[ExtractedRow]:
    rows: list[ExtractedRow] = []

    def series(
        code: str,
        locator: str,
        label: str,
        years: list[int],
        values: Sequence[object],
        unit: str,
        issues: list[str] | None = None,
    ) -> None:
        for year, value in zip(years, values, strict=True):
            rows.append(
                _stat_row(
                    code=code,
                    locator=locator,
                    label=label,
                    year=year,
                    raw=value,
                    unit=unit,
                    issues=issues,
                )
            )

    years5 = [2013, 2014, 2015, 2016, 2017]
    series(
        "WEGAGEN",
        "paragraphs:60-64",
        "ጠቅላላ ገቢ",
        years5,
        ["5.01", "5.10", "6.96", "9.76", "13.49"],
        "BILLION_ETB",
    )
    series(
        "WEGAGEN",
        "paragraphs:67-71",
        "ጠቅላላ ወጪ",
        years5,
        ["4.81", "4.53", "5.77", "7.54", "9.62"],
        "BILLION_ETB",
    )
    series(
        "WEGAGEN",
        "paragraphs:74-78",
        "ከግብር በፊት ትርፍ",
        years5,
        ["193.12", "572.28", "1190", "2220", "3870"],
        "MILLION_ETB",
    )
    for label, values in [
        ("የደንበኞች ተቀማጭ", [3.92, 4.05, 5.42, 7.17, 8.45]),
        ("ጠቅላላ ካፒታል", [0.55, 0.47, 1.10, 1.01, 4.00]),
        ("ብድር", [31.49, 33.91, 42.79, 52.12, 66.48]),
        ("የባንክ ተቀማጭ", [1.91, 2.40, 7.96, 2.01, 2.50]),
        ("NPL", [0.13, 0.55, 0.82, 1.60, 2.78]),
        ("የውጭ ምንዛሬ ክምችት", [0.19, 0.57, 1.19, 2.22, 3.87]),
        ("ለመንግስት የሚከፈል ግብር", [0.06, 0.03, 0.35, 0.64, 1.09]),
    ]:
        series("WEGAGEN", "tables:3-7", label, years5, values, "BILLION_ETB")
    years3 = [2015, 2016, 2017]
    series(
        "TSEHAY", "paragraphs:115-117", "ጠቅላላ ገቢ", years3, [92135407, 772517344, 1032680183], "ETB"
    )
    series(
        "TSEHAY", "paragraphs:121-123", "ጠቅላላ ወጪ", years3, [578554725, 953987265, 1304080736], "ETB"
    )
    series(
        "TSEHAY", "paragraphs:129-131", "የወለድ ገቢ", years3, [66923672, 327508270, 653794865], "ETB"
    )
    series(
        "TSEHAY",
        "paragraphs:134-136",
        "ሌሎች አጠቃላይ ገቢዎች",
        years3,
        [170818746, 211270802, 32576299],
        "ETB",
    )
    series("TSEHAY", "paragraphs:144-146", "ለመንግስት የተከፈለ ታክስ", years3, ["-", "-", 15379723], "ETB")
    return rows


CHART_UNITS = {
    "TSEHAY": "ETB",
    "ADDIS_INTL": "THOUSAND_ETB",
    "TSEDEY": "MILLION_ETB",
    "BERHAN": "THOUSAND_ETB",
    "ABYSSINIA": "ETB",
    "ZAMZAM": "ETB",
    "ZEMEN": "MILLION_ETB",
    "HIJRA": "ETB",
}


def _bank_for_paragraph(index: int) -> str | None:
    result = None
    for start, code in BOUNDARIES:
        if start <= index:
            result = code
        else:
            break
    return result


def _chart_rows(document: DocumentType) -> list[ExtractedRow]:
    rows: list[ExtractedRow] = []
    ns = {"c": "http://schemas.openxmlformats.org/drawingml/2006/chart"}
    for paragraph_index, paragraph in enumerate(document.paragraphs):
        code = _bank_for_paragraph(paragraph_index)
        if code not in CHART_UNITS:
            continue
        for chart in paragraph._p.xpath(".//c:chart"):
            part = document.part.related_parts[chart.get(qn("r:id"))]
            root = etree.fromstring(part.blob)
            for series_index, chart_series in enumerate(root.xpath(".//c:ser", namespaces=ns)):
                label = " ".join(chart_series.xpath("./c:tx//c:v/text()", namespaces=ns)).strip()
                categories = chart_series.xpath("./c:cat//c:v/text()", namespaces=ns)
                values = chart_series.xpath("./c:val//c:v/text()", namespaces=ns)
                if not label or label == "#REF!":
                    rows.append(
                        ExtractedRow(
                            "UNMAPPED_CHART_SERIES",
                            BANK_BY_CODE[code]["name_en"],
                            code,
                            f"chart:{part.partname}:series:{series_index}",
                            label or None,
                            None,
                            str(values),
                            None,
                            None,
                            ["Broken or unnamed chart series cannot be mapped."],
                            "ERROR",
                        )
                    )
                    continue
                years = []
                for category in categories[:5]:
                    match = re.search(r"20(?:13|14|15|16|17)", category)
                    if match:
                        years.append(int(match.group()))
                if not years:
                    continue
                issues: list[str] = []
                unit = _source_unit(label, CHART_UNITS[code])
                if code in {"ADDIS_INTL", "BERHAN"} and unit == "THOUSAND_ETB":
                    issues.append(
                        "The source omits the monetary scale; thousand ETB is inferred "
                        "from financial magnitude."
                    )
                if code == "ZEMEN" and unit != "PERCENT":
                    issues.append(
                        "The workbook says million ETB, but the resulting magnitude is "
                        "implausible; verify the source unit."
                    )
                if code == "TSEDEY" and label.startswith("ከግብር በኋላ"):
                    issues.append(
                        "The series is labeled profit after tax but contains 7% values; "
                        "mapping is questionable."
                    )
                if "ትርፍ ገቢ" in label:
                    issues.append(
                        "Interest-free-bank profit income is retained under the closest "
                        "metric and needs review."
                    )
                for year, raw in zip(years, values[: len(years)], strict=False):
                    corrected: object = raw
                    correction_issue: list[str] = []
                    metric = _metric_for_label(label)
                    if code == "TSEDEY" and metric in {"PROFIT_BEFORE_TAX", "NPL"} and year == 2017:
                        corrected = f"-{raw}"
                        correction_issue.append(
                            "Negative sign restored from the embedded workbook source cell."
                        )
                    if (
                        code == "HIJRA"
                        and metric in {"PROFIT", "NET_INCOME", "PROFIT_BEFORE_TAX"}
                        and year in {2013, 2014}
                    ):
                        corrected = f"-{raw}"
                        correction_issue.append(
                            "Negative sign restored from the embedded workbook source cell."
                        )
                    if (
                        code == "ZAMZAM"
                        and metric in {"PROFIT", "NET_INCOME", "PROFIT_BEFORE_TAX"}
                        and year in {2013, 2014, 2015}
                    ):
                        corrected = f"-{raw}"
                        correction_issue.append(
                            "Negative sign restored by the document's revenue-minus-expense values."
                        )
                    rows.append(
                        _stat_row(
                            code=code,
                            locator=f"chart:{part.partname}:series:{series_index}",
                            label=label,
                            year=year,
                            raw=corrected,
                            unit=unit,
                            issues=issues + correction_issue,
                        )
                    )
    return rows


def _raster_rows() -> list[ExtractedRow]:
    rows: list[ExtractedRow] = []
    years5 = [2013, 2014, 2015, 2016, 2017]

    def add(
        code: str,
        image: int,
        label: str,
        values: list[object],
        unit: str = "THOUSAND_ETB",
        issues: list[str] | None = None,
        years: list[int] | None = None,
    ) -> None:
        base_issues = list(issues or [])
        if unit == "THOUSAND_ETB":
            base_issues.append(
                "Raster chart has no explicit unit; thousand ETB is inferred from "
                "financial magnitude."
            )
        for year, value in zip(years or years5, values, strict=True):
            rows.append(
                _stat_row(
                    code=code,
                    locator=f"media:image{image}.png",
                    label=label,
                    year=year,
                    raw=value,
                    unit=unit,
                    issues=base_issues,
                )
            )

    add("LION", 3, "ጠቅላላ ገቢ", [4134809, 3942869, 4639916, 5500000, 9478686])
    add(
        "LION",
        3,
        "ጠቅላላ ወጪ",
        ["3,720,?", 3632224, 3892814, 4659340, 7655067],
        issues=["The 2013 data label overlaps another label and is not fully legible."],
    )
    add("LION", 4, "ከግብር በፊት ትርፍ", [414081, 310645, 747102, 940660, 1823619])
    add("LION", 6, "የደንበኛ ተቀማጭ", [3683621, 3788259, 4169595, 4481307, 6344177])
    add("LION", 6, "የባንክ ተቀማጭ", [487017, 1815049, 2163540, 1163512, 1658582])
    add("LION", 7, "የወለድ ገቢ", [326550, 600294, 769199, "563348.39", 1632282])
    add("LION", 7, "NPL", [334541, 268815, 489524, 788166, 1425240])
    add(
        "LION",
        8,
        "የውጭ ምንዛሬ ክምችት",
        [414081, 310645, 747102, 940660, 1823619],
        issues=["Series duplicates profit-before-tax values and requires verification."],
    )
    add("LION", 8, "ለመንግስት የሚከፈል ግብር", [79541, 41830, 257578, 152490, 398379])
    rows.append(
        ExtractedRow(
            "UNMAPPED_CHART_SERIES",
            "Lion International Bank",
            "LION",
            "media:image5.png",
            "three conflicting series under effective loan rate and total capital heading",
            None,
            "25,992,004..43,957,679 / 3,344,203..6,423,087 / 3,510,111..6,967,045",
            None,
            None,
            [
                "Chart contains three currency-sized series for a two-metric heading; "
                "do not guess mappings."
            ],
            "NEEDS_REVIEW",
        )
    )

    years3 = [2015, 2016, 2017]
    add(
        "GADAA",
        9,
        "ጠቅላላ ገቢ",
        ["111437793.62", "790564412.19", "1673872302.78"],
        "ETB",
        years=years3,
    )
    add(
        "GADAA",
        9,
        "ጠቅላላ ወጪ",
        ["246273712.92", "689295640.20", "1229081920.65"],
        "ETB",
        years=years3,
    )
    add(
        "GADAA",
        10,
        "ከግብር በፊት ትርፍ",
        ["(134835919.30)", "101268771.98", "444790382.13"],
        "ETB",
        years=years3,
    )
    add(
        "GADAA",
        13,
        "NPL",
        ["(134835919.30)", "101268771.98", "444790382.13"],
        "ETB",
        ["Series duplicates profit-before-tax values and requires verification."],
        years3,
    )
    add(
        "GADAA",
        13,
        "የውጭ ምንዛሬ ክምችት",
        ["(84291941.36)", 90151064, "342756365.49"],
        "ETB",
        years=years3,
    )
    add(
        "GADAA",
        14,
        "ለመንግስት የሚከፈል ግብር",
        [1, "-", "57896525.24"],
        "ETB",
        ["Chart also contains a #REF! series and the 2015 value of 1 is questionable."],
        years3,
    )
    rows.append(
        ExtractedRow(
            "UNMAPPED_CHART_SERIES",
            "Gadaa Bank",
            "GADAA",
            "media:images10-12.png",
            "conflicting after-tax/effective-rate/deposit series",
            None,
            "15% labels; 807,817,034.54..1,779,510,581.72; partially obscured deposit labels",
            None,
            None,
            ["Source labels conflict with currency-sized values or are obscured."],
            "NEEDS_REVIEW",
        )
    )

    add("NIB", 15, "ጠቅላላ ገቢ", [5817415, 7005399, 8934550, 10810640, 11136800])
    add("NIB", 15, "ጠቅላላ ወጪ", [4198876, 5242600, 6961000, 9605900, 14181200])
    add("NIB", 16, "ከግብር በፊት ትርፍ", [1200768, 1393898, 1579215, 957970, 2977892])
    add("NIB", 18, "ጠቅላላ ካፒታል", [43537890, 49758078, 53271048, 48472677, 51337461])
    add("NIB", 19, "የደንበኛ ተቀማጭ", [5226840, 6132281, 7978214, 9653205, 9167824])
    add("NIB", 19, "የባንክ ተቀማጭ", [872400, 1130700, 1034200, 3572300, 2510100])
    add(
        "NIB",
        20,
        "NPL",
        [1200768, 1393898, 1579215, 957970, 2895079],
        issues=["Series closely duplicates profit-before-tax and requires verification."],
    )
    add("NIB", 20, "የውጭ ምንዛሬ ክምችት", [1623548, 1762801, 1973512, 1204880, 2977892])
    add("NIB", 21, "ለመንግስት የሚከፈል ግብር", [406938, 424153, 466712, 247860, "-"])
    rows.append(
        ExtractedRow(
            "UNMAPPED_CHART_SERIES",
            "Nib International Bank",
            "NIB",
            "media:image17.png",
            "effective loan interest rate chart",
            None,
            "7,013,677..10,367,316 and partial second series",
            None,
            None,
            ["Currency-sized chart series cannot be a percentage without a source correction."],
            "NEEDS_REVIEW",
        )
    )

    add("DASHEN", 22, "ጠቅላላ ገቢ", [10259414, 12906420, 17924093, 23581198, 31592275])
    add("DASHEN", 23, "ጠቅላላ ወጪ", [8533167, 10001858, 14363006, 18695107, 25693873])
    add("DASHEN", 23, "ከግብር በፊት ትርፍ", [1726247, 2904562, 3561087, 4886091, 5898402])
    add("DASHEN", 24, "ከግብር በኋላ ትርፍ", [10125089, 14380420, 19318541, 23927029, 28735546])
    add(
        "DASHEN", 24, "ውጤታማ የብድር የወለድ መጠን", ["12.5%", "12.6%", "13.4%", "15.3%", "16.2%"], "PERCENT"
    )
    add("DASHEN", 25, "የደንበኛ ተቀማጭ", [7964250, 9854633, 13407751, 17442190, 21683211])
    add("DASHEN", 26, "የባንክ ተቀማጭ", [63903280, 78015583, 100198173, 114285170, 134028758])
    add("DASHEN", 26, "የወለድ ገቢ", [2938975, 10681415, 16366437, 13232731, "-"])
    add("DASHEN", 27, "NPL", [5906593, 8412154, 12709713, 17196381, 20736452])
    add("DASHEN", 27, "የውጭ ምንዛሬ ክምችት", [2426, 3803785, 5016753, 6362872, 6684302])
    add("DASHEN", 28, "ለመንግስት የሚከፈል ግብር", [700557, 899223, 1455666, 1476781, 785899])
    return rows


def _goh_rows() -> list[ExtractedRow]:
    rows: list[ExtractedRow] = []
    years = [2013, 2014, 2015, 2016, 2017]
    series: tuple[tuple[str, list[object]], ...] = (
        ("ጠቅላላ ገቢ", ["-", "121.7", "212.6", "414.1", "475.552"]),
        ("ጠቅላላ ወጪ", ["-", "113.8", "206.2", "330.7", "406.65947147"]),
        ("ትርፍ", ["-", "7.9", "5.061", "80.093", "65.52552853"]),
        ("የባንክ ወለድ ተመን", ["-", "7%", "7%", "7%", "7%"]),
        ("ጠቅላላ ካፒታል", ["-", "1210.176", "1545.244", "1682.657", "1887.971"]),
        ("የደንበኛ ተቀማጭ", ["-", "256.6", "911.802", "1024.353", "1318.496"]),
        ("የባንክ ተቀማጭ", ["-", "430.467", "216.613", "76.6692", "73.045"]),
        ("የወለድ ገቢ", ["-", "69.426", "164.042", "273.266", "313.311"]),
        ("NPL", ["-", "-", "-", "1.55183", "1.5728"]),
        ("የውጭ ምንዛሬ ክምችት", ["-", "0.1621", "3", "2.269378", "6.487297"]),
        ("የተጣራ ገቢ", ["-", "120.035", "176.025", "341.483", "3367"]),
        ("ከግብር በፊት ገቢ", ["-", "7.9", "6.38", "83.411", "68.89252853"]),
        ("ለመንግስት የሚከፈል ግብር", ["-", "-", "1.319", "3.318", "3.367"]),
    )
    issue = [
        "The Goh workbook omits the scale; million ETB is inferred from the "
        "bank's operating size and chart presentation."
    ]
    for label, values in series:
        unit = "PERCENT" if "ወለድ ተመን" in label else "MILLION_ETB"
        for year, value in zip(years, values, strict=True):
            rows.append(
                _stat_row(
                    code="GOH",
                    locator="workbook:Microsoft_Excel_Worksheet37.xlsx:Sheet4",
                    label=label,
                    year=year,
                    raw=value,
                    unit=unit,
                    issues=[] if unit == "PERCENT" else issue,
                )
            )
    return rows


def extract_docx(source_path: Path) -> list[ExtractedRow]:
    if source_path.suffix.lower() != ".docx":
        raise ValueError("Only .docx source files are supported")
    document = Document(str(source_path))
    rows = _foundation_rows()
    rows.extend(_native_table_rows(document))
    rows.extend(_special_stat_rows())
    rows.extend(_chart_rows(document))
    rows.extend(_raster_rows())
    rows.extend(_goh_rows())
    return rows
