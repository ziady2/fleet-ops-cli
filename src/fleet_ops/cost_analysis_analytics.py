"""Analytics for cost analysis domain."""

from collections import defaultdict


def calculate_amount_statistics(items: list[dict]) -> dict:
    """Calculate descriptive statistics for amount across cost entries."""
    values = [
        float(item["amount"])
        for item in items
        if isinstance(item.get("amount"), (int, float)) and item.get("amount") is not None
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


def group_by_cost_category(items: list[dict]) -> dict[str, list[dict]]:
    """Group cost entries by cost_category."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for item in items:
        key = item.get("cost_category", "unknown")
        groups[key].append(item)
    return dict(groups)


def cost_category_breakdown(items: list[dict]) -> list[dict]:
    """Breakdown of cost entries by cost_category with counts and percentages."""
    total = len(items) if items else 1
    counts: dict[str, int] = defaultdict(int)
    for item in items:
        counts[item.get("cost_category", "unknown")] += 1
    return [
        {
            "cost_category": cat,
            "count": count,
            "percentage": round((count / total) * 100, 1),
        }
        for cat, count in sorted(counts.items(), key=lambda x: -x[1])
    ]


def analyze_amount_trend(items: list[dict], period_field: str = "transaction_date") -> list[dict]:
    """Analyze amount trends over time periods."""
    by_period: dict[str, list[float]] = defaultdict(list)
    for item in items:
        period = str(item.get(period_field, ""))[:7]
        val = item.get("amount")
        if isinstance(val, (int, float)) and period:
            by_period[period].append(float(val))
    trend: list[dict] = []
    for period in sorted(by_period.keys()):
        vals = by_period[period]
        trend.append(
            {
                "period": period,
                "count": len(vals),
                "avg_amount": round(sum(vals) / len(vals), 2) if vals else 0,
                "total_amount": round(sum(vals), 2),
            }
        )
    return trend


def top_cost_entries_by_amount(items: list[dict], n: int = 10, ascending: bool = False) -> list[dict]:
    """Return top N cost entries ranked by amount."""
    valid = [item for item in items if isinstance(item.get("amount"), (int, float))]
    sorted_items = sorted(valid, key=lambda x: float(x.get("amount", 0)), reverse=not ascending)
    return sorted_items[:n]


def compare_periods(items: list[dict], period_a: str, period_b: str) -> dict:
    """Compare amount between two time periods."""
    a_items = [i for i in items if str(i.get("transaction_date", "")).startswith(period_a)]
    b_items = [i for i in items if str(i.get("transaction_date", "")).startswith(period_b)]
    a_vals = [float(i.get("amount", 0)) for i in a_items if isinstance(i.get("amount"), (int, float))]
    b_vals = [float(i.get("amount", 0)) for i in b_items if isinstance(i.get("amount"), (int, float))]
    a_avg = sum(a_vals) / len(a_vals) if a_vals else 0
    b_avg = sum(b_vals) / len(b_vals) if b_vals else 0
    change_pct = ((b_avg - a_avg) / a_avg * 100) if a_avg else 0
    return {
        "period_a": {"period": period_a, "count": len(a_items), "avg": round(a_avg, 2)},
        "period_b": {"period": period_b, "count": len(b_items), "avg": round(b_avg, 2)},
        "change_pct": round(change_pct, 2),
    }


def amount_distribution(items: list[dict], buckets: int = 5) -> list[dict]:
    """Create a distribution histogram of amount values."""
    values = [float(i.get("amount", 0)) for i in items if isinstance(i.get("amount"), (int, float))]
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


def detect_amount_outliers(items: list[dict], std_multiplier: float = 2.0) -> list[dict]:
    """Detect outliers in amount using standard deviation method."""
    stats = calculate_amount_statistics(items)
    if stats["count"] < 3:
        return []
    mean = stats["mean"]
    std = stats["std_dev"]
    threshold_low = mean - std_multiplier * std
    threshold_high = mean + std_multiplier * std
    outliers: list[dict] = []
    for item in items:
        val = item.get("amount")
        if isinstance(val, (int, float)) and (val < threshold_low or val > threshold_high):
            outliers.append(item)
    return outliers
