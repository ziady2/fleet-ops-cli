"""Fleet auction management and vehicle remarketing."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetAuctionManagementManager(BaseManager):
    """Fleet vehicle auction and disposition management."""

    COLLECTION_NAME = "fleet_auction_management"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"vehicle_id", "auction_house", "listing_date"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("vehicle_id", "")) > 100:
            raise ValidationError("vehicle_id too long (max 100)")
        if len(data.get("auction_house", "")) > 200:
            raise ValidationError("auction_house too long (max 200)")
        if len(data.get("listing_date", "")) > 20:
            raise ValidationError("listing_date too long (max 20)")

    def _allowed_fields(self) -> set:
        return {
            "auction_date",
            "auction_fees",
            "auction_house",
            "book_value",
            "buyer_id",
            "condition_grade",
            "disposition_channel",
            "final_bid",
            "listing_date",
            "listing_status",
            "mileage",
            "minimum_bid",
            "notes",
            "reserve_price",
            "sale_price",
            "tags",
            "vehicle_id",
        }

    def auction_overview(self) -> dict:
        """Overview of fleet auction activity."""
        items = self.list_unbound()
        by_status: dict[str, int] = {}
        total_sale = 0.0
        total_book = 0.0
        total_fees = 0.0
        for item in items:
            listing_status = item.get("listing_status", "pending")
            sale = float(item.get("sale_price", 0))
            book = float(item.get("book_value", 0))
            fees = float(item.get("auction_fees", 0))
            by_status[listing_status] = by_status.get(listing_status, 0) + 1
            total_sale += sale
            total_book += book
            total_fees += fees
        return {
            "total_listings": len(items),
            "total_sales_revenue": round(total_sale, 2),
            "total_book_value": round(total_book, 2),
            "total_fees": round(total_fees, 2),
            "by_status": by_status,
        }

    def recovery_analysis(self) -> dict:
        """Analyze sale price recovery vs book value."""
        items = self.list_unbound()
        recoveries: list[dict] = []
        for item in items:
            sale = float(item.get("sale_price", 0))
            book = float(item.get("book_value", 0))
            if sale > 0 and book > 0:
                recovery_pct = round(sale / book * 100, 1)
                recoveries.append(
                    {
                        "vehicle_id": item.get("vehicle_id", ""),
                        "book_value": round(book, 2),
                        "sale_price": round(sale, 2),
                        "recovery_pct": recovery_pct,
                    }
                )
        recoveries.sort(key=lambda x: x["recovery_pct"])
        avg_recovery = round(sum(r["recovery_pct"] for r in recoveries) / len(recoveries), 1) if recoveries else 0.0
        return {
            "avg_recovery_pct": avg_recovery,
            "lowest_recovery": recoveries[:5],
            "highest_recovery": recoveries[-5:] if len(recoveries) >= 5 else recoveries,
        }

    def auction_house_performance(self) -> dict:
        """Compare auction house performance."""
        items = self.list_unbound()
        by_house: dict[str, dict] = {}
        for item in items:
            house = item.get("auction_house", "unknown")
            sale = float(item.get("sale_price", 0))
            fees = float(item.get("auction_fees", 0))
            if house not in by_house:
                by_house[house] = {"count": 0, "revenue": 0.0, "fees": 0.0}
            by_house[house]["count"] += 1
            by_house[house]["revenue"] += sale
            by_house[house]["fees"] += fees
        result: list[dict] = []
        for house, data in by_house.items():
            net = data["revenue"] - data["fees"]
            result.append(
                {
                    "auction_house": house,
                    "vehicles": data["count"],
                    "total_revenue": round(data["revenue"], 2),
                    "total_fees": round(data["fees"], 2),
                    "net_proceeds": round(net, 2),
                }
            )
        result.sort(key=lambda x: x["net_proceeds"], reverse=True)
        return {"auction_houses": result}

    def condition_analysis(self) -> dict:
        """Analyze vehicle condition grades at auction."""
        items = self.list_unbound()
        by_grade: dict[str, dict] = {}
        for item in items:
            grade = item.get("condition_grade", "ungraded")
            sale = float(item.get("sale_price", 0))
            if grade not in by_grade:
                by_grade[grade] = {"count": 0, "avg_sale": []}
            by_grade[grade]["count"] += 1
            if sale > 0:
                by_grade[grade]["avg_sale"].append(sale)
        result: list[dict] = []
        for grade, data in by_grade.items():
            avg = round(sum(data["avg_sale"]) / len(data["avg_sale"]), 2) if data["avg_sale"] else 0.0
            result.append(
                {
                    "condition_grade": grade,
                    "count": data["count"],
                    "avg_sale_price": avg,
                }
            )
        return {"by_condition_grade": result}

    def record_sale(self, listing_id: str, sale_price: float, buyer_id: str) -> dict:
        """Record a completed auction sale."""
        if sale_price < 0:
            raise ValidationError("Sale price cannot be negative")
        if len(buyer_id) > 100:
            raise ValidationError("buyer_id too long (max 100)")
        with self._guarded_write("record_sale", listing_id) as items:
            item = next((i for i in items if i["id"] == listing_id), None)
            if not item:
                raise NotFoundError(f"Listing {listing_id} not found")
            item["sale_price"] = sale_price
            item["buyer_id"] = buyer_id
            item["listing_status"] = "sold"
            item["updated_at"] = current_timestamp()
        self._audit("record_sale", listing_id, {"sale_price": sale_price, "buyer_id": buyer_id})
        return item
