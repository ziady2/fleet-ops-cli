"""Fleet border crossing and international transit."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetBorderCrossingManager(BaseManager):
    """Fleet border crossing documentation and tracking."""

    COLLECTION_NAME = "fleet_border_crossing"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"crossing_point", "origin_country", "destination_country"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("crossing_point", "")) > 200:
            raise ValidationError("crossing_point too long (max 200)")
        if len(data.get("origin_country", "")) > 100:
            raise ValidationError("origin_country too long (max 100)")
        if len(data.get("destination_country", "")) > 100:
            raise ValidationError("destination_country too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "broker_name",
            "cargo_description",
            "crossing_date",
            "crossing_point",
            "customs_fees",
            "delay_hours",
            "destination_country",
            "driver_id",
            "inspection_required",
            "notes",
            "origin_country",
            "permit_number",
            "processing_time_min",
            "tags",
            "vehicle_id",
        }

    def crossing_overview(self) -> dict:
        """Overview of border crossings."""
        items = self.list_unbound()
        by_point: dict[str, int] = {}
        by_corridor: dict[str, int] = {}
        total_fees = 0.0
        total_delays = 0.0
        for item in items:
            point = item.get("crossing_point", "unknown")
            origin = item.get("origin_country", "")
            dest = item.get("destination_country", "")
            fees = float(item.get("customs_fees", 0))
            delay = float(item.get("delay_hours", 0))
            corridor = f"{origin}->{dest}"
            by_point[point] = by_point.get(point, 0) + 1
            by_corridor[corridor] = by_corridor.get(corridor, 0) + 1
            total_fees += fees
            total_delays += delay
        return {
            "total_crossings": len(items),
            "total_customs_fees": round(total_fees, 2),
            "total_delay_hours": round(total_delays, 1),
            "by_crossing_point": by_point,
            "by_corridor": by_corridor,
        }

    def processing_efficiency(self) -> dict:
        """Analyze border processing efficiency."""
        items = self.list_unbound()
        processing_times: list[float] = []
        by_point: dict[str, list[float]] = {}
        for item in items:
            pt = float(item.get("processing_time_min", 0))
            point = item.get("crossing_point", "unknown")
            if pt > 0:
                processing_times.append(pt)
                if point not in by_point:
                    by_point[point] = []
                by_point[point].append(pt)
        point_avg: list[dict] = []
        for point, times in by_point.items():
            point_avg.append(
                {
                    "crossing_point": point,
                    "avg_processing_min": round(sum(times) / len(times), 1),
                    "crossings": len(times),
                }
            )
        point_avg.sort(key=lambda x: x["avg_processing_min"], reverse=True)
        return {
            "avg_processing_min": (
                round(sum(processing_times) / len(processing_times), 1) if processing_times else 0.0
            ),
            "by_crossing_point": point_avg,
        }

    def inspection_analysis(self) -> dict:
        """Analyze inspection rates at crossings."""
        items = self.list_unbound()
        inspected = 0
        not_inspected = 0
        by_point: dict[str, dict] = {}
        for item in items:
            required = item.get("inspection_required", False)
            point = item.get("crossing_point", "unknown")
            if required:
                inspected += 1
            else:
                not_inspected += 1
            if point not in by_point:
                by_point[point] = {"inspected": 0, "total": 0}
            by_point[point]["total"] += 1
            if required:
                by_point[point]["inspected"] += 1
        result: list[dict] = []
        for point, data in by_point.items():
            rate = round(data["inspected"] / data["total"] * 100, 1) if data["total"] > 0 else 0.0
            result.append(
                {
                    "crossing_point": point,
                    "inspection_rate_pct": rate,
                    "total_crossings": data["total"],
                }
            )
        return {
            "total_inspected": inspected,
            "inspection_rate_pct": (round(inspected / len(items) * 100, 1) if items else 0.0),
            "by_crossing_point": result,
        }

    def cost_breakdown(self) -> dict:
        """Break down border crossing costs."""
        items = self.list_unbound()
        by_corridor: dict[str, float] = {}
        for item in items:
            origin = item.get("origin_country", "")
            dest = item.get("destination_country", "")
            fees = float(item.get("customs_fees", 0))
            corridor = f"{origin}->{dest}"
            by_corridor[corridor] = by_corridor.get(corridor, 0) + fees
        result: list[dict] = []
        for corridor, total in by_corridor.items():
            result.append({"corridor": corridor, "total_fees": round(total, 2)})
        result.sort(key=lambda x: x["total_fees"], reverse=True)
        return {"cost_by_corridor": result}

    def record_crossing(self, record_id: str, processing_min: float) -> dict:
        """Record a completed border crossing."""
        if processing_min < 0:
            raise ValidationError("Processing time cannot be negative")
        with self._guarded_write("record_crossing", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Crossing {record_id} not found")
            item["processing_time_min"] = processing_min
            item["crossing_date"] = current_timestamp()[:10]
            item["updated_at"] = current_timestamp()
        self._audit("record_crossing", record_id, {"processing_min": processing_min})
        return item
