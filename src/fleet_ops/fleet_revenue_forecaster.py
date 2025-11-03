"""Fleet domain module: FleetRevenueForecasterManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRevenueForecasterManager(BaseManager):
    """Manager for fleet revenue forecasting and trend analysis."""

    COLLECTION_NAME = "fleet_revenue_forecaster"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"period", "revenue", "cost", "vehicle_count"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("period", "")) > 20:
            raise ValidationError("period too long (max 20)")
        rev = data.get("revenue", 0)
        if not isinstance(rev, (int, float)) or rev < 0:
            raise ValidationError("revenue cannot be negative")
        cost = data.get("cost", 0)
        if not isinstance(cost, (int, float)) or cost < 0:
            raise ValidationError("cost cannot be negative")
        vc = data.get("vehicle_count", 0)
        if not isinstance(vc, (int, float)) or vc <= 0:
            raise ValidationError("vehicle_count must be positive")
        if len(data.get("region", "")) > 100:
            raise ValidationError("region too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "period",
            "revenue",
            "cost",
            "vehicle_count",
            "trip_count",
            "avg_load_factor_pct",
            "fuel_cost",
            "labor_cost",
            "maintenance_cost",
            "region",
            "growth_rate_pct",
            "seasonal_factor",
            "notes",
            "tags",
        }

    def calculate_period_metrics(self, record_id: str) -> dict:
        """Calculate profit, margin, revenue per vehicle, and unit economics."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        revenue = item.get("revenue", 0)
        cost = item.get("cost", 0)
        vehicles = item.get("vehicle_count", 1)
        trips = item.get("trip_count", 0)
        if not isinstance(revenue, (int, float)):
            revenue = 0
        if not isinstance(cost, (int, float)):
            cost = 0
        if not isinstance(vehicles, (int, float)) or vehicles <= 0:
            vehicles = 1
        if not isinstance(trips, (int, float)):
            trips = 0
        profit = revenue - cost
        margin = (profit / revenue * 100) if revenue > 0 else 0.0
        rev_per_vehicle = revenue / vehicles
        cost_per_vehicle = cost / vehicles
        profit_per_vehicle = profit / vehicles
        rev_per_trip = revenue / trips if trips > 0 else 0.0
        cost_per_trip = cost / trips if trips > 0 else 0.0
        operating_ratio = (cost / revenue * 100) if revenue > 0 else 0.0
        return {
            "record_id": record_id,
            "revenue": round(revenue, 2),
            "cost": round(cost, 2),
            "profit": round(profit, 2),
            "margin_pct": round(margin, 2),
            "operating_ratio": round(operating_ratio, 2),
            "revenue_per_vehicle": round(rev_per_vehicle, 2),
            "cost_per_vehicle": round(cost_per_vehicle, 2),
            "profit_per_vehicle": round(profit_per_vehicle, 2),
            "revenue_per_trip": round(rev_per_trip, 2),
            "cost_per_trip": round(cost_per_trip, 2),
        }

    def forecast_linear(self, periods_ahead: int = 4) -> list[dict]:
        """Simple linear trend forecast based on historical periods."""
        if periods_ahead < 1 or periods_ahead > 24:
            raise ValidationError("periods_ahead must be 1-24")
        items = self.list_unbound()
        revenues = [
            i.get("revenue", 0)
            for i in sorted(items, key=lambda x: x.get("period", ""))
            if isinstance(i.get("revenue"), (int, float))
        ]
        if len(revenues) < 2:
            return []
        n = len(revenues)
        x_sum = sum(range(n))
        y_sum = sum(revenues)
        xy_sum = sum(i * r for i, r in enumerate(revenues))
        x2_sum = sum(i * i for i in range(n))
        denom = n * x2_sum - x_sum * x_sum
        if denom == 0:
            slope = 0.0
            intercept = y_sum / n
        else:
            slope = (n * xy_sum - x_sum * y_sum) / denom
            intercept = (y_sum - slope * x_sum) / n
        forecasts = []
        for p in range(periods_ahead):
            future_x = n + p
            predicted = intercept + slope * future_x
            forecasts.append(
                {
                    "period_offset": p + 1,
                    "predicted_revenue": round(max(predicted, 0), 2),
                    "trend_slope": round(slope, 2),
                }
            )
        return forecasts

    def calculate_growth_rates(self) -> list[dict]:
        """Period-over-period revenue growth rates."""
        items = self.list_unbound()
        sorted_items = sorted(items, key=lambda x: x.get("period", ""))
        growth_rates = []
        for i in range(1, len(sorted_items)):
            prev_rev = sorted_items[i - 1].get("revenue", 0)
            curr_rev = sorted_items[i].get("revenue", 0)
            if not isinstance(prev_rev, (int, float)) or not isinstance(curr_rev, (int, float)):
                continue
            if prev_rev > 0:
                growth = ((curr_rev - prev_rev) / prev_rev) * 100
            else:
                growth = 0.0
            growth_rates.append(
                {
                    "period": sorted_items[i].get("period", ""),
                    "revenue": round(curr_rev, 2),
                    "previous_revenue": round(prev_rev, 2),
                    "growth_pct": round(growth, 2),
                }
            )
        return growth_rates

    def get_seasonal_analysis(self) -> dict[str, float]:
        """Average revenue by quarter suffix (Q1-Q4)."""
        items = self.list_unbound()
        quarters: dict[str, list[float]] = {}
        for item in items:
            period = item.get("period", "")
            rev = item.get("revenue", 0)
            if not isinstance(rev, (int, float)):
                continue
            q = period[-2:] if len(period) >= 2 else period
            if q not in quarters:
                quarters[q] = []
            quarters[q].append(rev)
        return {q: round(sum(vals) / len(vals), 2) for q, vals in quarters.items() if vals}

    def record_actuals(self, record_id: str, actual_revenue: float) -> dict:
        if actual_revenue < 0:
            raise ValidationError("Revenue cannot be negative")
        with self._guarded_write("record_actuals", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["revenue"] = actual_revenue
            item["updated_at"] = current_timestamp()
        self._audit("record_actuals", record_id, {"actual_revenue": actual_revenue})
        return item
