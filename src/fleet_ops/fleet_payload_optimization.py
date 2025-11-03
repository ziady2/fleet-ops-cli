"""Fleet payload optimization and load planning."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetPayloadOptimizationManager(BaseManager):
    """Fleet payload optimization and weight distribution."""

    COLLECTION_NAME = "fleet_payload_optimization"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"shipment_id", "vehicle_id", "max_payload_kg"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("shipment_id", "")) > 100:
            raise ValidationError("shipment_id too long (max 100)")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        payload = data.get("max_payload_kg", 0)
        if not isinstance(payload, (int, float)) or payload <= 0:
            raise ValidationError("max_payload_kg must be positive")

    def _allowed_fields(self) -> set:
        return {
            "actual_payload_kg",
            "cargo_type",
            "cube_utilization_pct",
            "density_kg_per_m3",
            "max_payload_kg",
            "notes",
            "overweight_violations",
            "pallet_count",
            "route_id",
            "shipment_id",
            "tags",
            "total_volume_m3",
            "vehicle_id",
            "weight_distribution_score",
            "weight_utilization_pct",
        }

    def utilization_overview(self) -> dict:
        """Overview of payload utilization across the fleet."""
        items = self.list_unbound()
        weight_utils: list[float] = []
        cube_utils: list[float] = []
        total_capacity = 0.0
        total_actual = 0.0
        by_cargo: dict[str, dict] = {}
        for item in items:
            max_p = float(item.get("max_payload_kg", 0))
            actual = float(item.get("actual_payload_kg", 0))
            w_util = float(item.get("weight_utilization_pct", 0))
            c_util = float(item.get("cube_utilization_pct", 0))
            cargo = item.get("cargo_type", "general")
            total_capacity += max_p
            total_actual += actual
            if w_util > 0:
                weight_utils.append(w_util)
            if c_util > 0:
                cube_utils.append(c_util)
            if cargo not in by_cargo:
                by_cargo[cargo] = {"count": 0, "weight": 0.0, "capacity": 0.0}
            by_cargo[cargo]["count"] += 1
            by_cargo[cargo]["weight"] += actual
            by_cargo[cargo]["capacity"] += max_p
        result: list[dict] = []
        for cargo, data in by_cargo.items():
            util = round(data["weight"] / data["capacity"] * 100, 1) if data["capacity"] > 0 else 0.0
            result.append(
                {
                    "cargo_type": cargo,
                    "shipments": data["count"],
                    "avg_utilization_pct": util,
                }
            )
        return {
            "total_shipments": len(items),
            "avg_weight_utilization_pct": (round(sum(weight_utils) / len(weight_utils), 1) if weight_utils else 0.0),
            "avg_cube_utilization_pct": (round(sum(cube_utils) / len(cube_utils), 1) if cube_utils else 0.0),
            "fleet_capacity_kg": round(total_capacity, 1),
            "fleet_actual_kg": round(total_actual, 1),
            "by_cargo_type": result,
        }

    def overweight_analysis(self) -> dict:
        """Analyze overweight violations."""
        items = self.list_unbound()
        violations: list[dict] = []
        total_violations = 0
        for item in items:
            count = int(item.get("overweight_violations", 0))
            total_violations += count
            if count > 0:
                violations.append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "shipment_id": item.get("shipment_id", ""),
                        "violations": count,
                        "actual_kg": float(item.get("actual_payload_kg", 0)),
                        "max_kg": float(item.get("max_payload_kg", 0)),
                    }
                )
        violations.sort(key=lambda x: x["violations"], reverse=True)
        return {
            "total_violations": total_violations,
            "shipments_with_violations": len(violations),
            "worst_offenders": violations[:10],
        }

    def density_analysis(self) -> dict:
        """Analyze cargo density patterns."""
        items = self.list_unbound()
        densities: list[dict] = []
        for item in items:
            density = float(item.get("density_kg_per_m3", 0))
            volume = float(item.get("total_volume_m3", 0))
            if density > 0 and volume > 0:
                densities.append(
                    {
                        "cargo_type": item.get("cargo_type", ""),
                        "density_kg_per_m3": round(density, 1),
                        "volume_m3": round(volume, 2),
                        "weight_kg": round(density * volume, 1),
                    }
                )
        densities.sort(key=lambda x: x["density_kg_per_m3"], reverse=True)
        return {"density_data": densities[:15]}

    def distribution_quality(self) -> dict:
        """Analyze weight distribution quality."""
        items = self.list_unbound()
        scores: list[float] = []
        poor_distribution: list[dict] = []
        for item in items:
            score = float(item.get("weight_distribution_score", 0))
            if score > 0:
                scores.append(score)
                if score < 60:
                    poor_distribution.append(
                        {
                            "shipment_id": item.get("shipment_id", ""),
                            "vehicle_id": item.get("vehicle_id", ""),
                            "score": score,
                        }
                    )
        poor_distribution.sort(key=lambda x: x["score"])
        return {
            "avg_distribution_score": (round(sum(scores) / len(scores), 1) if scores else 0.0),
            "poor_distribution_count": len(poor_distribution),
            "worst_distributions": poor_distribution[:10],
        }

    def record_load(self, record_id: str, actual_kg: float) -> dict:
        """Record actual payload weight."""
        if actual_kg < 0:
            raise ValidationError("Actual payload cannot be negative")
        with self._guarded_write("record_load", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Record {record_id} not found")
            max_kg = float(item.get("max_payload_kg", 1))
            item["actual_payload_kg"] = actual_kg
            item["weight_utilization_pct"] = round(actual_kg / max_kg * 100, 1)
            if actual_kg > max_kg:
                violations = int(item.get("overweight_violations", 0))
                item["overweight_violations"] = violations + 1
            item["updated_at"] = current_timestamp()
        self._audit("record_load", record_id, {"actual_kg": actual_kg})
        return item
