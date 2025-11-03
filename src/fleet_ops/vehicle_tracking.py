"""Manager for vehicles operations."""

from .base_manager import BaseManager
from .constants import VEHICLE_TYPES
from .exceptions import AuthorizationError, DuplicateError, NotFoundError, ValidationError
from .validators import sanitize_text


class VehicleTrackingManager(BaseManager):
    """Manage vehicles."""

    COLLECTION_NAME = "vehicles"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"make", "model", "plate_number", "vehicle_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("plate_number", "")) > 20:
            raise ValidationError("plate_number too long (max 20)")
        if len(data.get("make", "")) > 100:
            raise ValidationError("make too long (max 100)")
        if len(data.get("model", "")) > 100:
            raise ValidationError("model too long (max 100)")
        if len(data.get("color", "")) > 50:
            raise ValidationError("color too long (max 50)")
        if len(data.get("vin", "")) > 50:
            raise ValidationError("vin too long (max 50)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "assigned_driver",
            "capacity",
            "color",
            "fuel_type",
            "location",
            "make",
            "mileage",
            "model",
            "notes",
            "plate_number",
            "tags",
            "vehicle_type",
            "vin",
            "year",
        }

    def assign_driver(self, vehicle_id: str, driver_id: str) -> dict:
        """Assign a driver to a vehicle."""
        from .utils import current_timestamp

        with self._guarded_write("assign_driver", vehicle_id) as items:
            vehicle = next((v for v in items if v["id"] == vehicle_id), None)
            if not vehicle:
                raise NotFoundError(f"Vehicle {vehicle_id} not found")
            vehicle["assigned_driver"] = driver_id
            vehicle["updated_at"] = current_timestamp()
        self._audit("assign_driver", vehicle_id, {"driver_id": driver_id})
        return vehicle

    def get_by_plate(self, plate: str) -> dict | None:
        """Find a vehicle by its plate number."""
        items = self.list_unbound()
        return next((v for v in items if v.get("plate_number") == plate), None)

    def get_vehicles_by_type(self, vehicle_type: str, strict: bool = False) -> list[dict]:
        """Get vehicles filtered by type."""
        if strict and vehicle_type not in VEHICLE_TYPES:
            raise ValidationError(f"Unknown vehicle_type: {vehicle_type}. Valid: {VEHICLE_TYPES}")
        items = self.list_unbound()
        return [v for v in items if v.get("vehicle_type") == vehicle_type]

    def update_mileage(self, vehicle_id: str, mileage: float) -> dict:
        """Update vehicle mileage."""
        if mileage < 0:
            raise ValidationError("Mileage cannot be negative")
        from .utils import current_timestamp

        with self._guarded_write("update_mileage", vehicle_id) as items:
            vehicle = next((v for v in items if v["id"] == vehicle_id), None)
            if not vehicle:
                raise NotFoundError(f"Vehicle {vehicle_id} not found")
            vehicle["mileage"] = mileage
            vehicle["updated_at"] = current_timestamp()
        self._audit("update_mileage", vehicle_id, {"mileage": mileage})
        return vehicle

    def create_unique(self, data: dict) -> dict:
        """Create a vehicle, raising DuplicateError if plate exists."""
        existing = self.get_by_plate(data.get("plate_number", ""))
        if existing:
            raise DuplicateError(f"Vehicle with plate {data['plate_number']} already exists")
        return self.create(data)

    def decommission(self, vehicle_id: str, reason: str = "") -> dict:
        """Decommission a vehicle. Requires admin-level access."""
        if self.config.get("role") == "viewer":
            raise AuthorizationError("Viewers cannot decommission vehicles")
        from .utils import current_timestamp

        with self._guarded_write("decommission", vehicle_id) as items:
            vehicle = next((v for v in items if v["id"] == vehicle_id), None)
            if not vehicle:
                raise NotFoundError(f"Vehicle {vehicle_id} not found")
            vehicle["decommissioned"] = True
            vehicle["decommission_reason"] = reason
            vehicle["updated_at"] = current_timestamp()
        self._audit("decommission", vehicle_id, {"reason": reason})
        return vehicle

    def get_vehicles_needing_service(self, mileage_threshold: float = 50000) -> list[dict]:
        """Get vehicles that have exceeded the mileage threshold for service."""
        items = self.list_unbound()
        return [v for v in items if v.get("mileage", 0) >= mileage_threshold]

    def transfer_vehicle(self, vehicle_id: str, new_location: str, transfer_reason: str = "") -> dict:
        """Transfer a vehicle to a new location."""
        if len(new_location) > 200:
            raise ValidationError("new_location too long (max 200)")
        if len(transfer_reason) > 500:
            raise ValidationError("transfer_reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("transfer_vehicle", vehicle_id) as items:
            vehicle = next((v for v in items if v["id"] == vehicle_id), None)
            if not vehicle:
                raise NotFoundError(f"Vehicle {vehicle_id} not found")
            previous_location = vehicle.get("location", "")
            vehicle["location"] = new_location
            vehicle["updated_at"] = current_timestamp()
        self._audit(
            "transfer_vehicle",
            vehicle_id,
            {
                "from": previous_location,
                "to": new_location,
                "reason": transfer_reason,
            },
        )
        return vehicle

    def retire_vehicle(self, vehicle_id: str, reason: str = "") -> dict:
        """Mark a vehicle as retired and remove from active fleet."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("retire_vehicle", vehicle_id) as items:
            vehicle = next((v for v in items if v["id"] == vehicle_id), None)
            if not vehicle:
                raise NotFoundError(f"Vehicle {vehicle_id} not found")
            vehicle["retired"] = True
            vehicle["retired_at"] = current_timestamp()
            vehicle["retirement_reason"] = reason
            vehicle["updated_at"] = current_timestamp()
        self._audit("retire_vehicle", vehicle_id, {"reason": reason})
        return vehicle

    def get_active_vehicles(self) -> list[dict]:
        """Get all non-retired vehicles."""
        items = self.list_unbound()
        return [v for v in items if not v.get("retired", False)]

    def get_unassigned_vehicles(self) -> list[dict]:
        """Get vehicles without an assigned driver."""
        items = self.list_unbound()
        return [v for v in items if not v.get("assigned_driver")]

    def update_registration(self, vehicle_id: str, registration_number: str, expiry_date: str) -> dict:
        """Update vehicle registration details."""
        if len(registration_number) > 50:
            raise ValidationError("registration_number too long (max 50)")
        if len(expiry_date) > 30:
            raise ValidationError("expiry_date too long (max 30)")
        from .utils import current_timestamp

        with self._guarded_write("update_registration", vehicle_id) as items:
            vehicle = next((v for v in items if v["id"] == vehicle_id), None)
            if not vehicle:
                raise NotFoundError(f"Vehicle {vehicle_id} not found")
            vehicle["registration_number"] = registration_number
            vehicle["registration_expiry"] = expiry_date
            vehicle["updated_at"] = current_timestamp()
        self._audit(
            "update_registration",
            vehicle_id,
            {
                "registration_number": registration_number,
                "expiry_date": expiry_date,
            },
        )
        return vehicle

    def get_vehicles_by_fuel_type(self, fuel_type: str) -> list[dict]:
        """Get vehicles filtered by fuel type."""
        items = self.list_unbound()
        return [v for v in items if v.get("fuel_type") == fuel_type]

    def get_fleet_summary(self) -> dict:
        """Get summary statistics for the entire fleet."""
        items = self.list_unbound()
        active = [v for v in items if not v.get("retired", False)]
        by_type: dict[str, int] = {}
        total_mileage = 0.0
        for v in active:
            vtype = v.get("vehicle_type", "unknown")
            by_type[vtype] = by_type.get(vtype, 0) + 1
            total_mileage += v.get("mileage", 0)
        return {
            "total_vehicles": len(items),
            "active_vehicles": len(active),
            "retired_vehicles": len(items) - len(active),
            "by_type": by_type,
            "total_mileage": total_mileage,
            "avg_mileage": total_mileage / len(active) if active else 0,
        }

    def batch_update_location(self, vehicle_ids: list[str], new_location: str) -> dict:
        """Update location for multiple vehicles at once."""
        if len(new_location) > 200:
            raise ValidationError("new_location too long (max 200)")
        updated: list[str] = []
        errors: list[dict] = []
        for vid in vehicle_ids:
            try:
                self.transfer_vehicle(vid, new_location)
                updated.append(vid)
            except (NotFoundError, ValidationError) as exc:
                errors.append({"id": vid, "error": str(exc)})
        return {"updated": updated, "errors": errors}

    def search_vehicles(self, query: str, fields: list[str] | None = None) -> list[dict]:
        """Search vehicles by text query across specified fields."""
        if len(query) > 200:
            raise ValidationError("query too long (max 200)")
        search_fields = fields or ["plate_number", "make", "model", "vin", "notes"]
        items = self.list_unbound()
        query_lower = query.lower()
        results: list[dict] = []
        for item in items:
            for field in search_fields:
                value = str(item.get(field, "")).lower()
                if query_lower in value:
                    results.append(item)
                    break
        return results

    def get_vehicles_by_year_range(self, min_year: int, max_year: int) -> list[dict]:
        """Get vehicles manufactured within a year range."""
        if min_year > max_year:
            raise ValidationError("min_year cannot exceed max_year")
        items = self.list_unbound()
        return [v for v in items if min_year <= v.get("year", 0) <= max_year]

    def calculate_depreciation(self, vehicle_id: str, annual_rate: float = 0.15) -> dict:
        """Calculate estimated depreciation for a vehicle."""
        if annual_rate < 0 or annual_rate > 1:
            raise ValidationError("annual_rate must be between 0 and 1")
        items = self.list_unbound()
        vehicle = next((v for v in items if v["id"] == vehicle_id), None)
        if not vehicle:
            raise NotFoundError(f"Vehicle {vehicle_id} not found")
        purchase_price = vehicle.get("purchase_price", 0)
        year = vehicle.get("year", 2024)
        age = 2025 - year
        current_value = purchase_price * ((1 - annual_rate) ** age)
        return {
            "vehicle_id": vehicle_id,
            "purchase_price": purchase_price,
            "age_years": age,
            "annual_rate": annual_rate,
            "estimated_value": round(current_value, 2),
            "total_depreciation": round(purchase_price - current_value, 2),
        }
