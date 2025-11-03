"""Manager for drivers operations."""

from .base_manager import BaseManager
from .constants import DRIVER_STATUSES
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class DriverManagementManager(BaseManager):
    """Manage drivers."""

    COLLECTION_NAME = "drivers"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"license_number", "license_type", "name", "phone"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("name", "")) > 200:
            raise ValidationError("name too long (max 200)")
        if len(data.get("license_number", "")) > 50:
            raise ValidationError("license_number too long (max 50)")
        if len(data.get("phone", "")) > 20:
            raise ValidationError("phone too long (max 20)")
        if len(data.get("email", "")) > 200:
            raise ValidationError("email too long (max 200)")
        if len(data.get("address", "")) > 500:
            raise ValidationError("address too long (max 500)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "address",
            "assigned_vehicle",
            "certifications",
            "date_of_birth",
            "driver_status",
            "email",
            "emergency_contact",
            "hire_date",
            "license_number",
            "license_type",
            "name",
            "notes",
            "phone",
            "tags",
        }

    def assign_vehicle(self, driver_id: str, vehicle_id: str) -> dict:
        """Assign a vehicle to a driver."""
        from .utils import current_timestamp

        with self._guarded_write("assign_vehicle", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            driver["assigned_vehicle"] = vehicle_id
            driver["updated_at"] = current_timestamp()
        self._audit("assign_vehicle", driver_id, {"vehicle_id": vehicle_id})
        return driver

    def get_by_license(self, license_number: str) -> dict | None:
        """Find a driver by license number."""
        items = self.list_unbound()
        return next(
            (d for d in items if d.get("license_number") == license_number),
            None,
        )

    def get_active_drivers(self) -> list[dict]:
        """Get all active drivers."""
        items = self.list_unbound()
        return [d for d in items if d.get("driver_status") == "active"]

    def get_by_status(self, driver_status: str) -> list[dict]:
        """Get drivers filtered by status."""
        if driver_status not in DRIVER_STATUSES:
            raise ValidationError(f"Invalid driver_status: {driver_status}")
        items = self.list_unbound()
        return [d for d in items if d.get("driver_status") == driver_status]

    def update_contact(self, driver_id: str, phone: str) -> dict:
        """Update driver contact information."""
        from .validators import validate_string_length

        validate_string_length(phone, "phone", 20)
        from .utils import current_timestamp

        with self._guarded_write("update_contact", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            driver["phone"] = phone
            driver["updated_at"] = current_timestamp()
        self._audit("update_contact", driver_id, {"phone": phone})
        return driver

    def suspend_driver(self, driver_id: str, reason: str, duration_days: int = 30) -> dict:
        """Suspend a driver for a specified duration."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        if duration_days < 1:
            raise ValidationError("duration_days must be positive")
        from .utils import current_timestamp

        with self._guarded_write("suspend_driver", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            driver["suspended"] = True
            driver["suspension_reason"] = reason
            driver["suspension_duration_days"] = duration_days
            driver["suspended_at"] = current_timestamp()
            driver["updated_at"] = current_timestamp()
        self._audit("suspend_driver", driver_id, {"reason": reason, "duration_days": duration_days})
        return driver

    def reinstate_driver(self, driver_id: str) -> dict:
        """Reinstate a suspended driver."""
        from .utils import current_timestamp

        with self._guarded_write("reinstate_driver", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            if not driver.get("suspended"):
                raise ValidationError(f"Driver {driver_id} is not suspended")
            driver["suspended"] = False
            driver.pop("suspension_reason", None)
            driver.pop("suspension_duration_days", None)
            driver.pop("suspended_at", None)
            driver["updated_at"] = current_timestamp()
        self._audit("reinstate_driver", driver_id, {})
        return driver

    def get_suspended_drivers(self) -> list[dict]:
        """Get all suspended drivers."""
        items = self.list_unbound()
        return [d for d in items if d.get("suspended", False)]

    def unassign_vehicle(self, driver_id: str) -> dict:
        """Remove vehicle assignment from a driver."""
        from .utils import current_timestamp

        with self._guarded_write("unassign_vehicle", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            driver.pop("assigned_vehicle", None)
            driver["updated_at"] = current_timestamp()
        self._audit("unassign_vehicle", driver_id, {})
        return driver

    def update_license(self, driver_id: str, license_number: str, license_expiry: str, license_class: str = "") -> dict:
        """Update a driver's license information."""
        if len(license_number) > 50:
            raise ValidationError("license_number too long (max 50)")
        if len(license_expiry) > 30:
            raise ValidationError("license_expiry too long (max 30)")
        if len(license_class) > 20:
            raise ValidationError("license_class too long (max 20)")
        from .utils import current_timestamp

        with self._guarded_write("update_license", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            driver["license_number"] = license_number
            driver["license_expiry"] = license_expiry
            if license_class:
                driver["license_class"] = license_class
            driver["updated_at"] = current_timestamp()
        self._audit(
            "update_license",
            driver_id,
            {
                "license_number": license_number,
                "license_expiry": license_expiry,
            },
        )
        return driver

    def get_drivers_by_license_class(self, license_class: str) -> list[dict]:
        """Get drivers filtered by license class."""
        items = self.list_unbound()
        return [d for d in items if d.get("license_class") == license_class]

    def get_drivers_with_expiring_licenses(self, days: int = 30) -> list[dict]:
        """Get drivers whose licenses expire within the given number of days."""
        from datetime import datetime, timedelta, timezone

        cutoff = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        items = self.list_unbound()
        return [d for d in items if d.get("license_expiry", "") and d["license_expiry"] <= cutoff]

    def get_driver_summary(self) -> dict:
        """Get summary statistics for all drivers."""
        items = self.list_unbound()
        active = [d for d in items if not d.get("suspended", False)]
        suspended = [d for d in items if d.get("suspended", False)]
        assigned = [d for d in active if d.get("assigned_vehicle")]
        return {
            "total_drivers": len(items),
            "active_drivers": len(active),
            "suspended_drivers": len(suspended),
            "assigned_drivers": len(assigned),
            "unassigned_drivers": len(active) - len(assigned),
        }

    def search_drivers(self, query: str) -> list[dict]:
        """Search drivers by name, license number, or phone."""
        if len(query) > 200:
            raise ValidationError("query too long (max 200)")
        items = self.list_unbound()
        q = query.lower()
        return [
            d
            for d in items
            if q in str(d.get("name", "")).lower()
            or q in str(d.get("license_number", "")).lower()
            or q in str(d.get("phone", "")).lower()
        ]

    def record_incident(self, driver_id: str, incident_type: str, description: str = "") -> dict:
        """Record a safety incident for a driver."""
        if len(incident_type) > 100:
            raise ValidationError("incident_type too long (max 100)")
        if len(description) > 500:
            raise ValidationError("description too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("record_incident", driver_id) as items:
            driver = next((d for d in items if d["id"] == driver_id), None)
            if not driver:
                raise NotFoundError(f"Driver {driver_id} not found")
            incidents = driver.get("incidents", [])
            incidents.append(
                {
                    "type": incident_type,
                    "description": description,
                    "recorded_at": current_timestamp(),
                }
            )
            driver["incidents"] = incidents
            driver["updated_at"] = current_timestamp()
        self._audit("record_incident", driver_id, {"incident_type": incident_type})
        return driver

    def fatigue_risk_score(self, driver_id: str, hours_driven: float, rest_hours: float) -> dict:
        """Calculate fatigue risk score based on driving and rest hours."""
        if hours_driven < 0:
            raise ValidationError("Hours driven cannot be negative")
        if rest_hours < 0:
            raise ValidationError("Rest hours cannot be negative")
        driving_risk = min(hours_driven / 11 * 100, 100)
        rest_adequacy = min(rest_hours / 10 * 100, 100)
        risk_score = driving_risk * 0.6 + (100 - rest_adequacy) * 0.4
        return {
            "driver_id": driver_id,
            "hours_driven": hours_driven,
            "rest_hours": rest_hours,
            "driving_risk": round(driving_risk, 1),
            "rest_adequacy": round(rest_adequacy, 1),
            "fatigue_risk_score": round(risk_score, 1),
            "risk_level": (
                "critical"
                if risk_score > 80
                else "high" if risk_score > 60 else "moderate" if risk_score > 40 else "low"
            ),
            "fit_to_drive": risk_score < 70,
            "max_additional_hours": round(max(0, 11 - hours_driven), 1),
        }

    def training_compliance_pct(self, driver_id: str, required_certs: list[str]) -> dict:
        """Check training compliance percentage against required certifications."""
        if not required_certs:
            raise ValidationError("Required certifications list cannot be empty")
        drivers = self.list_unbound()
        driver = next((d for d in drivers if d["id"] == driver_id), None)
        if not driver:
            raise NotFoundError(f"Driver {driver_id} not found")
        held_certs = set(driver.get("certifications", []))
        required_set = set(required_certs)
        met = held_certs & required_set
        missing = required_set - held_certs
        pct = len(met) / len(required_set) * 100
        return {
            "driver_id": driver_id,
            "total_required": len(required_set),
            "completed": len(met),
            "missing": sorted(missing),
            "compliance_pct": round(pct, 1),
            "compliant": pct >= 100,
            "action_needed": "none" if pct >= 100 else "urgent" if pct < 50 else "schedule_training",
        }

    def license_expiry_check(self, days_ahead: int = 90) -> list[dict]:
        """Find drivers with licenses expiring within N days."""
        if days_ahead < 0:
            raise ValidationError("days_ahead cannot be negative")
        from datetime import datetime, timedelta

        cutoff = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat()
        now = datetime.utcnow().isoformat()
        drivers = self.list_unbound()
        expiring = []
        for d in drivers:
            exp = d.get("license_expiry", "")
            if exp and exp <= cutoff:
                try:
                    exp_dt = datetime.fromisoformat(exp.replace("Z", "+00:00"))
                    days_left = max(0, (exp_dt - datetime.utcnow()).days)
                except (ValueError, AttributeError):
                    days_left = 0
                expiring.append(
                    {
                        "driver_id": d["id"],
                        "name": d.get("name", ""),
                        "license_expiry": exp,
                        "days_until_expiry": days_left,
                        "expired": exp < now,
                        "urgency": "expired" if exp < now else "critical" if days_left < 30 else "warning",
                    }
                )
        return sorted(expiring, key=lambda x: x["days_until_expiry"])

    def driver_performance_summary(self, driver_id: str) -> dict:
        """Generate a comprehensive performance summary for a driver."""
        drivers = self.list_unbound()
        driver = next((d for d in drivers if d["id"] == driver_id), None)
        if not driver:
            raise NotFoundError(f"Driver {driver_id} not found")
        trips = driver.get("total_trips", 0)
        on_time = driver.get("on_time_deliveries", 0)
        incidents = driver.get("incident_count", 0)
        rating = driver.get("customer_rating", 0)
        on_time_pct = on_time / max(trips, 1) * 100
        safety_score = max(0, 100 - incidents * 10)
        performance = on_time_pct * 0.4 + safety_score * 0.3 + (rating / 5 * 100) * 0.3
        return {
            "driver_id": driver_id,
            "total_trips": trips,
            "on_time_pct": round(on_time_pct, 1),
            "safety_score": round(safety_score, 1),
            "customer_rating": round(rating, 2),
            "overall_performance": round(performance, 1),
            "rank": (
                "top"
                if performance >= 85
                else "good" if performance >= 70 else "average" if performance >= 50 else "needs_improvement"
            ),
        }
