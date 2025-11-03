"""Equipment calibration tracking and scheduling."""

from datetime import datetime, timedelta

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class EquipmentCalibrationManager(BaseManager):
    """Equipment calibration tracking and scheduling."""

    COLLECTION_NAME = "equipment_calibrations"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"calibration_type", "equipment_id", "equipment_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("equipment_id", "")) > 100:
            raise ValidationError("equipment_id too long (max 100)")
        if len(data.get("equipment_type", "")) > 100:
            raise ValidationError("equipment_type too long (max 100)")
        if len(data.get("technician_name", "")) > 200:
            raise ValidationError("technician_name too long (max 200)")
        if len(data.get("certificate_number", "")) > 100:
            raise ValidationError("certificate_number too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "accuracy_after",
            "accuracy_before",
            "calibration_interval_days",
            "calibration_type",
            "certificate_number",
            "cost",
            "equipment_id",
            "equipment_type",
            "last_calibration_date",
            "location",
            "next_calibration_date",
            "notes",
            "passed",
            "tags",
            "technician_name",
            "tolerance_max",
            "tolerance_min",
            "vendor",
        }

    def calibration_schedule_forecast(self, days_ahead: int = 90) -> list[dict]:
        """Forecast upcoming calibrations within a time window."""
        items = self.list_unbound()
        cutoff = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat()
        now = datetime.utcnow().isoformat()
        upcoming: list[dict] = []
        for item in items:
            next_cal = item.get("next_calibration_date", "")
            if next_cal and now <= next_cal <= cutoff:
                days_left = max(
                    0,
                    (datetime.fromisoformat(next_cal) - datetime.utcnow()).days,
                )
                urgency = "overdue"
                if days_left > 0:
                    urgency = "critical" if days_left <= 7 else "upcoming"
                upcoming.append(
                    {
                        "equipment_id": item.get("equipment_id", ""),
                        "equipment_type": item.get("equipment_type", ""),
                        "next_calibration": next_cal,
                        "days_remaining": days_left,
                        "urgency": urgency,
                        "last_vendor": item.get("vendor", ""),
                        "estimated_cost": float(item.get("cost", 0)),
                    }
                )
        upcoming.sort(key=lambda x: x["days_remaining"])
        return upcoming

    def accuracy_drift_analysis(self) -> dict:
        """Analyze accuracy drift across calibrations."""
        items = self.list_unbound()
        drifts: list[dict] = []
        total_before = 0.0
        total_after = 0.0
        improved = 0
        degraded = 0
        for item in items:
            before = float(item.get("accuracy_before", 0))
            after = float(item.get("accuracy_after", 0))
            if before > 0 and after > 0:
                drift = round(after - before, 4)
                drift_pct = round(drift / before * 100, 2)
                total_before += before
                total_after += after
                if after > before:
                    improved += 1
                elif after < before:
                    degraded += 1
                drifts.append(
                    {
                        "equipment_id": item.get("equipment_id", ""),
                        "before": before,
                        "after": after,
                        "drift": drift,
                        "drift_pct": drift_pct,
                    }
                )
        drifts.sort(key=lambda x: abs(x["drift_pct"]), reverse=True)
        avg_drift = round((total_after - total_before) / len(drifts), 4) if drifts else 0.0
        return {
            "total_calibrations": len(drifts),
            "improved": improved,
            "degraded": degraded,
            "avg_drift": avg_drift,
            "worst_drifts": drifts[:5],
        }

    def compliance_rate(self) -> dict:
        """Calculate calibration compliance rate."""
        items = self.list_unbound()
        total = len(items)
        passed = sum(1 for i in items if i.get("passed"))
        failed = total - passed
        within_tolerance = 0
        for item in items:
            tmin = float(item.get("tolerance_min", 0))
            tmax = float(item.get("tolerance_max", 0))
            after = float(item.get("accuracy_after", 0))
            if tmin > 0 and tmax > 0 and tmin <= after <= tmax:
                within_tolerance += 1
        return {
            "total_calibrations": total,
            "passed": passed,
            "failed": failed,
            "pass_rate": (round(passed / total * 100, 1) if total > 0 else 0.0),
            "within_tolerance": within_tolerance,
            "tolerance_rate": (round(within_tolerance / total * 100, 1) if total > 0 else 0.0),
        }

    def cost_by_vendor(self) -> dict:
        """Analyze calibration costs by vendor."""
        items = self.list_unbound()
        vendors: dict[str, dict] = {}
        for item in items:
            vendor = item.get("vendor", "unknown")
            cost = float(item.get("cost", 0))
            if vendor not in vendors:
                vendors[vendor] = {
                    "count": 0,
                    "total_cost": 0.0,
                    "passed": 0,
                }
            vendors[vendor]["count"] += 1
            vendors[vendor]["total_cost"] += cost
            if item.get("passed"):
                vendors[vendor]["passed"] += 1
        result: list[dict] = []
        for vendor, data in vendors.items():
            count = data["count"]
            result.append(
                {
                    "vendor": vendor,
                    "calibrations": count,
                    "total_cost": round(data["total_cost"], 2),
                    "avg_cost": round(data["total_cost"] / count, 2),
                    "pass_rate": round(data["passed"] / count * 100, 1),
                }
            )
        result.sort(key=lambda x: x["avg_cost"])
        return {"vendors": result, "total_vendors": len(result)}

    def equipment_reliability_index(self) -> dict:
        """Calculate equipment reliability based on calibration history."""
        items = self.list_unbound()
        equipment: dict[str, dict] = {}
        for item in items:
            eid = item.get("equipment_id", "")
            if eid not in equipment:
                equipment[eid] = {
                    "calibrations": 0,
                    "passed": 0,
                    "total_drift": 0.0,
                    "total_cost": 0.0,
                    "equipment_type": item.get("equipment_type", ""),
                }
            equipment[eid]["calibrations"] += 1
            if item.get("passed"):
                equipment[eid]["passed"] += 1
            before = float(item.get("accuracy_before", 0))
            after = float(item.get("accuracy_after", 0))
            if before > 0 and after > 0:
                equipment[eid]["total_drift"] += abs(after - before)
            equipment[eid]["total_cost"] += float(item.get("cost", 0))
        rankings: list[dict] = []
        for eid, data in equipment.items():
            cal_count = data["calibrations"]
            pass_rate = round(data["passed"] / cal_count * 100, 1) if cal_count > 0 else 0.0
            avg_drift = round(data["total_drift"] / cal_count, 4)
            reliability = round(
                pass_rate * 0.6 + max(0, 100 - avg_drift * 1000) * 0.4,
                1,
            )
            rankings.append(
                {
                    "equipment_id": eid,
                    "equipment_type": data["equipment_type"],
                    "calibrations": cal_count,
                    "pass_rate": pass_rate,
                    "avg_drift": avg_drift,
                    "reliability_index": reliability,
                    "total_cost": round(data["total_cost"], 2),
                }
            )
        rankings.sort(key=lambda x: x["reliability_index"], reverse=True)
        return {
            "equipment_count": len(rankings),
            "rankings": rankings,
        }

    def record_calibration(
        self,
        calibration_id: str,
        accuracy_after: float,
        passed: bool,
    ) -> dict:
        """Record a completed calibration result."""
        with self._guarded_write("record_calibration", calibration_id) as items:
            item = next((i for i in items if i["id"] == calibration_id), None)
            if not item:
                raise NotFoundError(f"Calibration {calibration_id} not found")
            item["accuracy_after"] = accuracy_after
            item["passed"] = passed
            item["last_calibration_date"] = current_timestamp()
            interval = int(item.get("calibration_interval_days", 365))
            item["next_calibration_date"] = (datetime.utcnow() + timedelta(days=interval)).isoformat()
            item["updated_at"] = current_timestamp()
        self._audit(
            "record_calibration",
            calibration_id,
            {"accuracy_after": accuracy_after, "passed": passed},
        )
        return item
