"""Fleet hazmat compliance and dangerous goods management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetHazmatComplianceManager(BaseManager):
    """Fleet hazardous materials compliance and documentation."""

    COLLECTION_NAME = "fleet_hazmat_compliance"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"shipment_id", "un_number", "hazard_class"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("shipment_id", "")) > 100:
            raise ValidationError("shipment_id too long (max 100)")
        if len(data.get("un_number", "")) > 20:
            raise ValidationError("un_number too long (max 20)")
        if len(data.get("hazard_class", "")) > 50:
            raise ValidationError("hazard_class too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "carrier_certification",
            "documentation_status",
            "driver_id",
            "emergency_contact",
            "emergency_response_guide",
            "hazard_class",
            "incident_count",
            "inspection_date",
            "notes",
            "packing_group",
            "placarding_required",
            "proper_shipping_name",
            "quantity_kg",
            "shipment_id",
            "special_provisions",
            "tags",
            "un_number",
            "vehicle_id",
        }

    def compliance_overview(self) -> dict:
        """Overview of hazmat compliance status."""
        items = self.list_unbound()
        by_class: dict[str, int] = {}
        total_quantity = 0.0
        documented = 0
        undocumented = 0
        for item in items:
            hclass = item.get("hazard_class", "unknown")
            qty = float(item.get("quantity_kg", 0))
            doc_status = item.get("documentation_status", "pending")
            by_class[hclass] = by_class.get(hclass, 0) + 1
            total_quantity += qty
            if doc_status == "complete":
                documented += 1
            else:
                undocumented += 1
        total = len(items)
        return {
            "total_shipments": total,
            "total_quantity_kg": round(total_quantity, 1),
            "documented_pct": (round(documented / total * 100, 1) if total > 0 else 0.0),
            "undocumented": undocumented,
            "by_hazard_class": by_class,
        }

    def incident_tracking(self) -> dict:
        """Track hazmat incidents."""
        items = self.list_unbound()
        total_incidents = 0
        incident_records: list[dict] = []
        for item in items:
            count = int(item.get("incident_count", 0))
            total_incidents += count
            if count > 0:
                incident_records.append(
                    {
                        "shipment_id": item.get("shipment_id", ""),
                        "un_number": item.get("un_number", ""),
                        "hazard_class": item.get("hazard_class", ""),
                        "incidents": count,
                    }
                )
        incident_records.sort(key=lambda x: x["incidents"], reverse=True)
        return {
            "total_incidents": total_incidents,
            "shipments_with_incidents": len(incident_records),
            "records": incident_records[:10],
        }

    def certification_status(self) -> dict:
        """Check carrier and driver certifications."""
        items = self.list_unbound()
        certified_carriers = 0
        uncertified = 0
        by_driver: dict[str, int] = {}
        for item in items:
            cert = item.get("carrier_certification", "")
            driver = item.get("driver_id", "")
            if cert:
                certified_carriers += 1
            else:
                uncertified += 1
            if driver:
                by_driver[driver] = by_driver.get(driver, 0) + 1
        return {
            "certified_shipments": certified_carriers,
            "uncertified_shipments": uncertified,
            "drivers_handling_hazmat": len(by_driver),
        }

    def packing_group_analysis(self) -> dict:
        """Analyze shipments by packing group."""
        items = self.list_unbound()
        by_group: dict[str, dict] = {}
        for item in items:
            group = item.get("packing_group", "unspecified")
            qty = float(item.get("quantity_kg", 0))
            if group not in by_group:
                by_group[group] = {"count": 0, "quantity": 0.0}
            by_group[group]["count"] += 1
            by_group[group]["quantity"] += qty
        result: list[dict] = []
        for group, data in by_group.items():
            result.append(
                {
                    "packing_group": group,
                    "shipments": data["count"],
                    "total_quantity_kg": round(data["quantity"], 1),
                }
            )
        return {"by_packing_group": result}

    def approve_documentation(self, shipment_id: str) -> dict:
        """Approve hazmat documentation for a shipment."""
        with self._guarded_write("approve_documentation", shipment_id) as items:
            item = next((i for i in items if i["id"] == shipment_id), None)
            if not item:
                raise NotFoundError(f"Shipment {shipment_id} not found")
            item["documentation_status"] = "complete"
            item["updated_at"] = current_timestamp()
        self._audit("approve_documentation", shipment_id, {})
        return item
