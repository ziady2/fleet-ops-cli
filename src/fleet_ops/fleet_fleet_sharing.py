"""Fleet sharing and collaborative vehicle usage."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetFleetSharingManager(BaseManager):
    """Fleet vehicle sharing and inter-company collaboration."""

    COLLECTION_NAME = "fleet_fleet_sharing"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"agreement_id", "partner_company", "vehicle_count"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("agreement_id", "")) > 100:
            raise ValidationError("agreement_id too long (max 100)")
        if len(data.get("partner_company", "")) > 200:
            raise ValidationError("partner_company too long (max 200)")
        count = data.get("vehicle_count", 0)
        if not isinstance(count, int) or count < 0:
            raise ValidationError("vehicle_count must be non-negative integer")

    def _allowed_fields(self) -> set:
        return {
            "agreement_id",
            "agreement_status",
            "cost_sharing_pct",
            "end_date",
            "insurance_coverage",
            "mileage_cap",
            "notes",
            "partner_company",
            "revenue_earned",
            "shared_routes",
            "start_date",
            "tags",
            "total_shared_days",
            "utilization_pct",
            "vehicle_count",
        }

    def sharing_overview(self) -> dict:
        """Overview of fleet sharing agreements."""
        items = self.list_unbound()
        total_vehicles = 0
        total_revenue = 0.0
        by_status: dict[str, int] = {}
        by_partner: dict[str, int] = {}
        for item in items:
            count = int(item.get("vehicle_count", 0))
            revenue = float(item.get("revenue_earned", 0))
            agreement_status = item.get("agreement_status", "pending")
            partner = item.get("partner_company", "unknown")
            total_vehicles += count
            total_revenue += revenue
            by_status[agreement_status] = by_status.get(agreement_status, 0) + 1
            by_partner[partner] = by_partner.get(partner, 0) + 1
        return {
            "total_agreements": len(items),
            "total_shared_vehicles": total_vehicles,
            "total_revenue": round(total_revenue, 2),
            "by_status": by_status,
            "by_partner": by_partner,
        }

    def utilization_analysis(self) -> dict:
        """Analyze utilization of shared vehicles."""
        items = self.list_unbound()
        utilizations: list[dict] = []
        for item in items:
            util = float(item.get("utilization_pct", 0))
            if util > 0:
                utilizations.append(
                    {
                        "agreement_id": item.get("agreement_id", ""),
                        "partner": item.get("partner_company", ""),
                        "utilization_pct": util,
                        "vehicles": int(item.get("vehicle_count", 0)),
                    }
                )
        utilizations.sort(key=lambda x: x["utilization_pct"], reverse=True)
        avg = round(sum(u["utilization_pct"] for u in utilizations) / len(utilizations), 1) if utilizations else 0.0
        return {
            "avg_utilization_pct": avg,
            "details": utilizations,
        }

    def revenue_analysis(self) -> dict:
        """Analyze revenue from sharing agreements."""
        items = self.list_unbound()
        by_partner: dict[str, dict] = {}
        for item in items:
            partner = item.get("partner_company", "unknown")
            revenue = float(item.get("revenue_earned", 0))
            days = int(item.get("total_shared_days", 0))
            if partner not in by_partner:
                by_partner[partner] = {"revenue": 0.0, "days": 0, "count": 0}
            by_partner[partner]["revenue"] += revenue
            by_partner[partner]["days"] += days
            by_partner[partner]["count"] += 1
        result: list[dict] = []
        for partner, data in by_partner.items():
            rpd = round(data["revenue"] / data["days"], 2) if data["days"] > 0 else 0.0
            result.append(
                {
                    "partner": partner,
                    "total_revenue": round(data["revenue"], 2),
                    "total_days": data["days"],
                    "revenue_per_day": rpd,
                }
            )
        result.sort(key=lambda x: x["total_revenue"], reverse=True)
        return {"revenue_by_partner": result}

    def cost_sharing_report(self) -> dict:
        """Report on cost sharing arrangements."""
        items = self.list_unbound()
        arrangements: list[dict] = []
        for item in items:
            pct = float(item.get("cost_sharing_pct", 0))
            if pct > 0:
                arrangements.append(
                    {
                        "agreement_id": item.get("agreement_id", ""),
                        "partner": item.get("partner_company", ""),
                        "cost_sharing_pct": round(pct, 1),
                        "insurance": item.get("insurance_coverage", ""),
                    }
                )
        return {"cost_sharing_arrangements": arrangements}

    def activate_agreement(self, record_id: str) -> dict:
        """Activate a sharing agreement."""
        with self._guarded_write("activate_agreement", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Agreement {record_id} not found")
            item["agreement_status"] = "active"
            item["start_date"] = current_timestamp()[:10]
            item["updated_at"] = current_timestamp()
        self._audit("activate_agreement", record_id, {})
        return item
