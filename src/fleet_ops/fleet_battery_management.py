"""Fleet battery management and monitoring."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetBatteryManagementManager(BaseManager):
    """Fleet battery health monitoring and lifecycle management."""

    COLLECTION_NAME = "fleet_battery_management"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "battery_type", "capacity_kwh"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("battery_type", "")) > 100:
            raise ValidationError("battery_type too long (max 100)")
        cap = data.get("capacity_kwh", 0)
        if not isinstance(cap, (int, float)) or cap <= 0:
            raise ValidationError("capacity_kwh must be positive")

    def _allowed_fields(self) -> set:
        return {
            "battery_type",
            "capacity_kwh",
            "charge_cycles",
            "current_soh_pct",
            "installation_date",
            "last_inspection_date",
            "manufacturer",
            "max_charge_rate_kw",
            "notes",
            "replacement_cost",
            "serial_number",
            "tags",
            "temperature_range_c",
            "vehicle_id",
            "voltage_nominal",
            "warranty_end_date",
        }

    def health_overview(self) -> dict:
        """Overview of fleet battery health."""
        items = self.list_unbound()
        total_capacity = 0.0
        soh_values: list[float] = []
        by_type: dict[str, dict] = {}
        critical_count = 0
        for item in items:
            cap = float(item.get("capacity_kwh", 0))
            soh = float(item.get("current_soh_pct", 100))
            btype = item.get("battery_type", "unknown")
            total_capacity += cap
            soh_values.append(soh)
            if soh < 70:
                critical_count += 1
            if btype not in by_type:
                by_type[btype] = {"count": 0, "capacity": 0.0, "soh_sum": 0.0}
            by_type[btype]["count"] += 1
            by_type[btype]["capacity"] += cap
            by_type[btype]["soh_sum"] += soh
        result: list[dict] = []
        for btype, data in by_type.items():
            result.append(
                {
                    "battery_type": btype,
                    "count": data["count"],
                    "total_capacity_kwh": round(data["capacity"], 1),
                    "avg_soh_pct": round(data["soh_sum"] / data["count"], 1),
                }
            )
        avg_soh = round(sum(soh_values) / len(soh_values), 1) if soh_values else 0.0
        return {
            "total_batteries": len(items),
            "total_capacity_kwh": round(total_capacity, 1),
            "avg_soh_pct": avg_soh,
            "critical_batteries": critical_count,
            "by_type": result,
        }

    def lifecycle_analysis(self) -> dict:
        """Analyze battery lifecycle and replacement needs."""
        items = self.list_unbound()
        replacement_cost = 0.0
        aging: list[dict] = []
        for item in items:
            soh = float(item.get("current_soh_pct", 100))
            cycles = int(item.get("charge_cycles", 0))
            cost = float(item.get("replacement_cost", 0))
            if soh < 80:
                replacement_cost += cost
                aging.append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "soh_pct": soh,
                        "cycles": cycles,
                        "replacement_cost": round(cost, 2),
                    }
                )
        aging.sort(key=lambda x: x["soh_pct"])
        return {
            "batteries_below_80_soh": len(aging),
            "total_replacement_cost": round(replacement_cost, 2),
            "worst_batteries": aging[:10],
        }

    def charging_analysis(self) -> dict:
        """Analyze charging capabilities across the fleet."""
        items = self.list_unbound()
        charge_rates: list[float] = []
        by_manufacturer: dict[str, dict] = {}
        for item in items:
            rate = float(item.get("max_charge_rate_kw", 0))
            mfr = item.get("manufacturer", "unknown")
            if rate > 0:
                charge_rates.append(rate)
            if mfr not in by_manufacturer:
                by_manufacturer[mfr] = {"count": 0, "rates": []}
            by_manufacturer[mfr]["count"] += 1
            if rate > 0:
                by_manufacturer[mfr]["rates"].append(rate)
        result: list[dict] = []
        for mfr, data in by_manufacturer.items():
            avg_rate = round(sum(data["rates"]) / len(data["rates"]), 1) if data["rates"] else 0.0
            result.append(
                {
                    "manufacturer": mfr,
                    "count": data["count"],
                    "avg_charge_rate_kw": avg_rate,
                }
            )
        return {
            "avg_charge_rate_kw": (round(sum(charge_rates) / len(charge_rates), 1) if charge_rates else 0.0),
            "by_manufacturer": result,
        }

    def warranty_status(self) -> dict:
        """Check battery warranty status."""
        items = self.list_unbound()
        now = current_timestamp()[:10]
        in_warranty = 0
        expired = 0
        expiring: list[dict] = []
        for item in items:
            end = item.get("warranty_end_date", "")
            if end:
                if end >= now:
                    in_warranty += 1
                    expiring.append(
                        {
                            "vehicle_id": item.get("vehicle_id", ""),
                            "warranty_end": end,
                            "battery_type": item.get("battery_type", ""),
                        }
                    )
                else:
                    expired += 1
        expiring.sort(key=lambda x: x["warranty_end"])
        return {
            "in_warranty": in_warranty,
            "expired": expired,
            "expiring_soonest": expiring[:10],
        }

    def update_soh(self, record_id: str, soh_pct: float) -> dict:
        """Update battery state of health."""
        if soh_pct < 0 or soh_pct > 100:
            raise ValidationError("SOH must be between 0 and 100")
        with self._guarded_write("update_soh", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Battery {record_id} not found")
            item["current_soh_pct"] = soh_pct
            item["updated_at"] = current_timestamp()
        self._audit("update_soh", record_id, {"soh_pct": soh_pct})
        return item
