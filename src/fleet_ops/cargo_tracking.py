"""Cargo tracking and shipment visibility."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class CargoTrackingManager(BaseManager):
    """Cargo tracking and real-time shipment visibility."""

    COLLECTION_NAME = "cargo_tracking"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"tracking_number", "shipper_name", "consignee_name"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("tracking_number", "")) > 100:
            raise ValidationError("tracking_number too long (max 100)")
        if len(data.get("shipper_name", "")) > 200:
            raise ValidationError("shipper_name too long (max 200)")
        if len(data.get("consignee_name", "")) > 200:
            raise ValidationError("consignee_name too long (max 200)")
        if len(data.get("commodity_description", "")) > 500:
            raise ValidationError("commodity_description too long (max 500)")

    def _allowed_fields(self) -> set:
        return {
            "commodity_description",
            "consignee_name",
            "current_location",
            "declared_value",
            "delivery_date",
            "destination_port",
            "estimated_arrival",
            "freight_class",
            "hazmat_class",
            "last_scan_location",
            "notes",
            "origin_port",
            "package_count",
            "pickup_date",
            "seal_number",
            "shipper_name",
            "shipping_method",
            "tags",
            "total_weight_kg",
            "tracking_number",
            "transit_status",
            "vehicle_id",
            "volume_cbm",
        }

    def shipment_status_overview(self) -> dict:
        """Overview of all shipment statuses."""
        items = self.list_unbound()
        by_status: dict[str, int] = {}
        by_method: dict[str, int] = {}
        total_value = 0.0
        total_weight = 0.0
        total_packages = 0
        for item in items:
            status = item.get("transit_status", "unknown")
            method = item.get("shipping_method", "unknown")
            value = float(item.get("declared_value", 0))
            weight = float(item.get("total_weight_kg", 0))
            packages = int(item.get("package_count", 0))
            by_status[status] = by_status.get(status, 0) + 1
            by_method[method] = by_method.get(method, 0) + 1
            total_value += value
            total_weight += weight
            total_packages += packages
        return {
            "total_shipments": len(items),
            "total_declared_value": round(total_value, 2),
            "total_weight_kg": round(total_weight, 2),
            "total_packages": total_packages,
            "by_status": by_status,
            "by_shipping_method": by_method,
        }

    def hazmat_tracking(self) -> dict:
        """Track hazardous material shipments."""
        items = self.list_unbound()
        hazmat: list[dict] = []
        by_class: dict[str, int] = {}
        for item in items:
            hclass = item.get("hazmat_class", "")
            if hclass:
                by_class[hclass] = by_class.get(hclass, 0) + 1
                hazmat.append(
                    {
                        "tracking_number": item.get("tracking_number", ""),
                        "hazmat_class": hclass,
                        "commodity": item.get("commodity_description", "")[:100],
                        "current_location": item.get("current_location", ""),
                        "transit_status": item.get("transit_status", ""),
                        "weight_kg": float(item.get("total_weight_kg", 0)),
                    }
                )
        return {
            "total_hazmat_shipments": len(hazmat),
            "by_hazmat_class": by_class,
            "active_hazmat": hazmat[:15],
        }

    def port_activity(self) -> dict:
        """Analyze activity by origin and destination ports."""
        items = self.list_unbound()
        origins: dict[str, int] = {}
        destinations: dict[str, int] = {}
        for item in items:
            origin = item.get("origin_port", "")
            dest = item.get("destination_port", "")
            if origin:
                origins[origin] = origins.get(origin, 0) + 1
            if dest:
                destinations[dest] = destinations.get(dest, 0) + 1
        top_origins = sorted(
            [{"port": k, "shipments": v} for k, v in origins.items()],
            key=lambda x: x["shipments"],  # type: ignore[arg-type,return-value]
            reverse=True,
        )[:10]
        top_destinations = sorted(
            [{"port": k, "shipments": v} for k, v in destinations.items()],
            key=lambda x: x["shipments"],  # type: ignore[arg-type,return-value]
            reverse=True,
        )[:10]
        return {
            "unique_origin_ports": len(origins),
            "unique_destination_ports": len(destinations),
            "top_origin_ports": top_origins,
            "top_destination_ports": top_destinations,
        }

    def freight_class_analysis(self) -> dict:
        """Analyze shipments by freight class."""
        items = self.list_unbound()
        by_class: dict[str, dict] = {}
        for item in items:
            fclass = item.get("freight_class", "unknown")
            weight = float(item.get("total_weight_kg", 0))
            volume = float(item.get("volume_cbm", 0))
            value = float(item.get("declared_value", 0))
            if fclass not in by_class:
                by_class[fclass] = {
                    "count": 0,
                    "total_weight": 0.0,
                    "total_volume": 0.0,
                    "total_value": 0.0,
                }
            by_class[fclass]["count"] += 1
            by_class[fclass]["total_weight"] += weight
            by_class[fclass]["total_volume"] += volume
            by_class[fclass]["total_value"] += value
        result: list[dict] = []
        for fclass, data in by_class.items():
            count = data["count"]
            result.append(
                {
                    "freight_class": fclass,
                    "shipments": count,
                    "avg_weight_kg": round(data["total_weight"] / count, 2),
                    "avg_volume_cbm": round(data["total_volume"] / count, 2),
                    "total_value": round(data["total_value"], 2),
                }
            )
        result.sort(key=lambda x: x["shipments"], reverse=True)  # type: ignore[arg-type,return-value]
        return {"freight_classes": result}

    def update_location(self, shipment_id: str, location: str) -> dict:
        """Update current location of a shipment."""
        if not location or len(location) > 300:
            raise ValidationError("Valid location required (max 300)")
        with self._guarded_write("update_location", shipment_id) as items:
            item = next(
                (i for i in items if i["id"] == shipment_id),
                None,
            )
            if not item:
                raise NotFoundError(f"Shipment {shipment_id} not found")
            item["current_location"] = location
            item["last_scan_location"] = location
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_location",
            shipment_id,
            {"location": location},
        )
        return item
