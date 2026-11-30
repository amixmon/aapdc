from __future__ import annotations

from itertools import pairwise
from math import sqrt
from statistics import mean, median, pvariance
from typing import TypedDict


class NumericPoint(TypedDict):
    year: int
    value: float


class GrowthPoint(TypedDict):
    year: int
    percentage: float | None


def percentage_change(previous: float, current: float) -> float | None:
    if previous == 0:
        return None
    return ((current - previous) / abs(previous)) * 100


def year_over_year(points: list[NumericPoint]) -> list[GrowthPoint]:
    ordered = sorted(points, key=lambda point: point["year"])
    return [
        {
            "year": current["year"],
            "percentage": percentage_change(previous["value"], current["value"]),
        }
        for previous, current in pairwise(ordered)
    ]


def trend_slope(points: list[NumericPoint]) -> float | None:
    if len(points) < 2:
        return None
    xs = [float(point["year"]) for point in points]
    ys = [point["value"] for point in points]
    x_mean = mean(xs)
    denominator = sum((value - x_mean) ** 2 for value in xs)
    if denominator == 0:
        return None
    return sum((x - x_mean) * (y - mean(ys)) for x, y in zip(xs, ys, strict=True)) / denominator


def describe(points: list[NumericPoint]) -> dict[str, object]:
    ordered = sorted(points, key=lambda point: point["year"])
    values = [point["value"] for point in ordered]
    if not values:
        return {
            "count": 0,
            "mean": None,
            "median": None,
            "minimum": None,
            "maximum": None,
            "variance": None,
            "standard_deviation": None,
            "range": None,
            "percentage_change": None,
            "cagr": None,
            "trend_slope": None,
            "yoy_growth": [],
        }

    first = values[0]
    latest = values[-1]
    periods = ordered[-1]["year"] - ordered[0]["year"]
    cagr = None
    if periods > 0 and first > 0 and latest >= 0:
        cagr = (((latest / first) ** (1 / periods)) - 1) * 100
    variance = pvariance(values) if len(values) > 1 else 0.0
    return {
        "count": len(values),
        "mean": mean(values),
        "median": median(values),
        "minimum": min(values),
        "maximum": max(values),
        "variance": variance,
        "standard_deviation": sqrt(variance),
        "range": max(values) - min(values),
        "percentage_change": percentage_change(first, latest) if len(values) > 1 else None,
        "cagr": cagr,
        "trend_slope": trend_slope(ordered),
        "yoy_growth": year_over_year(ordered),
    }


def correlation(first: list[NumericPoint], second: list[NumericPoint]) -> float | None:
    first_by_year = {point["year"]: point["value"] for point in first}
    second_by_year = {point["year"]: point["value"] for point in second}
    years = sorted(first_by_year.keys() & second_by_year.keys())
    if len(years) < 3:
        return None
    xs = [first_by_year[year] for year in years]
    ys = [second_by_year[year] for year in years]
    x_mean = mean(xs)
    y_mean = mean(ys)
    x_deviation = sum((value - x_mean) ** 2 for value in xs)
    y_deviation = sum((value - y_mean) ** 2 for value in ys)
    denominator = sqrt(x_deviation * y_deviation)
    if denominator == 0:
        return None
    return sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys, strict=True)) / denominator


def indexed(points: list[NumericPoint]) -> list[NumericPoint]:
    ordered = sorted(points, key=lambda point: point["year"])
    if not ordered or ordered[0]["value"] == 0:
        return []
    base = ordered[0]["value"]
    return [{"year": point["year"], "value": (point["value"] / base) * 100} for point in ordered]


def interpret_series(
    metric_name: str,
    points: list[NumericPoint],
    *,
    expected_years: list[int] | None = None,
) -> list[str]:
    ordered = sorted(points, key=lambda point: point["year"])
    if not ordered:
        return [f"No verified {metric_name.lower()} values are available for this selection."]
    observations: list[str] = []
    if len(ordered) > 1:
        change = percentage_change(ordered[0]["value"], ordered[-1]["value"])
        if change is not None:
            direction = "increased" if change >= 0 else "decreased"
            observations.append(
                f"{metric_name} {direction} by {abs(change):.1f}% from "
                f"{ordered[0]['year']} to {ordered[-1]['year']}."
            )
        peak = max(ordered, key=lambda point: point["value"])
        if peak["year"] != ordered[-1]["year"]:
            observations.append(f"{metric_name} peaked in {peak['year']} and later declined.")
        latest_growth = year_over_year(ordered)[-1]["percentage"]
        if latest_growth is not None:
            pace = "grew" if latest_growth >= 0 else "contracted"
            observations.append(
                f"In the latest observed year, {metric_name.lower()} {pace} by "
                f"{abs(latest_growth):.1f}%."
            )
    if expected_years:
        missing = sorted(set(expected_years) - {point["year"] for point in ordered})
        if missing:
            observations.append(
                f"Missing {metric_name.lower()} data for {', '.join(map(str, missing))}."
            )
    return observations[:3]
