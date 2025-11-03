"""Fleet domain module: FleetDepreciationCalculatorManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetDepreciationCalculatorManager(BaseManager):
    """Manager for fleet depreciation calculator operations."""

    COLLECTION_NAME = "fleet_depreciation_calculator"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "purchase_price", "salvage_value", "useful_life_years"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        price = data.get("purchase_price", 0)
        if not isinstance(price, (int, float)) or price <= 0:
            raise ValidationError("purchase_price must be positive")
        salvage = data.get("salvage_value", 0)
        if not isinstance(salvage, (int, float)) or salvage < 0:
            raise ValidationError("salvage_value cannot be negative")
        if isinstance(salvage, (int, float)) and isinstance(price, (int, float)):
            if salvage >= price:
                raise ValidationError("salvage_value must be less than purchase_price")
        life = data.get("useful_life_years", 0)
        if not isinstance(life, (int, float)) or life <= 0:
            raise ValidationError("useful_life_years must be positive")
        if len(data.get("depreciation_method", "")) > 50:
            raise ValidationError("depreciation_method too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "purchase_price",
            "salvage_value",
            "useful_life_years",
            "depreciation_method",
            "purchase_date",
            "current_year",
            "accumulated_depreciation",
            "book_value",
            "notes",
            "tags",
        }

    def calculate_straight_line(self, asset_id: str) -> dict:
        """Straight-line depreciation: (cost - salvage) / useful_life per year."""
        item = self.get(asset_id)
        if not item:
            raise NotFoundError(f"Asset {asset_id} not found")
        cost = item.get("purchase_price", 0)
        salvage = item.get("salvage_value", 0)
        life = item.get("useful_life_years", 1)
        depreciable_base = cost - salvage
        annual_depreciation = depreciable_base / life
        monthly_depreciation = annual_depreciation / 12
        schedule = []
        accumulated = 0.0
        for year in range(1, int(life) + 1):
            accumulated += annual_depreciation
            book_val = max(cost - accumulated, salvage)
            schedule.append(
                {
                    "year": year,
                    "annual_depreciation": round(annual_depreciation, 2),
                    "accumulated_depreciation": round(accumulated, 2),
                    "book_value": round(book_val, 2),
                }
            )
        return {
            "asset_id": asset_id,
            "method": "straight_line",
            "depreciable_base": round(depreciable_base, 2),
            "annual_depreciation": round(annual_depreciation, 2),
            "monthly_depreciation": round(monthly_depreciation, 2),
            "schedule": schedule,
        }

    def calculate_declining_balance(self, asset_id: str, rate: float = 2.0) -> dict:
        """Double-declining balance depreciation."""
        if rate <= 0:
            raise ValidationError("Decline rate must be positive")
        item = self.get(asset_id)
        if not item:
            raise NotFoundError(f"Asset {asset_id} not found")
        cost = item.get("purchase_price", 0)
        salvage = item.get("salvage_value", 0)
        life = item.get("useful_life_years", 1)
        ddb_rate = rate / life
        schedule = []
        book_value = cost
        accumulated = 0.0
        for year in range(1, int(life) + 1):
            depreciation = book_value * ddb_rate
            if book_value - depreciation < salvage:
                depreciation = book_value - salvage
            accumulated += depreciation
            book_value -= depreciation
            schedule.append(
                {
                    "year": year,
                    "depreciation": round(depreciation, 2),
                    "accumulated_depreciation": round(accumulated, 2),
                    "book_value": round(book_value, 2),
                }
            )
            if book_value <= salvage:
                break
        return {
            "asset_id": asset_id,
            "method": "declining_balance",
            "rate": ddb_rate,
            "schedule": schedule,
        }

    def calculate_sum_of_years(self, asset_id: str) -> dict:
        """Sum-of-years-digits depreciation."""
        item = self.get(asset_id)
        if not item:
            raise NotFoundError(f"Asset {asset_id} not found")
        cost = item.get("purchase_price", 0)
        salvage = item.get("salvage_value", 0)
        life = int(item.get("useful_life_years", 1))
        depreciable_base = cost - salvage
        sum_of_years = life * (life + 1) / 2
        schedule = []
        accumulated = 0.0
        for year in range(1, life + 1):
            remaining_life = life - year + 1
            fraction = remaining_life / sum_of_years
            depreciation = depreciable_base * fraction
            accumulated += depreciation
            book_value = max(cost - accumulated, salvage)
            schedule.append(
                {
                    "year": year,
                    "fraction": round(fraction, 4),
                    "depreciation": round(depreciation, 2),
                    "accumulated_depreciation": round(accumulated, 2),
                    "book_value": round(book_value, 2),
                }
            )
        return {
            "asset_id": asset_id,
            "method": "sum_of_years_digits",
            "sum_of_years": sum_of_years,
            "schedule": schedule,
        }

    def record_depreciation(self, asset_id: str, year: int, amount: float) -> dict:
        if amount < 0:
            raise ValidationError("Depreciation amount cannot be negative")
        if year < 1:
            raise ValidationError("Year must be positive")
        with self._guarded_write("record_depreciation", asset_id) as items:
            item = next((i for i in items if i["id"] == asset_id), None)
            if not item:
                raise NotFoundError(f"Asset {asset_id} not found")
            acc = item.get("accumulated_depreciation", 0)
            if not isinstance(acc, (int, float)):
                acc = 0
            item["accumulated_depreciation"] = acc + amount
            item["book_value"] = item.get("purchase_price", 0) - item["accumulated_depreciation"]
            item["current_year"] = year
            item["updated_at"] = current_timestamp()
        self._audit("record_depreciation", asset_id, {"year": year, "amount": amount})
        return item

    def get_fleet_total_book_value(self) -> float:
        items = self.list_unbound()
        total = 0.0
        for item in items:
            bv = item.get("book_value")
            if isinstance(bv, (int, float)):
                total += bv
            else:
                cost = item.get("purchase_price", 0)
                acc = item.get("accumulated_depreciation", 0)
                if isinstance(cost, (int, float)) and isinstance(acc, (int, float)):
                    total += max(cost - acc, 0)
        return round(total, 2)

    def get_assets_below_threshold(self, threshold_pct: float = 20.0) -> list[dict]:
        items = self.list_unbound()
        result = []
        for item in items:
            cost = item.get("purchase_price", 0)
            bv = item.get("book_value")
            if not isinstance(cost, (int, float)) or cost <= 0:
                continue
            if not isinstance(bv, (int, float)):
                acc = item.get("accumulated_depreciation", 0)
                if isinstance(acc, (int, float)):
                    bv = cost - acc
                else:
                    continue
            pct_remaining = (bv / cost) * 100
            if pct_remaining <= threshold_pct:
                result.append(item)
        return result

    def get_depreciation_by_vehicle(self, vehicle_id: str) -> list[dict]:
        items = self.list_unbound()
        return [i for i in items if i.get("vehicle_id") == vehicle_id]
