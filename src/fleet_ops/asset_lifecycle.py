"""Vehicle asset lifecycle and depreciation tracking."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class AssetLifecycleManager(BaseManager):
    """Vehicle asset lifecycle and depreciation tracking."""

    COLLECTION_NAME = "asset_lifecycle"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"asset_id", "acquisition_cost", "asset_type", "acquisition_date"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("asset_id", "")) > 50:
            raise ValidationError("asset_id too long (max 50)")
        if len(data.get("asset_type", "")) > 100:
            raise ValidationError("asset_type too long (max 100)")
        if len(data.get("depreciation_method", "")) > 50:
            raise ValidationError("depreciation_method too long (max 50)")
        if len(data.get("disposal_method", "")) > 100:
            raise ValidationError("disposal_method too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "accumulated_depreciation",
            "acquisition_cost",
            "acquisition_date",
            "asset_id",
            "asset_type",
            "condition_rating",
            "current_book_value",
            "depreciation_method",
            "disposal_date",
            "disposal_method",
            "disposal_proceeds",
            "last_appraisal_date",
            "last_appraisal_value",
            "maintenance_total",
            "mileage_total",
            "notes",
            "revenue_generated",
            "salvage_value",
            "tags",
            "useful_life_years",
        }

    def calculate_depreciation(self, lifecycle_id: str) -> dict:
        """Compute calculate depreciation."""

        from datetime import datetime

        item = self.get(lifecycle_id)
        if not item:
            raise NotFoundError(f"Asset lifecycle {lifecycle_id} not found")
        cost = float(item.get("acquisition_cost", 0))
        salvage = float(item.get("salvage_value", 0))
        useful_life = int(item.get("useful_life_years", 5))
        method = item.get("depreciation_method", "straight_line")
        acq_date = item.get("acquisition_date", "")
        if acq_date:
            years_owned = max(0, (datetime.utcnow() - datetime.fromisoformat(acq_date)).days / 365.25)
        else:
            years_owned = 0
        depreciable = cost - salvage
        if method == "straight_line":
            annual = depreciable / useful_life if useful_life > 0 else 0
            accumulated = min(annual * years_owned, depreciable)
            current_value = cost - accumulated
        elif method == "declining_balance":
            rate = 2 / useful_life if useful_life > 0 else 0
            current_value = cost
            accumulated = 0.0
            for yr in range(int(years_owned)):
                dep = current_value * rate
                if current_value - dep < salvage:
                    dep = current_value - salvage
                accumulated += dep
                current_value -= dep
            partial = years_owned - int(years_owned)
            if partial > 0 and current_value > salvage:
                dep = current_value * rate * partial
                accumulated += dep
                current_value -= dep
        else:
            annual = depreciable / useful_life if useful_life > 0 else 0
            accumulated = min(annual * years_owned, depreciable)
            current_value = cost - accumulated
        return {
            "lifecycle_id": lifecycle_id,
            "acquisition_cost": cost,
            "salvage_value": salvage,
            "depreciation_method": method,
            "useful_life_years": useful_life,
            "years_owned": round(years_owned, 2),
            "accumulated_depreciation": round(accumulated, 2),
            "current_book_value": round(max(current_value, salvage), 2),
            "remaining_life_years": round(max(useful_life - years_owned, 0), 2),
            "fully_depreciated": years_owned >= useful_life,
        }

    def total_cost_of_ownership(self, lifecycle_id: str) -> dict:
        """Compute total cost of ownership."""

        item = self.get(lifecycle_id)
        if not item:
            raise NotFoundError(f"Asset lifecycle {lifecycle_id} not found")
        cost = float(item.get("acquisition_cost", 0))
        maintenance = float(item.get("maintenance_total", 0))
        revenue = float(item.get("revenue_generated", 0))
        mileage = float(item.get("mileage_total", 0))
        disposal = float(item.get("disposal_proceeds", 0))
        total_cost = cost + maintenance - disposal
        net_cost = total_cost - revenue
        cost_per_mile = round(total_cost / mileage, 4) if mileage > 0 else 0.0
        revenue_per_mile = round(revenue / mileage, 4) if mileage > 0 else 0.0
        roi = round((revenue - total_cost) / cost * 100, 2) if cost > 0 else 0.0
        return {
            "lifecycle_id": lifecycle_id,
            "acquisition_cost": cost,
            "maintenance_total": maintenance,
            "disposal_proceeds": disposal,
            "total_cost_of_ownership": round(total_cost, 2),
            "total_revenue": round(revenue, 2),
            "net_cost": round(net_cost, 2),
            "cost_per_mile": cost_per_mile,
            "revenue_per_mile": revenue_per_mile,
            "total_mileage": mileage,
            "roi_pct": roi,
            "profitable": revenue > total_cost,
        }

    def replacement_schedule(self) -> dict:
        """Compute replacement schedule."""

        from datetime import datetime

        items = self.list_unbound()
        now = datetime.utcnow()
        schedule: list[dict] = []
        total_replacement_cost = 0.0
        for item in items:
            if item.get("disposal_date"):
                continue
            acq_date = item.get("acquisition_date", "")
            useful_life = int(item.get("useful_life_years", 5))
            if acq_date:
                acquired = datetime.fromisoformat(acq_date)
                years_owned = (now - acquired).days / 365.25
                remaining = useful_life - years_owned
                cost = float(item.get("acquisition_cost", 0))
                condition = int(item.get("condition_rating", 5))
                condition_factor = max(0.5, condition / 10)
                adjusted_remaining = remaining * condition_factor
                if adjusted_remaining <= 2:
                    replacement_cost = cost * 1.1
                    total_replacement_cost += replacement_cost
                    schedule.append(
                        {
                            "asset_id": item.get("asset_id", ""),
                            "asset_type": item.get("asset_type", ""),
                            "years_owned": round(years_owned, 1),
                            "useful_life": useful_life,
                            "condition_rating": condition,
                            "adjusted_remaining_years": round(adjusted_remaining, 1),
                            "estimated_replacement_cost": round(replacement_cost, 2),
                            "urgency": (
                                "immediate"
                                if adjusted_remaining <= 0
                                else "soon" if adjusted_remaining <= 1 else "planned"
                            ),
                        }
                    )
        schedule.sort(key=lambda x: x["adjusted_remaining_years"])
        return {
            "assets_needing_replacement": len(schedule),
            "total_estimated_cost": round(total_replacement_cost, 2),
            "schedule": schedule,
        }

    def fleet_valuation(self) -> dict:
        """Compute fleet valuation."""

        items = self.list_unbound()
        total_acquisition = 0.0
        total_book = 0.0
        total_appraisal = 0.0
        active_assets = 0
        disposed_assets = 0
        by_type: dict[str, dict] = {}
        for item in items:
            cost = float(item.get("acquisition_cost", 0))
            book = float(item.get("current_book_value", 0))
            appraisal = float(item.get("last_appraisal_value", 0))
            atype = item.get("asset_type", "unknown")
            if item.get("disposal_date"):
                disposed_assets += 1
                continue
            active_assets += 1
            total_acquisition += cost
            total_book += book
            total_appraisal += appraisal if appraisal > 0 else book
            if atype not in by_type:
                by_type[atype] = {"count": 0, "acquisition": 0.0, "book_value": 0.0}
            by_type[atype]["count"] += 1
            by_type[atype]["acquisition"] += cost
            by_type[atype]["book_value"] += book
        for data in by_type.values():
            data["acquisition"] = round(data["acquisition"], 2)
            data["book_value"] = round(data["book_value"], 2)
            data["depreciation_pct"] = (
                round((data["acquisition"] - data["book_value"]) / data["acquisition"] * 100, 1)
                if data["acquisition"] > 0
                else 0.0
            )
        return {
            "active_assets": active_assets,
            "disposed_assets": disposed_assets,
            "total_acquisition_cost": round(total_acquisition, 2),
            "total_book_value": round(total_book, 2),
            "total_market_value": round(total_appraisal, 2),
            "total_depreciation": round(total_acquisition - total_book, 2),
            "depreciation_pct": (
                round((total_acquisition - total_book) / total_acquisition * 100, 1) if total_acquisition > 0 else 0.0
            ),
            "by_type": by_type,
        }

    def dispose_asset(self, lifecycle_id: str, disposal_method: str, disposal_proceeds: float) -> dict:
        """Compute dispose asset."""

        if not disposal_method or len(disposal_method) > 100:
            raise ValidationError("Disposal method required (max 100 chars)")
        if disposal_proceeds < 0:
            raise ValidationError("Disposal proceeds cannot be negative")
        with self._guarded_write("dispose_asset", lifecycle_id) as items:
            item = next((i for i in items if i["id"] == lifecycle_id), None)
            if not item:
                raise NotFoundError(f"Asset {lifecycle_id} not found")
            item["disposal_date"] = current_timestamp()
            item["disposal_method"] = disposal_method
            item["disposal_proceeds"] = disposal_proceeds
            item["updated_at"] = current_timestamp()
        self._audit(
            "dispose_asset",
            lifecycle_id,
            {
                "disposal_method": disposal_method,
                "disposal_proceeds": disposal_proceeds,
            },
        )
        return item
