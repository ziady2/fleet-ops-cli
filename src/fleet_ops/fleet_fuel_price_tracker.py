"""Fleet domain module: FleetFuelPriceTrackerManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetFuelPriceTrackerManager(BaseManager):
    """Manager for fuel price tracking, volatility analysis, and cost projection."""

    COLLECTION_NAME = "fleet_fuel_price_tracker"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"date", "fuel_type", "price_per_liter", "station_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("date", "")) > 20:
            raise ValidationError("date too long (max 20)")
        if len(data.get("fuel_type", "")) > 30:
            raise ValidationError("fuel_type too long (max 30)")
        price = data.get("price_per_liter", 0)
        if not isinstance(price, (int, float)) or price <= 0:
            raise ValidationError("price_per_liter must be positive")
        if len(data.get("station_id", "")) > 50:
            raise ValidationError("station_id too long (max 50)")
        if len(data.get("region", "")) > 100:
            raise ValidationError("region too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "date",
            "fuel_type",
            "price_per_liter",
            "station_id",
            "region",
            "volume_purchased_liters",
            "total_cost",
            "currency",
            "notes",
            "tags",
        }

    def calculate_price_statistics(self, fuel_type: str) -> dict:
        """Calculate price statistics for a given fuel type."""
        items = self.list_unbound()
        prices = [
            i["price_per_liter"]
            for i in items
            if i.get("fuel_type") == fuel_type and isinstance(i.get("price_per_liter"), (int, float))
        ]
        if not prices:
            return {"fuel_type": fuel_type, "sample_count": 0}
        n = len(prices)
        mean = sum(prices) / n
        sorted_prices = sorted(prices)
        median = sorted_prices[n // 2] if n % 2 != 0 else (sorted_prices[n // 2 - 1] + sorted_prices[n // 2]) / 2
        variance = sum((p - mean) ** 2 for p in prices) / n
        std_dev = variance**0.5
        coeff_of_variation = (std_dev / mean * 100) if mean > 0 else 0.0
        price_range = max(prices) - min(prices)
        return {
            "fuel_type": fuel_type,
            "sample_count": n,
            "mean_price": round(mean, 4),
            "median_price": round(median, 4),
            "min_price": round(min(prices), 4),
            "max_price": round(max(prices), 4),
            "std_deviation": round(std_dev, 4),
            "variance": round(variance, 6),
            "coefficient_of_variation_pct": round(coeff_of_variation, 2),
            "price_range": round(price_range, 4),
        }

    def calculate_price_trends(self, fuel_type: str) -> list[dict]:
        """Calculate period-over-period price changes."""
        items = self.list_unbound()
        typed = [
            i for i in items if i.get("fuel_type") == fuel_type and isinstance(i.get("price_per_liter"), (int, float))
        ]
        sorted_items = sorted(typed, key=lambda x: x.get("date", ""))
        trends = []
        for idx in range(1, len(sorted_items)):
            prev = sorted_items[idx - 1]["price_per_liter"]
            curr = sorted_items[idx]["price_per_liter"]
            change = curr - prev
            change_pct = (change / prev * 100) if prev > 0 else 0.0
            trends.append(
                {
                    "date": sorted_items[idx].get("date", ""),
                    "price": round(curr, 4),
                    "previous_price": round(prev, 4),
                    "change": round(change, 4),
                    "change_pct": round(change_pct, 2),
                    "direction": "up" if change > 0 else "down" if change < 0 else "flat",
                }
            )
        return trends

    def project_fuel_budget(self, monthly_liters: float, months_ahead: int = 6) -> dict:
        """Project fuel budget based on current average prices."""
        if monthly_liters <= 0:
            raise ValidationError("monthly_liters must be positive")
        if months_ahead < 1 or months_ahead > 24:
            raise ValidationError("months_ahead must be 1-24")
        items = self.list_unbound()
        by_type: dict[str, list[float]] = {}
        for item in items:
            ft = item.get("fuel_type", "unknown")
            price = item.get("price_per_liter", 0)
            if isinstance(price, (int, float)) and price > 0:
                if ft not in by_type:
                    by_type[ft] = []
                by_type[ft].append(price)
        projections = {}
        for ft, prices in by_type.items():
            avg_price = sum(prices) / len(prices)
            monthly_cost = avg_price * monthly_liters
            total_cost = monthly_cost * months_ahead
            projections[ft] = {
                "avg_price_per_liter": round(avg_price, 4),
                "monthly_cost": round(monthly_cost, 2),
                "total_projected_cost": round(total_cost, 2),
                "months": months_ahead,
            }
        return projections

    def get_cheapest_stations(self, fuel_type: str, limit: int = 5) -> list[dict]:
        """Find cheapest stations for a fuel type."""
        items = self.list_unbound()
        typed = [
            i for i in items if i.get("fuel_type") == fuel_type and isinstance(i.get("price_per_liter"), (int, float))
        ]
        station_prices: dict[str, list[float]] = {}
        for item in typed:
            sid = item.get("station_id", "unknown")
            if sid not in station_prices:
                station_prices[sid] = []
            station_prices[sid].append(item["price_per_liter"])
        ranked = []
        for sid, prices in station_prices.items():
            avg = sum(prices) / len(prices)
            ranked.append({"station_id": sid, "avg_price": round(avg, 4), "sample_count": len(prices)})
        ranked.sort(key=lambda x: x["avg_price"])
        return ranked[:limit]

    def record_purchase(self, record_id: str, volume: float, total_cost: float) -> dict:
        if volume <= 0:
            raise ValidationError("Volume must be positive")
        if total_cost < 0:
            raise ValidationError("Total cost cannot be negative")
        with self._guarded_write("record_purchase", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            item["volume_purchased_liters"] = volume
            item["total_cost"] = total_cost
            item["updated_at"] = current_timestamp()
        self._audit("record_purchase", record_id, {"volume": volume, "total_cost": total_cost})
        return item
