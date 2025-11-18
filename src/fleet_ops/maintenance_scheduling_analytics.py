"""Analytics for maintenance scheduling domain."""

from collections import defaultdict


def calculate_cost_estimate_statistics(items: list[dict]) -> dict:
    """Calculate descriptive statistics for cost_estimate across maintenance records."""
    values = [
        float(item["cost_estimate"])
        for item in items
        if isinstance(item.get("cost_estimate"), (int, float)) and item.get("cost_estimate") is not None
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


def group_by_maintenance_type(items: list[dict]) -> dict[str, list[dict]]:
    """Group maintenance records by maintenance_type."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        key = item.get("maintenance_type", "unknown")
        groups[key].append(item)
    return dict(groups)


def maintenance_type_breakdown(items: list[dict]) -> list[dict]:
    """Breakdown of maintenance records by maintenance_type with counts and percentages."""
    total = len(items) if items else 1
    counts: dict[str, int] = defaultdict(int)
    for item in items:
        counts[item.get("maintenance_type", "unknown")] += 1
    return [
        {
            "maintenance_type": cat,
            "count": count,
            "percentage": round((count / total) * 100, 1),
        }
        for cat, count in sorted(counts.items(), key=lambda x: -x[1])
    ]


def analyze_cost_estimate_trend(items: list[dict], period_field: str = "scheduled_date") -> list[dict]:
    """Analyze cost_estimate trends over time periods."""
    by_period: dict[str, list[float]] = defaultdict(list)
    for item in items:
        period = str(item.get(period_field, ""))[:7]
        val = item.get("cost_estimate")
        if isinstance(val, (int, float)) and period:
            by_period[period].append(float(val))
    trend: list[dict] = []
    for period in sorted(by_period.keys()):
        vals = by_period[period]
        trend.append(
            {
                "period": period,
                "count": len(vals),
                "avg_cost_estimate": round(sum(vals) / len(vals), 2) if vals else 0,
                "total_cost_estimate": round(sum(vals), 2),
            }
        )
    return trend


def top_maintenance_records_by_cost_estimate(items: list[dict], n: int = 10, ascending: bool = False) -> list[dict]:
    """Return top N maintenance records ranked by cost_estimate."""
    valid = [item for item in items if isinstance(item.get("cost_estimate"), (int, float))]
    sorted_items = sorted(valid, key=lambda x: float(x.get("cost_estimate", 0)), reverse=not ascending)
    return sorted_items[:n]


def compare_periods(items: list[dict], period_a: str, period_b: str) -> dict:
    """Compare cost_estimate between two time periods."""
    a_items = [i for i in items if str(i.get("scheduled_date", "")).startswith(period_a)]
    b_items = [i for i in items if str(i.get("scheduled_date", "")).startswith(period_b)]
    a_vals = [float(i.get("cost_estimate", 0)) for i in a_items if isinstance(i.get("cost_estimate"), (int, float))]
    b_vals = [float(i.get("cost_estimate", 0)) for i in b_items if isinstance(i.get("cost_estimate"), (int, float))]
    a_avg = sum(a_vals) / len(a_vals) if a_vals else 0
    b_avg = sum(b_vals) / len(b_vals) if b_vals else 0
    change_pct = ((b_avg - a_avg) / a_avg * 100) if a_avg else 0
    return {
        "period_a": {"period": period_a, "count": len(a_items), "avg": round(a_avg, 2)},
        "period_b": {"period": period_b, "count": len(b_items), "avg": round(b_avg, 2)},
        "change_pct": round(change_pct, 2),
    }


def cost_estimate_distribution(items: list[dict], buckets: int = 5) -> list[dict]:
    """Create a distribution histogram of cost_estimate values."""
    values = [float(i.get("cost_estimate", 0)) for i in items if isinstance(i.get("cost_estimate"), (int, float))]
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


def detect_cost_estimate_outliers(items: list[dict], std_multiplier: float = 2.0) -> list[dict]:
    """Detect outliers in cost_estimate using standard deviation method."""
    stats = calculate_cost_estimate_statistics(items)
    if stats["count"] < 3:
        return []
    mean = stats["mean"]
    std = stats["std_dev"]
    threshold_low = mean - std_multiplier * std
    threshold_high = mean + std_multiplier * std
    outliers: list[dict] = []
    for item in items:
        val = item.get("cost_estimate")
        if isinstance(val, (int, float)) and (val < threshold_low or val > threshold_high):
            outliers.append(item)
    return outliers
