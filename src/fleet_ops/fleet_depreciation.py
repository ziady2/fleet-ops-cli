"""Domain manager for fleet depreciation."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class FleetDepreciationManager(BaseManager):
    """Manager for fleet depreciation operations."""

    COLLECTION_NAME = "fleet_depreciation"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"purchase_date", "purchase_price", "useful_life_years", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("vehicle_id", ""))) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(str(data.get("depreciation_method", ""))) > 30:
            raise ValidationError("depreciation_method too long (max 30)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "purchase_date",
            "salvage_value",
            "depreciation_method",
            "vehicle_id",
            "notes",
            "purchase_price",
            "useful_life_years",
        }

    def calculate_straight_line(self, record_id: str) -> dict:
        """Calculate straight-line depreciation schedule."""
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == record_id), None)
        if not record:
            raise NotFoundError(f"Record {record_id} not found")
        cost = record.get("purchase_price", 0)
        salvage = record.get("salvage_value", 0)
        years = record.get("useful_life_years", 5)
        if years <= 0:
            raise ValidationError("useful_life_years must be positive")
        annual = (cost - salvage) / years
        schedule = []
        book_value = cost
        for year in range(1, years + 1):
            book_value -= annual
            schedule.append(
                {
                    "year": year,
                    "depreciation": round(annual, 2),
                    "accumulated": round(annual * year, 2),
                    "book_value": round(max(book_value, salvage), 2),
                }
            )
        return {
            "record_id": record_id,
            "method": "straight_line",
            "purchase_price": cost,
            "salvage_value": salvage,
            "useful_life_years": years,
            "annual_depreciation": round(annual, 2),
            "schedule": schedule,
        }

    def calculate_declining_balance(self, record_id: str, rate: float = 2.0) -> dict:
        """Calculate double-declining balance depreciation."""
        if rate <= 0 or rate > 4:
            raise ValidationError("Rate must be between 0 and 4")
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == record_id), None)
        if not record:
            raise NotFoundError(f"Record {record_id} not found")
        cost = record.get("purchase_price", 0)
        salvage = record.get("salvage_value", 0)
        years = record.get("useful_life_years", 5)
        if years <= 0:
            raise ValidationError("useful_life_years must be positive")
        db_rate = rate / years
        schedule = []
        book_value = cost
        for year in range(1, years + 1):
            depreciation = book_value * db_rate
            if book_value - depreciation < salvage:
                depreciation = book_value - salvage
            book_value -= depreciation
            accumulated = cost - book_value
            schedule.append(
                {
                    "year": year,
                    "depreciation": round(depreciation, 2),
                    "accumulated": round(accumulated, 2),
                    "book_value": round(max(book_value, salvage), 2),
                }
            )
            if book_value <= salvage:
                break
        return {
            "record_id": record_id,
            "method": "declining_balance",
            "rate": rate,
            "purchase_price": cost,
            "salvage_value": salvage,
            "schedule": schedule,
        }

    def get_current_book_value(self, record_id: str) -> dict:
        """Calculate the current book value based on age."""
        from datetime import datetime

        records = self.list_unbound()
        record = next((r for r in records if r["id"] == record_id), None)
        if not record:
            raise NotFoundError(f"Record {record_id} not found")
        cost = record.get("purchase_price", 0)
        salvage = record.get("salvage_value", 0)
        years = record.get("useful_life_years", 5)
        purchase_date = record.get("purchase_date", "")
        if not purchase_date:
            return {"record_id": record_id, "status": "no_purchase_date"}
        try:
            pd = datetime.fromisoformat(purchase_date.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            pd = datetime.fromisoformat(purchase_date[:10])
        now = datetime.utcnow()
        age_years = (now - pd).days / 365.25
        annual = (cost - salvage) / max(years, 1)
        accumulated = min(annual * age_years, cost - salvage)
        book_value = max(cost - accumulated, salvage)
        return {
            "record_id": record_id,
            "purchase_price": cost,
            "age_years": round(age_years, 2),
            "accumulated_depreciation": round(accumulated, 2),
            "current_book_value": round(book_value, 2),
            "fully_depreciated": age_years >= years,
        }

    def get_fleet_asset_summary(self) -> dict:
        """Summarize depreciation across the entire fleet."""
        records = self.list_unbound()
        total_cost = sum(r.get("purchase_price", 0) for r in records)
        total_salvage = sum(r.get("salvage_value", 0) for r in records)
        total_depreciable = total_cost - total_salvage
        avg_life = sum(r.get("useful_life_years", 0) for r in records) / max(len(records), 1)
        return {
            "total_assets": len(records),
            "total_purchase_cost": round(total_cost, 2),
            "total_salvage_value": round(total_salvage, 2),
            "total_depreciable_base": round(total_depreciable, 2),
            "avg_useful_life_years": round(avg_life, 1),
            "annual_fleet_depreciation": round(total_depreciable / max(avg_life, 1), 2),
        }
