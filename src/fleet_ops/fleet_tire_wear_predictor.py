"""Fleet domain module: FleetTireWearPredictorManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetTireWearPredictorManager(BaseManager):
    """Manager for fleet tire wear prediction and replacement scheduling."""

    COLLECTION_NAME = "fleet_tire_wear_predictor"

    MIN_TREAD_DEPTH_MM = 1.6

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "tire_position", "tread_depth_mm", "mileage_at_measurement"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(data.get("tire_position", "")) > 30:
            raise ValidationError("tire_position too long (max 30)")
        depth = data.get("tread_depth_mm", 0)
        if not isinstance(depth, (int, float)) or depth < 0:
            raise ValidationError("tread_depth_mm cannot be negative")
        mileage = data.get("mileage_at_measurement", 0)
        if not isinstance(mileage, (int, float)) or mileage < 0:
            raise ValidationError("mileage_at_measurement cannot be negative")
        if len(data.get("tire_brand", "")) > 100:
            raise ValidationError("tire_brand too long (max 100)")
        if len(data.get("tire_model", "")) > 100:
            raise ValidationError("tire_model too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "vehicle_id",
            "tire_position",
            "tread_depth_mm",
            "mileage_at_measurement",
            "tire_brand",
            "tire_model",
            "tire_size",
            "install_date",
            "install_mileage",
            "initial_tread_depth_mm",
            "pressure_psi",
            "rotation_count",
            "alignment_checked",
            "notes",
            "tags",
        }

    def predict_replacement_mileage(self, tire_id: str) -> dict:
        """Predict when tire will reach minimum tread depth."""
        item = self.get(tire_id)
        if not item:
            raise NotFoundError(f"Tire {tire_id} not found")
        current_depth = item.get("tread_depth_mm", 0)
        current_mileage = item.get("mileage_at_measurement", 0)
        install_mileage = item.get("install_mileage", 0)
        initial_depth = item.get("initial_tread_depth_mm", 8.0)
        if not all(
            isinstance(v, (int, float)) for v in (current_depth, current_mileage, install_mileage, initial_depth)
        ):
            return {"tire_id": tire_id, "error": "Invalid data types"}
        km_driven = current_mileage - install_mileage
        if km_driven <= 0 or initial_depth <= current_depth:
            return {"tire_id": tire_id, "error": "Insufficient data for prediction"}
        depth_worn = initial_depth - current_depth
        wear_rate_mm_per_km = depth_worn / km_driven
        remaining_depth = current_depth - self.MIN_TREAD_DEPTH_MM
        if remaining_depth <= 0:
            return {
                "tire_id": tire_id,
                "needs_replacement": True,
                "current_tread_mm": round(current_depth, 2),
                "remaining_km": 0,
                "replacement_mileage": current_mileage,
                "wear_rate_mm_per_1000km": round(wear_rate_mm_per_km * 1000, 4),
            }
        remaining_km = remaining_depth / wear_rate_mm_per_km
        replacement_mileage = current_mileage + remaining_km
        tread_life_pct = (current_depth - self.MIN_TREAD_DEPTH_MM) / (initial_depth - self.MIN_TREAD_DEPTH_MM) * 100
        return {
            "tire_id": tire_id,
            "needs_replacement": False,
            "current_tread_mm": round(current_depth, 2),
            "remaining_km": round(remaining_km, 0),
            "replacement_mileage": round(replacement_mileage, 0),
            "wear_rate_mm_per_1000km": round(wear_rate_mm_per_km * 1000, 4),
            "tread_life_remaining_pct": round(max(tread_life_pct, 0), 1),
        }

    def get_tires_needing_replacement(self) -> list[dict]:
        """Tires at or below minimum tread depth."""
        items = self.list_unbound()
        return [
            i
            for i in items
            if isinstance(i.get("tread_depth_mm"), (int, float)) and i["tread_depth_mm"] <= self.MIN_TREAD_DEPTH_MM
        ]

    def get_fleet_avg_tread_depth(self) -> float:
        items = self.list_unbound()
        depths = [i["tread_depth_mm"] for i in items if isinstance(i.get("tread_depth_mm"), (int, float))]
        if not depths:
            return 0.0
        return round(sum(depths) / len(depths), 2)

    def rank_tires_by_wear(self) -> list[dict]:
        """Rank tires by tread life remaining, most worn first."""
        items = self.list_unbound()
        ranked = []
        for item in items:
            depth = item.get("tread_depth_mm", 0)
            initial = item.get("initial_tread_depth_mm", 8.0)
            if not isinstance(depth, (int, float)) or not isinstance(initial, (int, float)):
                continue
            usable = initial - self.MIN_TREAD_DEPTH_MM
            remaining = depth - self.MIN_TREAD_DEPTH_MM
            life_pct = (remaining / usable * 100) if usable > 0 else 0.0
            ranked.append(
                {
                    "tire_id": item["id"],
                    "vehicle_id": item.get("vehicle_id", ""),
                    "position": item.get("tire_position", ""),
                    "tread_depth_mm": round(depth, 2),
                    "life_remaining_pct": round(max(life_pct, 0), 1),
                }
            )
        ranked.sort(key=lambda x: x["life_remaining_pct"])
        return ranked

    def record_measurement(self, tire_id: str, tread_depth_mm: float, mileage: float) -> dict:
        if tread_depth_mm < 0:
            raise ValidationError("Tread depth cannot be negative")
        if mileage < 0:
            raise ValidationError("Mileage cannot be negative")
        with self._guarded_write("record_measurement", tire_id) as items:
            item = next((i for i in items if i["id"] == tire_id), None)
            if not item:
                raise NotFoundError(f"Tire {tire_id} not found")
            item["tread_depth_mm"] = tread_depth_mm
            item["mileage_at_measurement"] = mileage
            item["updated_at"] = current_timestamp()
        self._audit("record_measurement", tire_id, {"tread_depth_mm": tread_depth_mm, "mileage": mileage})
        return item
