from decimal import Decimal


def format_number(
    value: Decimal | int | float,
    *,
    minimum_decimals: int = 0,
    maximum_decimals: int = 2,
) -> str:
    number = Decimal(str(value))
    text = f"{number:,.{maximum_decimals}f}"
    if maximum_decimals > minimum_decimals and "." in text:
        whole, decimals = text.split(".", maxsplit=1)
        decimals = decimals.rstrip("0")
        if len(decimals) < minimum_decimals:
            decimals = decimals.ljust(minimum_decimals, "0")
        return f"{whole}.{decimals}" if decimals else whole
    return text


def format_compact_number(value: Decimal | int | float) -> str:
    number = Decimal(str(value))
    absolute = abs(number)
    scales = (
        (Decimal("1000000000000"), "T"),
        (Decimal("1000000000"), "B"),
        (Decimal("1000000"), "M"),
    )
    for divisor, suffix in scales:
        if absolute >= divisor:
            return f"{format_number(number / divisor, maximum_decimals=2)}{suffix}"
    return format_number(number, maximum_decimals=2)
