from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import hash_password
from app.models.statistic import Currency, MetricDefinition, MetricValueType, Unit, UnitCategory
from app.models.user import Role, User, UserStatus
from app.repositories.catalog import CatalogRepository
from app.repositories.user import RoleRepository, UserRepository

ROLE_DEFINITIONS = (
    (
        "ADMIN",
        "Administrator",
        "Manages users, roles, bank definitions, settings, and audit oversight.",
    ),
    (
        "DATA_ENTRY_OFFICER",
        "Data Entry Officer",
        "Creates draft records, imports files, and submits data for review.",
    ),
    (
        "REVIEWER",
        "Reviewer / Statistician",
        "Validates source data and approves or rejects submitted records.",
    ),
    (
        "ANALYST",
        "Analyst",
        "Runs analytics, comparisons, reports, and supported models.",
    ),
    (
        "VIEWER",
        "Viewer",
        "Has read-only access to approved information.",
    ),
)

UNIT_DEFINITIONS = (
    ("ETB", "Ethiopian Birr", "ብር", "Br", UnitCategory.MONETARY, Decimal("1")),
    ("THOUSAND_ETB", "Thousand Birr", None, "thousand Br", UnitCategory.MONETARY, Decimal("1000")),
    ("MILLION_ETB", "Million Birr", None, "million Br", UnitCategory.MONETARY, Decimal("1000000")),
    (
        "BILLION_ETB",
        "Billion Birr",
        None,
        "billion Br",
        UnitCategory.MONETARY,
        Decimal("1000000000"),
    ),
    ("COUNT", "Count", "ብዛት", None, UnitCategory.COUNT, Decimal("1")),
    ("PERCENT", "Percent", "መቶኛ", "%", UnitCategory.PERCENTAGE, Decimal("1")),
    ("RATIO", "Ratio", None, None, UnitCategory.RATIO, Decimal("1")),
    ("METER", "Meter", "ሜትር", "m", UnitCategory.LENGTH, Decimal("1")),
    ("SQUARE_METER", "Square meter", "ካሬ ሜትር", "m²", UnitCategory.AREA, Decimal("1")),
)

METRIC_DEFINITIONS = (
    ("TOTAL_REVENUE", "Total Revenue", "FINANCIAL", MetricValueType.MONEY, "ETB", False),
    ("TOTAL_EXPENSE", "Total Expense", "FINANCIAL", MetricValueType.MONEY, "ETB", False),
    ("PROFIT", "Profit", "PROFITABILITY", MetricValueType.MONEY, "ETB", True),
    ("PROFIT_BEFORE_TAX", "Profit Before Tax", "PROFITABILITY", MetricValueType.MONEY, "ETB", True),
    ("PROFIT_AFTER_TAX", "Profit After Tax", "PROFITABILITY", MetricValueType.MONEY, "ETB", True),
    ("NET_INCOME", "Net Income", "PROFITABILITY", MetricValueType.MONEY, "ETB", True),
    ("TOTAL_CAPITAL", "Total Capital", "BALANCE_SHEET", MetricValueType.MONEY, "ETB", False),
    ("TOTAL_ASSETS", "Total Assets", "BALANCE_SHEET", MetricValueType.MONEY, "ETB", False),
    ("CUSTOMER_DEPOSITS", "Customer Deposits", "DEPOSITS", MetricValueType.MONEY, "ETB", False),
    ("BANK_DEPOSITS", "Bank Deposits", "DEPOSITS", MetricValueType.MONEY, "ETB", False),
    ("LOANS", "Loans / Outstanding Loans", "LENDING", MetricValueType.MONEY, "ETB", False),
    ("NPL", "Non-Performing Loans", "ASSET_QUALITY", MetricValueType.MONEY, "ETB", False),
    (
        "LOANS_IN_ARREARS",
        "Loans in Arrears",
        "ASSET_QUALITY",
        MetricValueType.MONEY,
        "ETB",
        False,
    ),
    ("INTEREST_INCOME", "Interest Income", "INCOME", MetricValueType.MONEY, "ETB", False),
    ("INTEREST_RATE", "Interest Rate", "RATES", MetricValueType.PERCENTAGE, "PERCENT", False),
    (
        "BANK_INTEREST_RATE",
        "Bank Interest Rate",
        "RATES",
        MetricValueType.PERCENTAGE,
        "PERCENT",
        False,
    ),
    (
        "EFFECTIVE_LOAN_INTEREST_RATE",
        "Effective Loan Interest Rate",
        "RATES",
        MetricValueType.PERCENTAGE,
        "PERCENT",
        False,
    ),
    (
        "FOREIGN_EXCHANGE",
        "Foreign Exchange / FX Position",
        "FOREIGN_EXCHANGE",
        MetricValueType.MONEY,
        "ETB",
        True,
    ),
    ("TAX_PAID", "Tax Paid", "TAX", MetricValueType.MONEY, "ETB", False),
    ("CUSTOMER_COUNT", "Number of Customers", "CUSTOMERS", MetricValueType.NUMBER, "COUNT", False),
    ("EPS", "Earnings Per Share", "PROFITABILITY", MetricValueType.MONEY, "ETB", True),
    (
        "OTHER_COMPREHENSIVE_INCOME",
        "Other Comprehensive Income",
        "INCOME",
        MetricValueType.MONEY,
        "ETB",
        True,
    ),
)


async def seed_catalogs(session: AsyncSession) -> None:
    repository = CatalogRepository(session)
    for code, name_en, name_am, symbol, category, multiplier in UNIT_DEFINITIONS:
        unit = await repository.get_unit_by_code(code)
        if unit is None:
            repository.add(
                Unit(
                    code=code,
                    name_en=name_en,
                    name_am=name_am,
                    symbol=symbol,
                    category=category,
                    multiplier_to_base=multiplier,
                    is_active=True,
                )
            )
    currency = await repository.get_currency_by_code("ETB")
    if currency is None:
        repository.add(
            Currency(
                code="ETB",
                name_en="Ethiopian Birr",
                name_am="የኢትዮጵያ ብር",
                symbol="Br",
                decimal_places=2,
                is_active=True,
            )
        )
    await session.flush()

    etb = await repository.get_currency_by_code("ETB")
    if etb is None:
        raise RuntimeError("ETB currency could not be initialized")
    for code, name_en, metric_category, value_type, unit_code, allow_negative in METRIC_DEFINITIONS:
        metric = await repository.get_metric_by_code(code)
        if metric is not None:
            continue
        unit = await repository.get_unit_by_code(unit_code)
        if unit is None:
            raise RuntimeError(f"Unit {unit_code} could not be initialized")
        repository.add(
            MetricDefinition(
                code=code,
                name_en=name_en,
                category=metric_category,
                value_type=value_type,
                default_unit=unit,
                default_currency=etb if value_type == MetricValueType.MONEY else None,
                is_percentage=value_type == MetricValueType.PERCENTAGE,
                is_required=False,
                allow_negative=allow_negative,
                minimum_value=Decimal("0") if value_type == MetricValueType.PERCENTAGE else None,
                maximum_value=Decimal("100") if value_type == MetricValueType.PERCENTAGE else None,
                is_active=True,
            )
        )
    await session.flush()


async def seed_foundation(session: AsyncSession, settings: Settings) -> None:
    await seed_catalogs(session)
    role_repository = RoleRepository(session)
    for code, name, description in ROLE_DEFINITIONS:
        role = await role_repository.get_by_code(code)
        if role is None:
            role_repository.add(Role(code=code, name=name, description=description, is_system=True))
        else:
            role.name = name
            role.description = description
    await session.flush()

    admin_role = await role_repository.get_by_code("ADMIN")
    if admin_role is None:
        raise RuntimeError("ADMIN role could not be initialized")

    user_repository = UserRepository(session)
    email = settings.initial_admin_email.strip().lower()
    administrator = await user_repository.get_by_email(email)
    if administrator is None:
        user_repository.add(
            User(
                email=email,
                full_name=settings.initial_admin_name.strip(),
                password_hash=hash_password(settings.initial_admin_password.get_secret_value()),
                status=UserStatus.ACTIVE,
                roles=[admin_role],
            )
        )
    elif not administrator.has_role("ADMIN"):
        administrator.roles.append(admin_role)

    await session.commit()
