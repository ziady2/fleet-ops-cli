"""Fleet vendor scoring and evaluation."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetVendorScoringManager(BaseManager):
    """Fleet vendor performance scoring and evaluation."""

    COLLECTION_NAME = "fleet_vendor_scoring"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vendor_id", "vendor_name", "service_category"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vendor_id", "")) > 100:
            raise ValidationError("vendor_id too long (max 100)")
        if len(data.get("vendor_name", "")) > 300:
            raise ValidationError("vendor_name too long (max 300)")
        if len(data.get("service_category", "")) > 100:
            raise ValidationError("service_category too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "avg_delivery_time_days",
            "compliance_score",
            "contract_end_date",
            "contract_start_date",
            "cost_competitiveness_score",
            "defect_rate_pct",
            "last_audit_date",
            "notes",
            "on_time_delivery_pct",
            "quality_score",
            "reliability_score",
            "response_time_hours",
            "service_category",
            "tags",
            "total_orders",
            "total_spend",
            "vendor_id",
            "vendor_name",
        }

    def vendor_ranking(self) -> dict:
        """Rank vendors by composite performance score."""
        items = self.list_unbound()
        rankings: list[dict] = []
        for item in items:
            quality = float(item.get("quality_score", 0))
            reliability = float(item.get("reliability_score", 0))
            cost = float(item.get("cost_competitiveness_score", 0))
            compliance = float(item.get("compliance_score", 0))
            on_time = float(item.get("on_time_delivery_pct", 0))
            composite = round(
                (quality * 0.25) + (reliability * 0.25) + (cost * 0.2) + (compliance * 0.15) + (on_time * 0.15),
                2,
            )
            rankings.append(
                {
                    "vendor_id": item.get("vendor_id", ""),
                    "vendor_name": item.get("vendor_name", ""),
                    "composite_score": composite,
                    "quality_score": quality,
                    "reliability_score": reliability,
                    "on_time_pct": on_time,
                }
            )
        rankings.sort(key=lambda x: x["composite_score"], reverse=True)
        return {
            "total_vendors": len(items),
            "rankings": rankings,
        }

    def category_analysis(self) -> dict:
        """Analyze vendor performance by service category."""
        items = self.list_unbound()
        by_category: dict[str, dict] = {}
        for item in items:
            cat = item.get("service_category", "other")
            spend = float(item.get("total_spend", 0))
            orders = int(item.get("total_orders", 0))
            quality = float(item.get("quality_score", 0))
            if cat not in by_category:
                by_category[cat] = {
                    "vendors": 0,
                    "total_spend": 0.0,
                    "total_orders": 0,
                    "quality_sum": 0.0,
                }
            by_category[cat]["vendors"] += 1
            by_category[cat]["total_spend"] += spend
            by_category[cat]["total_orders"] += orders
            by_category[cat]["quality_sum"] += quality
        result: list[dict] = []
        for cat, data in by_category.items():
            count = data["vendors"]
            result.append(
                {
                    "category": cat,
                    "vendors": count,
                    "total_spend": round(data["total_spend"], 2),
                    "total_orders": data["total_orders"],
                    "avg_quality": round(data["quality_sum"] / count, 1),
                }
            )
        result.sort(key=lambda x: x["total_spend"], reverse=True)
        return {"categories": result}

    def spend_analysis(self) -> dict:
        """Analyze vendor spending patterns."""
        items = self.list_unbound()
        total_spend = 0.0
        by_vendor: list[dict] = []
        for item in items:
            spend = float(item.get("total_spend", 0))
            orders = int(item.get("total_orders", 0))
            total_spend += spend
            cost_per_order = round(spend / orders, 2) if orders > 0 else 0.0
            by_vendor.append(
                {
                    "vendor_id": item.get("vendor_id", ""),
                    "vendor_name": item.get("vendor_name", ""),
                    "total_spend": round(spend, 2),
                    "total_orders": orders,
                    "cost_per_order": cost_per_order,
                }
            )
        by_vendor.sort(key=lambda x: x["total_spend"], reverse=True)
        return {
            "total_fleet_spend": round(total_spend, 2),
            "vendor_count": len(items),
            "top_spenders": by_vendor[:10],
        }

    def defect_rate_report(self) -> dict:
        """Report on vendor defect rates."""
        items = self.list_unbound()
        defect_data: list[dict] = []
        total_defect_rate = 0.0
        for item in items:
            defect = float(item.get("defect_rate_pct", 0))
            total_defect_rate += defect
            defect_data.append(
                {
                    "vendor_id": item.get("vendor_id", ""),
                    "vendor_name": item.get("vendor_name", ""),
                    "defect_rate_pct": defect,
                    "total_orders": int(item.get("total_orders", 0)),
                }
            )
        defect_data.sort(key=lambda x: x["defect_rate_pct"], reverse=True)
        avg_defect = round(total_defect_rate / len(items), 2) if items else 0.0
        return {
            "avg_defect_rate_pct": avg_defect,
            "worst_performers": defect_data[:5],
            "best_performers": defect_data[-5:] if len(defect_data) >= 5 else defect_data,
        }

    def update_scores(self, vendor_id: str, quality: float, reliability: float) -> dict:
        """Update vendor quality and reliability scores."""
        if quality < 0 or quality > 100:
            raise ValidationError("quality must be 0-100")
        if reliability < 0 or reliability > 100:
            raise ValidationError("reliability must be 0-100")
        with self._guarded_write("update_scores", vendor_id) as items:
            item = next((i for i in items if i["id"] == vendor_id), None)
            if not item:
                raise NotFoundError(f"Vendor {vendor_id} not found")
            item["quality_score"] = quality
            item["reliability_score"] = reliability
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_scores",
            vendor_id,
            {"quality": quality, "reliability": reliability},
        )
        return item
