"""Fleet operations shipment tracking module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class ShipmentTrackingManager(BaseManager):
    """Manager for shipments operations."""

    COLLECTION_NAME = "shipments"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"destination", "origin", "shipment_number", "shipper_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("shipment_number", "")) > 50:
            raise ValidationError("shipment_number too long (max 50)")
        if len(data.get("origin", "")) > 500:
            raise ValidationError("origin too long (max 500)")
        if len(data.get("destination", "")) > 500:
            raise ValidationError("destination too long (max 500)")
        if len(data.get("commodity", "")) > 200:
            raise ValidationError("commodity too long (max 200)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "carrier_id",
            "commodity",
            "consignee_id",
            "delivery_date",
            "destination",
            "eta",
            "notes",
            "origin",
            "pickup_date",
            "pieces",
            "proof_of_delivery",
            "shipment_number",
            "shipper_id",
            "tags",
            "weight_kg",
        }

    def add_milestone(self, shipment_id: str, milestone_type: str, location: str) -> dict:
        """Add a tracking milestone to a shipment."""
        valid_milestones = (
            "picked_up",
            "in_transit",
            "at_terminal",
            "out_for_delivery",
            "delivered",
            "exception",
            "returned",
            "customs_hold",
        )
        if milestone_type not in valid_milestones:
            raise ValidationError(f"Invalid milestone: {milestone_type}. Valid: {valid_milestones}")
        if len(location) > 500:
            raise ValidationError("location too long (max 500)")
        from .utils import current_timestamp, generate_id

        with self._guarded_write("add_milestone", shipment_id) as items:
            shipment = next((s for s in items if s["id"] == shipment_id), None)
            if not shipment:
                raise NotFoundError(f"Shipment {shipment_id} not found")
            milestones = shipment.get("milestones", [])
            milestones.append(
                {
                    "id": generate_id(),
                    "type": milestone_type,
                    "location": location,
                    "timestamp": current_timestamp(),
                }
            )
            shipment["milestones"] = milestones
            shipment["current_status"] = milestone_type
            shipment["current_location"] = location
            if milestone_type == "delivered":
                shipment["actual_delivery"] = current_timestamp()
            shipment["updated_at"] = current_timestamp()
        self._audit(
            "add_milestone",
            shipment_id,
            {
                "milestone": milestone_type,
                "location": location,
            },
        )
        return shipment

    def calculate_eta_accuracy(self, shipment_id: str) -> dict:
        """Calculate how accurate the ETA prediction was."""
        shipment = self.get(shipment_id)
        if not shipment:
            raise NotFoundError(f"Shipment {shipment_id} not found")
        import datetime

        eta = shipment.get("eta", "")
        actual = shipment.get("actual_delivery", "")
        if not eta or not actual:
            return {"shipment_id": shipment_id, "accuracy": None, "reason": "missing dates"}
        try:
            eta_dt = datetime.datetime.fromisoformat(eta.replace("Z", "+00:00"))
            actual_dt = datetime.datetime.fromisoformat(actual.replace("Z", "+00:00"))
            diff_hours = (actual_dt - eta_dt).total_seconds() / 3600
        except (ValueError, TypeError):
            return {"shipment_id": shipment_id, "accuracy": None, "reason": "invalid dates"}
        if abs(diff_hours) <= 2:
            accuracy = "excellent"
        elif abs(diff_hours) <= 8:
            accuracy = "good"
        elif abs(diff_hours) <= 24:
            accuracy = "fair"
        else:
            accuracy = "poor"
        return {
            "shipment_id": shipment_id,
            "eta": eta,
            "actual_delivery": actual,
            "variance_hours": round(diff_hours, 2),
            "early": diff_hours < 0,
            "accuracy": accuracy,
        }

    def record_proof_of_delivery(self, shipment_id: str, signer_name: str, signature_ref: str = "") -> dict:
        """Record proof of delivery with signer information."""
        if len(signer_name) > 200:
            raise ValidationError("signer_name too long (max 200)")
        if len(signature_ref) > 500:
            raise ValidationError("signature_ref too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("record_pod", shipment_id) as items:
            shipment = next((s for s in items if s["id"] == shipment_id), None)
            if not shipment:
                raise NotFoundError(f"Shipment {shipment_id} not found")
            shipment["proof_of_delivery"] = {
                "signer_name": signer_name,
                "signature_ref": signature_ref,
                "signed_at": current_timestamp(),
            }
            shipment["current_status"] = "delivered"
            shipment["actual_delivery"] = current_timestamp()
            shipment["updated_at"] = current_timestamp()
        self._audit("record_pod", shipment_id, {"signer": signer_name})
        return shipment

    def report_exception(self, shipment_id: str, exception_type: str, description: str) -> dict:
        """Report a shipment exception (delay, damage, etc)."""
        valid_exceptions = ("delay", "damage", "loss", "refused", "wrong_address", "customs_issue", "weather")
        if exception_type not in valid_exceptions:
            raise ValidationError(f"Invalid exception: {exception_type}. Valid: {valid_exceptions}")
        if len(description) > 1000:
            raise ValidationError("description too long (max 1000)")
        from .utils import current_timestamp, generate_id

        with self._guarded_write("report_exception", shipment_id) as items:
            shipment = next((s for s in items if s["id"] == shipment_id), None)
            if not shipment:
                raise NotFoundError(f"Shipment {shipment_id} not found")
            exceptions = shipment.get("exceptions", [])
            exceptions.append(
                {
                    "id": generate_id(),
                    "type": exception_type,
                    "description": description,
                    "reported_at": current_timestamp(),
                    "resolved": False,
                }
            )
            shipment["exceptions"] = exceptions
            shipment["has_exceptions"] = True
            shipment["current_status"] = "exception"
            shipment["updated_at"] = current_timestamp()
        self._audit(
            "report_exception",
            shipment_id,
            {
                "type": exception_type,
                "description_length": len(description),
            },
        )
        return shipment

    def get_transit_time_stats(self, origin: str = "", destination: str = "") -> dict:
        """Calculate average transit times for a lane."""
        import datetime

        items = self.list_unbound()
        completed = []
        for s in items:
            if s.get("current_status") != "delivered":
                continue
            if origin and s.get("origin") != origin:
                continue
            if destination and s.get("destination") != destination:
                continue
            pickup = s.get("pickup_date", "")
            delivery = s.get("actual_delivery", "")
            if not pickup or not delivery:
                continue
            try:
                p_dt = datetime.datetime.fromisoformat(pickup.replace("Z", "+00:00"))
                d_dt = datetime.datetime.fromisoformat(delivery.replace("Z", "+00:00"))
                hours = (d_dt - p_dt).total_seconds() / 3600
                if hours > 0:
                    completed.append(hours)
            except (ValueError, TypeError):
                pass
        if not completed:
            return {"sample_size": 0, "stats": {}}
        completed.sort()
        avg = sum(completed) / len(completed)
        median = completed[len(completed) // 2]
        return {
            "origin": origin or "all",
            "destination": destination or "all",
            "sample_size": len(completed),
            "stats": {
                "avg_hours": round(avg, 1),
                "median_hours": round(median, 1),
                "min_hours": round(completed[0], 1),
                "max_hours": round(completed[-1], 1),
                "p90_hours": round(completed[int(len(completed) * 0.9)], 1),
            },
        }
