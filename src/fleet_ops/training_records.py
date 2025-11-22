"""Manager for training records operations."""

from .base_manager import BaseManager
from .constants import TRAINING_TYPES
from .exceptions import NotFoundError, ValidationError


class TrainingRecordsManager(BaseManager):
    """Manage training records."""

    COLLECTION_NAME = "training_records"

    def _validate_data(self, data: dict) -> None:
        """Validate input data before creation."""
        required = {"driver_id", "trainer", "training_date", "training_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("training_type", "")) > 100:
            raise ValidationError("training_type too long (max 100)")
        if len(data.get("trainer", "")) > 200:
            raise ValidationError("trainer too long (max 200)")
        if len(data.get("certificate_number", "")) > 100:
            raise ValidationError("certificate_number too long (max 100)")
        if len(data.get("training_provider", "")) > 200:
            raise ValidationError("training_provider too long (max 200)")
        if len(data.get("location", "")) > 200:
            raise ValidationError("location too long (max 200)")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        """Return fields allowed in update()."""
        return {
            "certificate_number",
            "driver_id",
            "duration_hours",
            "expiry_date",
            "location",
            "notes",
            "passed",
            "score",
            "tags",
            "trainer",
            "training_date",
            "training_provider",
            "training_type",
        }

    def get_by_driver(self, driver_id: str) -> list[dict]:
        """Get records by driver_id."""
        items = self.list_unbound()
        return [i for i in items if i.get("driver_id") == driver_id]

    def get_by_training_type(self, training_type: str, strict: bool = False) -> list[dict]:
        """Get records filtered by training type."""
        if strict and training_type not in TRAINING_TYPES:
            raise ValidationError(f"Unknown training_type: {training_type}. Valid: {TRAINING_TYPES}")
        items = self.list_unbound()
        return [r for r in items if r.get("training_type") == training_type]

    def get_expiring_certifications(self, days: int = 30) -> list[dict]:
        """Get training certifications expiring soon."""
        from datetime import datetime, timedelta, timezone

        cutoff = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        items = self.list_unbound()
        return [r for r in items if r.get("expiry_date", "") <= cutoff and r.get("expiry_date", "") > ""]

    def record_completion(self, record_id: str, score: float) -> dict:
        """Record training completion with score."""
        if score < 0 or score > 100:
            raise ValidationError("Score must be between 0 and 100")
        from .utils import current_timestamp

        with self._guarded_write("record_completion", record_id) as items:
            record = next((r for r in items if r["id"] == record_id), None)
            if not record:
                raise NotFoundError(f"Record {record_id} not found")
            record["score"] = score
            record["passed"] = score >= 70
            record["updated_at"] = current_timestamp()
        self._audit(
            "record_completion",
            record_id,
            {"score": score},
        )
        return record
