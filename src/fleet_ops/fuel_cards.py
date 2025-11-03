"""Manager for fuel cards operations."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class FuelCardsManager(BaseManager):
    """Manage fuel cards."""

    COLLECTION_NAME = "fuel_cards"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"card_number", "driver_id", "provider", "vehicle_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("card_number", "")) > 50:
            raise ValidationError("card_number too long (max 50)")
        if len(data.get("provider", "")) > 200:
            raise ValidationError("provider too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "card_number",
            "card_status",
            "daily_limit",
            "driver_id",
            "expiry_date",
            "last_used_date",
            "monthly_limit",
            "notes",
            "pin_set",
            "provider",
            "tags",
            "total_spent",
            "vehicle_id",
        }

    def activate_card(self, card_id: str) -> dict:
        """Activate a fuel card."""
        from .utils import current_timestamp

        with self._guarded_write("activate_card", card_id) as items:
            card = next((c for c in items if c["id"] == card_id), None)
            if not card:
                raise NotFoundError(f"Card {card_id} not found")
            card["card_status"] = "active"
            card["updated_at"] = current_timestamp()
        self._audit("activate_card", card_id, {})
        return card

    def deactivate_card(self, card_id: str) -> dict:
        """Deactivate a fuel card."""
        from .utils import current_timestamp

        with self._guarded_write("deactivate_card", card_id) as items:
            card = next((c for c in items if c["id"] == card_id), None)
            if not card:
                raise NotFoundError(f"Card {card_id} not found")
            card["card_status"] = "inactive"
            card["updated_at"] = current_timestamp()
        self._audit("deactivate_card", card_id, {})
        return card

    def get_by_driver(self, driver_id: str) -> list[dict]:
        """Get records by driver_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def archive_record(self, record_id: str, reason: str = "") -> dict:
        """Archive a record by marking it as archived."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("archive", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["archived"] = True
            record["archived_at"] = current_timestamp()
            record["archive_reason"] = reason
            record["updated_at"] = current_timestamp()
        self._audit("archive", record_id, {"reason": reason})
        return record

    def restore_record(self, record_id: str) -> dict:
        """Restore a previously archived record."""
        from .utils import current_timestamp

        with self._guarded_write("restore", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            if not record.get("archived"):
                raise ValidationError(f"Record {record_id} is not archived")
            record["archived"] = False
            record.pop("archived_at", None)
            record.pop("archive_reason", None)
            record["updated_at"] = current_timestamp()
        self._audit("restore", record_id, {})
        return record

    def get_active_records(self) -> list[dict]:
        """Get all non-archived records."""
        items = self.list_unbound()
        return [r for r in items if not r.get("archived", False)]

    def get_archived_records(self) -> list[dict]:
        """Get all archived records."""
        items = self.list_unbound()
        return [r for r in items if r.get("archived", False)]

    def get_summary(self) -> dict:
        """Get summary statistics for all records."""
        items = self.list_unbound()
        active = [r for r in items if not r.get("archived", False)]
        archived = [r for r in items if r.get("archived", False)]
        all_tags: dict[str, int] = {}
        for item in items:
            for tag in item.get("tags", []):
                all_tags[tag] = all_tags.get(tag, 0) + 1
        return {
            "total_records": len(items),
            "active_records": len(active),
            "archived_records": len(archived),
            "top_tags": dict(sorted(all_tags.items(), key=lambda x: x[1], reverse=True)[:10]),
        }

    def bulk_archive(self, record_ids: list[str], reason: str = "") -> dict:
        """Archive multiple records at once."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        archived: list[str] = []
        errors: list[dict] = []
        for rid in record_ids:
            try:
                self.archive_record(rid, reason)
                archived.append(rid)
            except (NotFoundError, ValidationError) as exc:
                errors.append({"id": rid, "error": str(exc)})
        return {"archived": archived, "errors": errors}

    def get_by_priority(self, priority: str) -> list[dict]:
        """Get records filtered by priority level."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") == priority]

    def get_high_priority(self) -> list[dict]:
        """Get records with high or critical priority."""
        items = self.list_unbound()
        return [r for r in items if r.get("priority") in ("high", "critical")]

    def count_by_field(self, field: str) -> dict[str, int]:
        """Count records grouped by a field value."""
        items = self.list_unbound()
        counts: dict[str, int] = {}
        for item in items:
            val = str(item.get(field, "unknown"))
            counts[val] = counts.get(val, 0) + 1
        return counts

    def get_recent(self, limit: int = 20) -> list[dict]:
        """Get the most recently created records."""
        items = self.list_unbound()
        sorted_items = sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)
        return sorted_items[:limit]

    def get_modified_since(self, since_date: str) -> list[dict]:
        """Get records modified after the given date."""
        items = self.list_unbound()
        return [r for r in items if r.get("updated_at", "") >= since_date]

    def fraud_detection(self, card_id: str) -> dict:
        """Detect potential fraudulent fuel card transactions."""
        if len(card_id) > 50:
            raise ValidationError("card_id too long (max 50)")
        records = self.list_unbound()
        card_records = [r for r in records if r.get("card_id") == card_id]
        if len(card_records) < 3:
            return {"card_id": card_id, "status": "insufficient_data"}
        amounts = [r.get("amount", 0) for r in card_records]
        avg = sum(amounts) / len(amounts)
        variance = sum((a - avg) ** 2 for a in amounts) / len(amounts)
        std = variance**0.5
        suspicious = []
        for r in card_records:
            amt = r.get("amount", 0)
            if amt > avg + 3 * std or amt > 500:
                suspicious.append(
                    {
                        "transaction_id": r["id"],
                        "amount": round(amt, 2),
                        "deviations": round((amt - avg) / max(std, 1), 2),
                        "flag": "high_amount" if amt > 500 else "statistical_outlier",
                    }
                )
        weekend_txns = sum(1 for r in card_records if r.get("day_of_week", "") in ("Saturday", "Sunday"))
        return {
            "card_id": card_id,
            "total_transactions": len(card_records),
            "avg_amount": round(avg, 2),
            "suspicious_count": len(suspicious),
            "suspicious_transactions": suspicious[:5],
            "weekend_transactions": weekend_txns,
            "risk_score": round(min(100, len(suspicious) * 20 + weekend_txns * 5), 1),
        }

    def spending_by_driver(self) -> dict:
        """Analyze fuel card spending per driver."""
        records = self.list_unbound()
        driver_spend: dict[str, dict] = {}
        for r in records:
            did = r.get("driver_id", "")
            if did not in driver_spend:
                driver_spend[did] = {"total": 0.0, "transactions": 0, "gallons": 0.0}
            driver_spend[did]["total"] += r.get("amount", 0)
            driver_spend[did]["transactions"] += 1
            driver_spend[did]["gallons"] += r.get("gallons", 0)
        sorted_drivers = sorted(driver_spend.items(), key=lambda x: x[1]["total"], reverse=True)
        total = sum(d["total"] for d in driver_spend.values())
        return {
            "total_drivers": len(driver_spend),
            "total_spend": round(total, 2),
            "avg_per_driver": round(total / max(len(driver_spend), 1), 2),
            "top_spenders": [
                {
                    "driver_id": k,
                    "total": round(v["total"], 2),
                    "transactions": v["transactions"],
                    "avg_per_txn": round(v["total"] / max(v["transactions"], 1), 2),
                }
                for k, v in sorted_drivers[:5]
            ],
        }

    def card_utilization_report(self) -> dict:
        """Report on fuel card utilization and activity."""
        records = self.list_unbound()
        cards: dict[str, int] = {}
        for r in records:
            cid = r.get("card_id", "")
            cards[cid] = cards.get(cid, 0) + 1
        active = sum(1 for c in cards.values() if c > 0)
        inactive = len(cards) - active
        return {
            "total_cards": len(cards),
            "active_cards": active,
            "inactive_cards": inactive,
            "utilization_rate": round(active / max(len(cards), 1) * 100, 1),
            "total_transactions": len(records),
            "avg_txns_per_card": round(len(records) / max(len(cards), 1), 1),
        }
