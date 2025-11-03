"""Domain manager for weigh station records."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp, generate_id
from .validators import sanitize_text


class WeighStationManager(BaseManager):
    """Manager for weigh station records operations."""

    COLLECTION_NAME = "weigh_station_records"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"gross_weight", "vehicle_id", "station_name", "max_allowed_weight"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("vehicle_id", ""))) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(str(data.get("station_name", ""))) > 200:
            raise ValidationError("station_name too long (max 200)")
        if len(str(data.get("location", ""))) > 200:
            raise ValidationError("location too long (max 200)")
        if len(str(data.get("officer_id", ""))) > 50:
            raise ValidationError("officer_id too long (max 50)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "location",
            "officer_id",
            "axle_weights",
            "gross_weight",
            "vehicle_id",
            "notes",
            "max_allowed_weight",
            "station_name",
        }

    def check_weight_compliance(self, record_id: str) -> dict:
        """Check if the recorded weight is within legal limits."""
        records = self.list_unbound()
        record = next((r for r in records if r["id"] == record_id), None)
        if not record:
            raise NotFoundError(f"Record {record_id} not found")
        gross = record.get("gross_weight", 0)
        max_allowed = record.get("max_allowed_weight", 80000)
        overweight = gross - max_allowed
        tolerance = max_allowed * 0.02
        axle_weights = record.get("axle_weights", [])
        axle_violations = []
        for i, aw in enumerate(axle_weights):
            axle_limit = aw.get("limit", 20000)
            axle_actual = aw.get("weight", 0)
            if axle_actual > axle_limit:
                axle_violations.append(
                    {
                        "axle": i + 1,
                        "weight": axle_actual,
                        "limit": axle_limit,
                        "over_by": axle_actual - axle_limit,
                    }
                )
        return {
            "record_id": record_id,
            "gross_weight": gross,
            "max_allowed": max_allowed,
            "overweight_lbs": max(0, overweight),
            "within_tolerance": overweight <= tolerance,
            "compliant": overweight <= 0,
            "axle_violations": axle_violations,
            "total_violations": len(axle_violations) + (1 if overweight > 0 else 0),
        }

    def issue_citation(self, record_id: str, violation_type: str, fine_amount: float) -> dict:
        """Issue a weight violation citation."""
        if len(violation_type) > 100:
            raise ValidationError("violation_type too long (max 100)")
        if fine_amount < 0:
            raise ValidationError("Fine amount cannot be negative")
        with self._guarded_write("issue_citation", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            citations = record.get("citations", [])
            citation = {
                "id": generate_id(),
                "violation_type": violation_type,
                "fine_amount": round(fine_amount, 2),
                "issued_at": current_timestamp(),
            }
            citations.append(citation)
            record["citations"] = citations
            record["total_fines"] = round(sum(c["fine_amount"] for c in citations), 2)
            record["updated_at"] = current_timestamp()
        self._audit("issue_citation", record_id, {"violation": violation_type, "fine": fine_amount})
        return record

    def calculate_fine(self, overweight_lbs: int) -> dict:
        """Calculate fine based on weight violation severity (tiered schedule)."""
        if overweight_lbs < 0:
            raise ValidationError("Overweight pounds cannot be negative")
        if overweight_lbs == 0:
            return {"overweight_lbs": 0, "fine": 0.0, "tier": "none"}
        if overweight_lbs <= 2000:
            fine = overweight_lbs * 0.05
            tier = "minor"
        elif overweight_lbs <= 5000:
            fine = 100 + (overweight_lbs - 2000) * 0.10
            tier = "moderate"
        elif overweight_lbs <= 10000:
            fine = 400 + (overweight_lbs - 5000) * 0.20
            tier = "serious"
        else:
            fine = 1400 + (overweight_lbs - 10000) * 0.50
            tier = "critical"
        return {
            "overweight_lbs": overweight_lbs,
            "fine": round(fine, 2),
            "tier": tier,
            "out_of_service": overweight_lbs > 10000,
        }

    def get_vehicle_weight_history(self, vehicle_id: str) -> dict:
        """Get weight check history for a specific vehicle."""
        if len(vehicle_id) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        records = self.list_unbound()
        vehicle_records = [r for r in records if r.get("vehicle_id") == vehicle_id]
        weights = [r.get("gross_weight", 0) for r in vehicle_records]
        violations = [r for r in vehicle_records if r.get("gross_weight", 0) > r.get("max_allowed_weight", 80000)]
        total_fines = sum(r.get("total_fines", 0) for r in vehicle_records)
        return {
            "vehicle_id": vehicle_id,
            "total_checks": len(vehicle_records),
            "violations": len(violations),
            "violation_rate": round(len(violations) / max(len(vehicle_records), 1) * 100, 1),
            "avg_weight": round(sum(weights) / max(len(weights), 1), 0) if weights else 0,
            "max_weight": max(weights) if weights else 0,
            "min_weight": min(weights) if weights else 0,
            "total_fines": round(total_fines, 2),
        }
