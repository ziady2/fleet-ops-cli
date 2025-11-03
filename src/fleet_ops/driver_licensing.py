"""Driver licensing and certification management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class DriverLicensingManager(BaseManager):
    """Driver licensing and certification management."""

    COLLECTION_NAME = "driver_licenses"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"driver_id", "license_class", "license_number", "state"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("license_number", "")) > 50:
            raise ValidationError("license_number too long (max 50)")
        if len(data.get("state", "")) > 50:
            raise ValidationError("state too long (max 50)")
        if len(data.get("driver_id", "")) > 100:
            raise ValidationError("driver_id too long (max 100)")

    def _allowed_fields(self) -> set:
        return {
            "doubles_triples",
            "driver_id",
            "endorsements",
            "expiration_date",
            "hazmat_endorsement",
            "license_class",
            "license_number",
            "medical_cert_date",
            "medical_cert_expiry",
            "motorcycle",
            "notes",
            "passenger_endorsement",
            "restrictions",
            "school_bus",
            "state",
            "tags",
            "tanker_endorsement",
        }

    def check_expiring_licenses(self, days_ahead: int = 30) -> list[dict]:
        """Compute check expiring licenses."""

        from datetime import datetime, timedelta

        items = self.list_unbound()
        cutoff = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat()
        now = datetime.utcnow().isoformat()
        expiring: list[dict] = []
        for item in items:
            exp = item.get("expiration_date", "")
            if not exp:
                continue
            if now <= exp <= cutoff:
                days_left = max(0, (datetime.fromisoformat(exp) - datetime.utcnow()).days)
                expiring.append(
                    {
                        "driver_id": item.get("driver_id", ""),
                        "license_number": item.get("license_number", ""),
                        "expiration_date": exp,
                        "days_remaining": days_left,
                        "urgency": "critical" if days_left <= 7 else "warning" if days_left <= 14 else "notice",
                    }
                )
        expiring.sort(key=lambda x: x["days_remaining"])
        return expiring

    def endorsement_coverage_report(self) -> dict:
        """Compute endorsement coverage report."""

        items = self.list_unbound()
        total = len(items)
        if total == 0:
            return {"total_drivers": 0, "coverage": {}}
        endorsement_types = [
            "hazmat_endorsement",
            "tanker_endorsement",
            "doubles_triples",
            "passenger_endorsement",
            "school_bus",
            "motorcycle",
        ]
        coverage: dict[str, dict] = {}
        for etype in endorsement_types:
            count = sum(1 for i in items if i.get(etype))
            coverage[etype] = {
                "count": count,
                "percentage": round(count / total * 100, 1),
                "gap": total - count,
            }
        total_endorsements = sum(c["count"] for c in coverage.values())
        max_possible = total * len(endorsement_types)
        return {
            "total_drivers": total,
            "overall_endorsement_rate": round(total_endorsements / max_possible * 100, 1) if max_possible > 0 else 0.0,
            "coverage": coverage,
        }

    def medical_cert_audit(self) -> dict:
        """Compute medical cert audit."""

        from datetime import datetime

        items = self.list_unbound()
        now = datetime.utcnow().isoformat()
        valid = 0
        expired = 0
        missing = 0
        expiring_soon = 0
        for item in items:
            cert_exp = item.get("medical_cert_expiry", "")
            if not cert_exp:
                missing += 1
            elif cert_exp < now:
                expired += 1
            else:
                valid += 1
                from datetime import timedelta

                thirty_days = (datetime.utcnow() + timedelta(days=30)).isoformat()
                if cert_exp <= thirty_days:
                    expiring_soon += 1
        total = len(items)
        compliance_rate = round(valid / total * 100, 1) if total > 0 else 0.0
        return {
            "total_drivers": total,
            "valid_certs": valid,
            "expired_certs": expired,
            "missing_certs": missing,
            "expiring_within_30_days": expiring_soon,
            "compliance_rate": compliance_rate,
            "risk_level": "critical" if compliance_rate < 80 else "moderate" if compliance_rate < 95 else "low",
        }

    def license_class_distribution(self) -> dict:
        """Compute license class distribution."""

        items = self.list_unbound()
        distribution: dict[str, int] = {}
        for item in items:
            lclass = item.get("license_class", "unknown")
            distribution[lclass] = distribution.get(lclass, 0) + 1
        total = len(items)
        percentages: dict[str, float] = {}
        for cls, count in distribution.items():
            percentages[cls] = round(count / total * 100, 1) if total > 0 else 0.0
        sorted_dist = dict(sorted(distribution.items(), key=lambda x: x[1], reverse=True))
        return {
            "total_licenses": total,
            "distribution": sorted_dist,
            "percentages": percentages,
            "most_common": max(distribution, key=lambda k: distribution[k]) if distribution else "",
            "unique_classes": len(distribution),
        }

    def renew_license(self, license_id: str, new_expiration: str) -> dict:
        """Compute renew license."""

        if not new_expiration:
            raise ValidationError("New expiration date is required")
        from datetime import datetime

        try:
            datetime.fromisoformat(new_expiration)
        except (ValueError, TypeError):
            raise ValidationError("Invalid expiration date format")
        with self._guarded_write("renew_license", license_id) as items:
            item = next((i for i in items if i["id"] == license_id), None)
            if not item:
                raise NotFoundError(f"License {license_id} not found")
            old_exp = item.get("expiration_date", "")
            item["expiration_date"] = new_expiration
            item["updated_at"] = current_timestamp()
        self._audit(
            "renew_license",
            license_id,
            {
                "old_expiration": old_exp,
                "new_expiration": new_expiration,
            },
        )
        return item

    def state_compliance_summary(self) -> dict:
        """Compute state compliance summary."""

        items = self.list_unbound()
        states: dict[str, dict] = {}
        for item in items:
            state = item.get("state", "unknown")
            if state not in states:
                states[state] = {"total": 0, "with_medical": 0, "with_hazmat": 0, "expired": 0}
            states[state]["total"] += 1
            if item.get("medical_cert_expiry"):
                states[state]["with_medical"] += 1
            if item.get("hazmat_endorsement"):
                states[state]["with_hazmat"] += 1
            exp = item.get("expiration_date", "")
            if exp:
                from datetime import datetime

                if exp < datetime.utcnow().isoformat():
                    states[state]["expired"] += 1
        for state_data in states.values():
            total = state_data["total"]
            state_data["medical_rate"] = round(state_data["with_medical"] / total * 100, 1) if total > 0 else 0.0
            state_data["hazmat_rate"] = round(state_data["with_hazmat"] / total * 100, 1) if total > 0 else 0.0
            state_data["expiry_rate"] = round(state_data["expired"] / total * 100, 1) if total > 0 else 0.0
        return {"states": states, "total_states": len(states)}
