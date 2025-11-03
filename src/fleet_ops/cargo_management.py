"""Manager for cargo items operations."""

from .base_manager import BaseManager
from .constants import CARGO_CLASSIFICATIONS
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class CargoManagementManager(BaseManager):
    """Manage cargo items."""

    COLLECTION_NAME = "cargo_items"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {
            "cargo_id_code",
            "classification",
            "description",
            "weight_kg",
        }
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("cargo_id_code", "")) > 100:
            raise ValidationError("cargo_id_code too long (max 100)")
        if len(data.get("description", "")) > 500:
            raise ValidationError("description too long (max 500)")
        if len(data.get("classification", "")) > 50:
            raise ValidationError("classification too long (max 50)")
        if len(data.get("hazmat_class", "")) > 50:
            raise ValidationError("hazmat_class too long (max 50)")
        if len(data.get("handling_instructions", "")) > 500:
            raise ValidationError("handling_instructions too long (max 500)")
        if len(data.get("origin_country", "")) > 100:
            raise ValidationError("origin_country too long (max 100)")
        if len(data.get("destination_country", "")) > 100:
            raise ValidationError("destination_country too long (max 100)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "cargo_id_code",
            "classification",
            "declared_value",
            "description",
            "destination_country",
            "handling_instructions",
            "hazmat_class",
            "notes",
            "origin_country",
            "tags",
            "temperature_max",
            "temperature_min",
            "volume_m3",
            "weight_kg",
        }

    def classify_cargo(self, cargo_item_id: str, classification: str) -> dict:
        """Classify or reclassify a cargo item."""
        if classification not in CARGO_CLASSIFICATIONS:
            raise ValidationError(f"Invalid classification: {classification}. Valid: {CARGO_CLASSIFICATIONS}")
        from .utils import current_timestamp

        with self._guarded_write("classify_cargo", cargo_item_id) as items:
            cargo = next((c for c in items if c["id"] == cargo_item_id), None)
            if not cargo:
                raise NotFoundError(f"Cargo {cargo_item_id} not found")
            cargo["classification"] = classification
            cargo["updated_at"] = current_timestamp()
        self._audit(
            "classify_cargo",
            cargo_item_id,
            {"classification": classification},
        )
        return cargo

    def get_by_classification(self, classification: str) -> list[dict]:
        """Get records by classification."""
        items = self.list_unbound()
        return [i for i in items if i.get("classification") == classification]

    def get_hazardous(self) -> list[dict]:
        """Get all hazardous cargo items."""
        items = self.list_unbound()
        return [c for c in items if c.get("classification") == "hazardous"]

    def archive_record(self, record_id: str, reason: str = "") -> dict:
        """Archive a record by marking it as archived."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("archive", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["archived"] = True
            record["archived_at"] = current_timestamp()
            record["archive_reason"] = reason
            record["updated_at"] = current_timestamp()
        self._audit("archive", record_id, {"reason": reason})
        return record

    def restore_record(self, record_id: str) -> dict:
        """Restore a previously archived record."""
        from .utils import current_timestamp

        with self._guarded_write("restore", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            if not record.get("archived"):
                raise ValidationError(f"Record {record_id} is not archived")
            record["archived"] = False
            record.pop("archived_at", None)
            record.pop("archive_reason", None)
            record["updated_at"] = current_timestamp()
        self._audit("restore", record_id, {})
        return record

    def get_active_records(self) -> list[dict]:
        """Get all non-archived records."""
        items = self.list_unbound()
        return [r for r in items if not r.get("archived", False)]

    def get_archived_records(self) -> list[dict]:
        """Get all archived records."""
        items = self.list_unbound()
        return [r for r in items if r.get("archived", False)]

    def get_summary(self) -> dict:
        """Get summary statistics for all records."""
        items = self.list_unbound()
        active = [r for r in items if not r.get("archived", False)]
        archived = [r for r in items if r.get("archived", False)]
        all_tags: dict[str, int] = {}
        for item in items:
            for tag in item.get("tags", []):
                all_tags[tag] = all_tags.get(tag, 0) + 1
        return {
            "total_records": len(items),
            "active_records": len(active),
            "archived_records": len(archived),
            "top_tags": dict(sorted(all_tags.items(), key=lambda x: x[1], reverse=True)[:10]),
        }

    def bulk_archive(self, record_ids: list[str], reason: str = "") -> dict:
        """Archive multiple records at once."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        archived: list[str] = []
        errors: list[dict] = []
        for rid in record_ids:
            try:
                self.archive_record(rid, reason)
                archived.append(rid)
            except (NotFoundError, ValidationError) as exc:
                errors.append({"id": rid, "error": str(exc)})
        return {"archived": archived, "errors": errors}

    def get_by_priority(self, priority: str) -> list[dict]:
        """Get records filtered by priority level."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") == priority]

    def get_high_priority(self) -> list[dict]:
        """Get records with high or critical priority."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") in ("high", "critical")]

    def count_by_field(self, field: str) -> dict[str, int]:
        """Count records grouped by a field value."""
        items = self.list_unbound()
        counts: dict[str, int] = {}
        for item in items:
            val = str(item.get(field, "unknown"))
            counts[val] = counts.get(val, 0) + 1
        return counts

    def get_recent(self, limit: int = 20) -> list[dict]:
        """Get the most recently created records."""
        items = self.list_unbound()
        sorted_items = sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)
        return sorted_items[:limit]

    def get_modified_since(self, since_date: str) -> list[dict]:
        """Get records modified after the given date."""
        items = self.list_unbound()
        return [r for r in items if r.get("updated_at", "") >= since_date]

    def weight_volume_ratio(self, cargo_id: str) -> dict:
        """Calculate weight-to-volume ratio for density classification."""
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == cargo_id), None)
        if not record:
            raise NotFoundError(f"Cargo {cargo_id} not found")
        weight = record.get("weight_kg", 0)
        volume = record.get("volume_cbm", 0)
        if volume <= 0:
            return {"cargo_id": cargo_id, "status": "no_volume_data"}
        density = weight / volume
        dim_weight = volume * 167
        chargeable_weight = max(weight, dim_weight)
        return {
            "cargo_id": cargo_id,
            "actual_weight_kg": round(weight, 2),
            "volume_cbm": round(volume, 3),
            "density_kg_cbm": round(density, 2),
            "dimensional_weight_kg": round(dim_weight, 2),
            "chargeable_weight_kg": round(chargeable_weight, 2),
            "classification": "heavy" if density > 300 else "medium" if density > 150 else "light",
        }

    def hazmat_compliance_check(self, cargo_id: str) -> dict:
        """Check hazardous materials compliance requirements."""
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == cargo_id), None)
        if not record:
            raise NotFoundError(f"Cargo {cargo_id} not found")
        hazmat_class = record.get("hazmat_class", "")
        requirements = {
            "placards": bool(hazmat_class),
            "shipping_papers": bool(hazmat_class),
            "emergency_info": bool(hazmat_class),
            "driver_certification": hazmat_class in ("1", "2", "3", "4", "5", "6", "7", "8", "9"),
            "special_packaging": hazmat_class in ("1", "7"),
        }
        met = record.get("compliance_items", [])
        met_set = set(met)
        gaps = [k for k, v in requirements.items() if v and k not in met_set]
        return {
            "cargo_id": cargo_id,
            "hazmat_class": hazmat_class or "none",
            "is_hazmat": bool(hazmat_class),
            "requirements": {k: v for k, v in requirements.items() if v},
            "gaps": gaps,
            "compliant": len(gaps) == 0,
        }

    def stacking_calculation(self, cargo_id: str, max_stack_weight: float = 2000.0) -> dict:
        """Calculate safe stacking limits based on weight and dimensions."""
        if max_stack_weight <= 0:
            raise ValidationError("Max stack weight must be positive")
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == cargo_id), None)
        if not record:
            raise NotFoundError(f"Cargo {cargo_id} not found")
        unit_weight = record.get("weight_kg", 0)
        height = record.get("height_cm", 0)
        stackable = record.get("stackable", True)
        if not stackable or unit_weight <= 0:
            return {"cargo_id": cargo_id, "stackable": False, "max_layers": 1}
        max_layers = int(max_stack_weight / unit_weight) if unit_weight > 0 else 1
        max_height_layers = int(240 / max(height, 1)) if height > 0 else 1
        safe_layers = min(max_layers, max_height_layers)
        return {
            "cargo_id": cargo_id,
            "stackable": True,
            "unit_weight_kg": round(unit_weight, 2),
            "unit_height_cm": round(height, 1),
            "max_layers_by_weight": max_layers,
            "max_layers_by_height": max_height_layers,
            "safe_max_layers": safe_layers,
            "total_stack_weight": round(safe_layers * unit_weight, 2),
        }
