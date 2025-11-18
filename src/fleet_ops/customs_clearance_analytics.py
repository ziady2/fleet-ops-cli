"""Analytics for customs clearance domain."""

from collections import defaultdict


def calculate_declared_value_statistics(items: list[dict]) -> dict:
    """Calculate descriptive statistics for declared_value across customs entries."""
    values = [
        float(item["declared_value"])
        for item in items
        if isinstance(item.get("declared_value"), (int, float)) and item.get("declared_value") is not None
    ]
    if not values:
        return {"count": 0, "min": 0, "max": 0, "mean": 0, "median": 0, "total": 0, "std_dev": 0}
    n = len(values)
    total = sum(values)
    mean = total / n
    sorted_vals = sorted(values)
    median = sorted_vals[n // 2] if n % 2 else (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2
    variance = sum((x - mean) ** 2 for x in values) / n if n > 1 else 0
    std_dev = variance**0.5
    return {
        "count": n,
        "min": min(values),
        "max": max(values),
        "mean": round(mean, 2),
        "median": round(median, 2),
        "total": round(total, 2),
        "std_dev": round(std_dev, 2),
    }


def group_by_origin_country(items: list[dict]) -> dict[str, list[dict]]:
    """Group customs entries by origin_country."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        key = item.get("origin_country", "unknown")
        groups[key].append(item)
    return dict(groups)


def origin_country_breakdown(items: list[dict]) -> list[dict]:
    """Breakdown of customs entries by origin_country with counts and percentages."""
    total = len(items) if items else 1
    counts: dict[str, int] = defaultdict(int)
    for item in items:
        counts[item.get("origin_country", "unknown")] += 1
    return [
        {
            "origin_country": cat,
            "count": count,
            "percentage": round((count / total) * 100, 1),
        }
        for cat, count in sorted(counts.items(), key=lambda x: -x[1])
    ]


def analyze_declared_value_trend(items: list[dict], period_field: str = "submission_date") -> list[dict]:
    """Analyze declared_value trends over time periods."""
    by_period: dict[str, list[float]] = defaultdict(list)
    for item in items:
        period = str(item.get(period_field, ""))[:7]
        val = item.get("declared_value")
        if isinstance(val, (int, float)) and period:
            by_period[period].append(float(val))
    trend: list[dict] = []
    for period in sorted(by_period.keys()):
        vals = by_period[period]
        trend.append(
            {
                "period": period,
                "count": len(vals),
                "avg_declared_value": round(sum(vals) / len(vals), 2) if vals else 0,
                "total_declared_value": round(sum(vals), 2),
            }
        )
    return trend


def top_customs_entries_by_declared_value(items: list[dict], n: int = 10, ascending: bool = False) -> list[dict]:
    """Return top N customs entries ranked by declared_value."""
    valid = [item for item in items if isinstance(item.get("declared_value"), (int, float))]
    sorted_items = sorted(valid, key=lambda x: float(x.get("declared_value", 0)), reverse=not ascending)
    return sorted_items[:n]


def compare_periods(items: list[dict], period_a: str, period_b: str) -> dict:
    """Compare declared_value between two time periods."""
    a_items = [i for i in items if str(i.get("submission_date", "")).startswith(period_a)]
    b_items = [i for i in items if str(i.get("submission_date", "")).startswith(period_b)]
    a_vals = [float(i.get("declared_value", 0)) for i in a_items if isinstance(i.get("declared_value"), (int, float))]
    b_vals = [float(i.get("declared_value", 0)) for i in b_items if isinstance(i.get("declared_value"), (int, float))]
    a_avg = sum(a_vals) / len(a_vals) if a_vals else 0
    b_avg = sum(b_vals) / len(b_vals) if b_vals else 0
    change_pct = ((b_avg - a_avg) / a_avg * 100) if a_avg else 0
    return {
        "period_a": {"period": period_a, "count": len(a_items), "avg": round(a_avg, 2)},
        "period_b": {"period": period_b, "count": len(b_items), "avg": round(b_avg, 2)},
        "change_pct": round(change_pct, 2),
    }


def declared_value_distribution(items: list[dict], buckets: int = 5) -> list[dict]:
    """Create a distribution histogram of declared_value values."""
    values = [float(i.get("declared_value", 0)) for i in items if isinstance(i.get("declared_value"), (int, float))]
    if not values:
        return []
    min_val, max_val = min(values), max(values)
    if min_val == max_val:
        return [{"range": f"{min_val:.0f}", "count": len(values)}]
    step = (max_val - min_val) / buckets
    result: list[dict] = []
    for i in range(buckets):
        low = min_val + i * step
        high = low + step
        count = sum(1 for v in values if low <= v < high or (i == buckets - 1 and v == high))
        result.append({"range": f"{low:.0f}-{high:.0f}", "count": count})
    return result


def detect_declared_value_outliers(items: list[dict], std_multiplier: float = 2.0) -> list[dict]:
    """Detect outliers in declared_value using standard deviation method."""
    stats = calculate_declared_value_statistics(items)
    if stats["count"] < 3:
        return []
    mean = stats["mean"]
    std = stats["std_dev"]
    threshold_low = mean - std_multiplier * std
    threshold_high = mean + std_multiplier * std
    outliers: list[dict] = []
    for item in items:
        val = item.get("declared_value")
        if isinstance(val, (int, float)) and (val < threshold_low or val > threshold_high):
            outliers.append(item)
    return outliers
