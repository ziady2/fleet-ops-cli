"""Fleet domain module: FleetDemandForecastingManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDemandForecastingManager(BaseManager):
    """Manager for fleet demand forecasting, seasonal analysis, and capacity planning."""

    COLLECTION_NAME = "fleet_demand_forecasting"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"period", "demand_units", "capacity_units", "region"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("period", "")) > 20:
            raise ValidationError("period too long (max 20)")
        demand = data.get("demand_units", 0)
        if not isinstance(demand, (int, float)) or demand < 0:
            raise ValidationError("demand_units cannot be negative")
        cap = data.get("capacity_units", 0)
        if not isinstance(cap, (int, float)) or cap <= 0:
            raise ValidationError("capacity_units must be positive")
        if len(data.get("region", "")) > 100:
            raise ValidationError("region too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "period",
            "demand_units",
            "capacity_units",
            "region",
            "fulfilled_units",
            "rejected_units",
            "avg_lead_time_hours",
            "peak_demand_units",
            "vehicle_count",
            "driver_count",
            "seasonal_factor",
            "notes",
            "tags",
        }

    def calculate_capacity_metrics(self, record_id: str) -> dict:
        """Calculate capacity utilization and service level metrics."""
        item = self.get(record_id)
        if not item:
            raise NotFoundError(f"Record {record_id} not found")
        demand = item.get("demand_units", 0)
        capacity = item.get("capacity_units", 1)
        fulfilled = item.get("fulfilled_units", 0)
        rejected = item.get("rejected_units", 0)
        peak = item.get("peak_demand_units", 0)
        vehicles = item.get("vehicle_count", 0)
        drivers = item.get("driver_count", 0)
        lead_time = item.get("avg_lead_time_hours", 0)
        if not isinstance(demand, (int, float)):
            demand = 0
        if not isinstance(capacity, (int, float)) or capacity <= 0:
            capacity = 1
        if not isinstance(fulfilled, (int, float)):
            fulfilled = 0
        if not isinstance(rejected, (int, float)):
            rejected = 0
        if not isinstance(peak, (int, float)):
            peak = 0
        if not isinstance(vehicles, (int, float)):
            vehicles = 0
        if not isinstance(drivers, (int, float)):
            drivers = 0
        if not isinstance(lead_time, (int, float)):
            lead_time = 0
        utilization_pct = (demand / capacity * 100) if capacity > 0 else 0
        fill_rate_pct = (fulfilled / demand * 100) if demand > 0 else 0
        rejection_rate_pct = (rejected / demand * 100) if demand > 0 else 0
        spare_capacity = max(0, capacity - demand)
        spare_capacity_pct = (spare_capacity / capacity * 100) if capacity > 0 else 0
        peak_to_avg_ratio = peak / demand if demand > 0 else 0
        demand_per_vehicle = demand / vehicles if vehicles > 0 else 0
        demand_per_driver = demand / drivers if drivers > 0 else 0
        capacity_gap = demand - capacity if demand > capacity else 0
        return {
            "record_id": record_id,
            "demand": round(demand, 2),
            "capacity": round(capacity, 2),
            "utilization_pct": round(utilization_pct, 2),
            "fill_rate_pct": round(fill_rate_pct, 2),
            "rejection_rate_pct": round(rejection_rate_pct, 2),
            "spare_capacity": round(spare_capacity, 2),
            "spare_capacity_pct": round(spare_capacity_pct, 2),
            "peak_to_avg_ratio": round(peak_to_avg_ratio, 3),
            "demand_per_vehicle": round(demand_per_vehicle, 2),
            "demand_per_driver": round(demand_per_driver, 2),
            "capacity_gap": round(capacity_gap, 2),
            "avg_lead_time_hours": round(lead_time, 2),
        }

    def forecast_demand(self, region: str, periods_ahead: int = 4) -> list[dict]:
        """Forecast demand using weighted moving average with seasonal adjustment."""
        if periods_ahead < 1 or periods_ahead > 24:
            raise ValidationError("periods_ahead must be 1-24")
        items = self.list_unbound()
        region_data = [
            i for i in items if i.get("region") == region and isinstance(i.get("demand_units"), (int, float))
        ]
        sorted_data = sorted(region_data, key=lambda x: x.get("period", ""))
        demands = [i["demand_units"] for i in sorted_data]
        if len(demands) < 3:
            return []
        n = len(demands)
        weights = list(range(1, min(n, 6) + 1))
        window = demands[-len(weights) :]
        total_weight = sum(weights)
        wma = sum(w * d for w, d in zip(weights, window)) / total_weight
        seasonal_factors: dict[str, list[float]] = {}
        for item in sorted_data:
            period = item.get("period", "")
            q = period[-2:] if len(period) >= 2 else "Q1"
            if q not in seasonal_factors:
                seasonal_factors[q] = []
            seasonal_factors[q].append(item["demand_units"])
        overall_avg = sum(demands) / n if n > 0 else 1.0
        seasonal_index: dict[str, float] = {}
        for q, vals in seasonal_factors.items():
            q_avg = sum(vals) / len(vals) if vals else overall_avg
            seasonal_index[q] = q_avg / overall_avg if overall_avg > 0 else 1.0
        growth_rates = []
        for i in range(1, n):
            if demands[i - 1] > 0:
                gr = (demands[i] - demands[i - 1]) / demands[i - 1]
                growth_rates.append(gr)
        avg_growth = sum(growth_rates) / len(growth_rates) if growth_rates else 0.0
        forecasts = []
        base = wma
        for p in range(periods_ahead):
            base *= 1 + avg_growth
            q_keys = sorted(seasonal_index.keys())
            q_idx = p % len(q_keys) if q_keys else 0
            q_key = q_keys[q_idx] if q_keys else "Q1"
            s_factor = seasonal_index.get(q_key, 1.0)
            predicted = base * s_factor
            forecasts.append(
                {
                    "period_offset": p + 1,
                    "predicted_demand": round(max(predicted, 0), 2),
                    "seasonal_factor": round(s_factor, 3),
                    "growth_rate_applied": round(avg_growth * 100, 2),
                }
            )
        return forecasts

    def get_capacity_planning_recommendation(self) -> dict:
        """Analyze demand vs capacity across all regions."""
        items = self.list_unbound()
        regions: dict[str, dict[str, float]] = {}
        for item in items:
            region = item.get("region", "unknown")
            demand = item.get("demand_units", 0)
            capacity = item.get("capacity_units", 0)
            if not isinstance(demand, (int, float)) or not isinstance(capacity, (int, float)):
                continue
            if region not in regions:
                regions[region] = {"total_demand": 0, "total_capacity": 0, "periods": 0}
            regions[region]["total_demand"] += demand
            regions[region]["total_capacity"] += capacity
            regions[region]["periods"] += 1
        recommendations = []
        for region, data in regions.items():
            avg_demand = data["total_demand"] / data["periods"] if data["periods"] > 0 else 0
            avg_capacity = data["total_capacity"] / data["periods"] if data["periods"] > 0 else 0
            utilization = (avg_demand / avg_capacity * 100) if avg_capacity > 0 else 0
            if utilization > 90:
                action = "expand_capacity"
            elif utilization > 75:
                action = "monitor_closely"
            elif utilization < 50:
                action = "reduce_capacity"
            else:
                action = "maintain"
            recommendations.append(
                {
                    "region": region,
                    "avg_demand": round(avg_demand, 2),
                    "avg_capacity": round(avg_capacity, 2),
                    "utilization_pct": round(utilization, 2),
                    "recommendation": action,
                }
            )
        return {"regions": recommendations}

    def record_actual_demand(self, record_id: str, fulfilled: int, rejected: int) -> dict:
        if fulfilled < 0:
            raise ValidationError("Fulfilled units cannot be negative")
        if rejected < 0:
            raise ValidationError("Rejected units cannot be negative")
        with self._guarded_write("record_actual_demand", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["fulfilled_units"] = fulfilled
            item["rejected_units"] = rejected
            item["updated_at"] = current_timestamp()
        self._audit("record_actual_demand", record_id, {"fulfilled": fulfilled, "rejected": rejected})
        return item
