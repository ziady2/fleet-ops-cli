"""Fleet operations bidding management module."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .validators import sanitize_text


class BiddingManager(BaseManager):
    """Manager for bids operations."""

    COLLECTION_NAME = "bids"

    def _validate_data(self, data: dict) -> None:
        """Validate required fields and string lengths."""
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"bid_amount", "carrier_id", "currency", "load_id"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("load_id", "")) > 100:
            raise ValidationError("load_id too long (max 100)")
        if len(data.get("carrier_id", "")) > 100:
            raise ValidationError("carrier_id too long (max 100)")
        if len(data.get("equipment_type", "")) > 100:
            raise ValidationError("equipment_type too long (max 100)")
        if len(data.get("notes", "")) > 1000:
            raise ValidationError("notes too long (max 1000)")

    def _allowed_fields(self) -> set[str]:
        """Fields allowed in update operations."""
        return {
            "bid_amount",
            "carrier_id",
            "carrier_rating",
            "counter_offer",
            "currency",
            "equipment_type",
            "insurance_coverage",
            "load_id",
            "notes",
            "tags",
            "transit_days",
            "valid_until",
        }

    def evaluate_bids(self, load_id: str) -> dict:
        """Score and rank all bids for a load using weighted criteria."""
        if len(load_id) > 100:
            raise ValidationError("load_id too long (max 100)")
        items = self.list_unbound()
        bids = [b for b in items if b.get("load_id") == load_id and b.get("bid_status") != "withdrawn"]
        if not bids:
            return {"load_id": load_id, "bids_evaluated": 0, "rankings": []}
        amounts = [float(b.get("bid_amount", 0)) for b in bids]
        min_amount = min(amounts) if amounts else 1
        max_amount = max(amounts) if amounts else 1
        spread = max_amount - min_amount or 1
        rankings = []
        for bid in bids:
            amount = float(bid.get("bid_amount", 0))
            price_score = max(0, 100 - ((amount - min_amount) / spread) * 100)
            rating = float(bid.get("carrier_rating", 3.0))
            rating_score = (rating / 5.0) * 100
            transit = int(bid.get("transit_days", 7))
            transit_score = max(0, 100 - (transit - 1) * 15)
            insurance = float(bid.get("insurance_coverage", 0))
            insurance_score = min(100, insurance / 1000)
            total_score = price_score * 0.4 + rating_score * 0.3 + transit_score * 0.2 + insurance_score * 0.1
            rankings.append(
                {
                    "bid_id": bid["id"],
                    "carrier_id": bid.get("carrier_id"),
                    "amount": amount,
                    "total_score": round(total_score, 1),
                    "breakdown": {
                        "price": round(price_score, 1),
                        "rating": round(rating_score, 1),
                        "transit": round(transit_score, 1),
                        "insurance": round(insurance_score, 1),
                    },
                }
            )
        rankings.sort(key=lambda x: x["total_score"], reverse=True)
        for i, r in enumerate(rankings):
            r["rank"] = i + 1
        return {"load_id": load_id, "bids_evaluated": len(rankings), "rankings": rankings}

    def award_bid(self, bid_id: str) -> dict:
        """Award a bid and reject all other bids for the same load."""
        from .utils import current_timestamp

        with self._guarded_write("award_bid", bid_id) as items:
            bid = next((b for b in items if b["id"] == bid_id), None)
            if not bid:
                raise NotFoundError(f"Bid {bid_id} not found")
            if bid.get("bid_status") == "awarded":
                raise ValidationError("Bid already awarded")
            load_id = bid.get("load_id")
            bid["bid_status"] = "awarded"
            bid["awarded_at"] = current_timestamp()
            bid["updated_at"] = current_timestamp()
            rejected_count = 0
            for other in items:
                if other["id"] != bid_id and other.get("load_id") == load_id:
                    if other.get("bid_status") not in ("withdrawn", "rejected"):
                        other["bid_status"] = "rejected"
                        other["rejected_reason"] = "another_bid_awarded"
                        other["updated_at"] = current_timestamp()
                        rejected_count += 1
        self._audit(
            "award_bid",
            bid_id,
            {
                "load_id": load_id,
                "rejected_others": rejected_count,
            },
        )
        return bid

    def submit_counter_offer(self, bid_id: str, counter_amount: float, reason: str = "") -> dict:
        """Submit a counter-offer to an existing bid."""
        if counter_amount <= 0:
            raise ValidationError("counter_amount must be positive")
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("counter_offer", bid_id) as items:
            bid = next((b for b in items if b["id"] == bid_id), None)
            if not bid:
                raise NotFoundError(f"Bid {bid_id} not found")
            original = float(bid.get("bid_amount", 0))
            bid["counter_offer"] = counter_amount
            bid["counter_reason"] = reason
            bid["bid_status"] = "countered"
            bid["counter_at"] = current_timestamp()
            change_pct = ((counter_amount - original) / original * 100) if original else 0
            bid["updated_at"] = current_timestamp()
        self._audit(
            "counter_offer",
            bid_id,
            {
                "original": original,
                "counter": counter_amount,
                "change_pct": round(change_pct, 1),
            },
        )
        return bid

    def get_market_rate(self, equipment_type: str, region: str = "") -> dict:
        """Calculate market rate from recent awarded bids."""
        if len(equipment_type) > 100:
            raise ValidationError("equipment_type too long (max 100)")
        items = self.list_unbound()
        awarded = [b for b in items if b.get("bid_status") == "awarded" and b.get("equipment_type") == equipment_type]
        if region:
            awarded = [b for b in awarded if b.get("region") == region]
        if not awarded:
            return {"equipment_type": equipment_type, "sample_size": 0, "rates": {}}
        amounts = [float(b.get("bid_amount", 0)) for b in awarded]
        amounts.sort()
        avg = sum(amounts) / len(amounts)
        median = amounts[len(amounts) // 2]
        p25 = amounts[len(amounts) // 4] if len(amounts) >= 4 else amounts[0]
        p75 = amounts[3 * len(amounts) // 4] if len(amounts) >= 4 else amounts[-1]
        return {
            "equipment_type": equipment_type,
            "region": region or "all",
            "sample_size": len(amounts),
            "rates": {
                "average": round(avg, 2),
                "median": round(median, 2),
                "p25": round(p25, 2),
                "p75": round(p75, 2),
                "min": round(amounts[0], 2),
                "max": round(amounts[-1], 2),
            },
        }

    def withdraw_bid(self, bid_id: str, reason: str) -> dict:
        """Withdraw a bid before it is awarded."""
        if len(reason) > 500:
            raise ValidationError("reason too long (max 500)")
        from .utils import current_timestamp

        with self._guarded_write("withdraw_bid", bid_id) as items:
            bid = next((b for b in items if b["id"] == bid_id), None)
            if not bid:
                raise NotFoundError(f"Bid {bid_id} not found")
            if bid.get("bid_status") == "awarded":
                raise ValidationError("Cannot withdraw an awarded bid")
            bid["bid_status"] = "withdrawn"
            bid["withdrawal_reason"] = reason
            bid["withdrawn_at"] = current_timestamp()
            bid["updated_at"] = current_timestamp()
        self._audit("withdraw_bid", bid_id, {"reason": reason})
        return bid
