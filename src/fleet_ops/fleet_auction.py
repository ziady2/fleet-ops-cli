"""Domain manager for fleet auctions."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp, generate_id
from .validators import sanitize_text


class FleetAuctionManager(BaseManager):
    """Manager for fleet auctions operations."""

    COLLECTION_NAME = "fleet_auctions"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"starting_price", "vehicle_id", "auction_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(str(data.get("vehicle_id", ""))) > 50:
            raise ValidationError("vehicle_id too long (max 50)")
        if len(str(data.get("auction_type", ""))) > 30:
            raise ValidationError("auction_type too long (max 30)")
        if len(str(data.get("description", ""))) > 1000:
            raise ValidationError("description too long (max 1000)")
        if len(str(data.get("condition_grade", ""))) > 10:
            raise ValidationError("condition_grade too long (max 10)")
        if len(str(data.get("notes", ""))) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "description",
            "end_date",
            "auction_type",
            "reserve_price",
            "starting_price",
            "mileage",
            "notes",
            "condition_grade",
            "vehicle_id",
        }

    def place_bid(self, auction_id: str, bidder_id: str, amount: float) -> dict:
        """Place a bid on an auction. Must exceed current highest bid."""
        if amount <= 0:
            raise ValidationError("Bid amount must be positive")
        if len(bidder_id) > 50:
            raise ValidationError("bidder_id too long (max 50)")
        with self._guarded_write("place_bid", auction_id) as items:
            auction = next((a for a in items if a["id"] == auction_id), None)
            if not auction:
                raise NotFoundError(f"Auction {auction_id} not found")
            if auction.get("closed"):
                raise ValidationError("Auction is closed")
            current_high = auction.get("highest_bid", auction.get("starting_price", 0))
            min_increment = max(current_high * 0.01, 50.0)
            if amount < current_high + min_increment:
                raise ValidationError(f"Bid must be at least {round(current_high + min_increment, 2)}")
            bids = auction.get("bids", [])
            bid_entry = {
                "id": generate_id(),
                "bidder_id": bidder_id,
                "amount": round(amount, 2),
                "timestamp": current_timestamp(),
            }
            bids.append(bid_entry)
            auction["bids"] = bids
            auction["highest_bid"] = round(amount, 2)
            auction["highest_bidder"] = bidder_id
            auction["bid_count"] = len(bids)
            auction["updated_at"] = current_timestamp()
        self._audit("place_bid", auction_id, {"bidder": bidder_id, "amount": amount})
        return auction

    def close_auction(self, auction_id: str) -> dict:
        """Close an auction and determine the winner."""
        with self._guarded_write("close_auction", auction_id) as items:
            auction = next((a for a in items if a["id"] == auction_id), None)
            if not auction:
                raise NotFoundError(f"Auction {auction_id} not found")
            if auction.get("closed"):
                raise ValidationError("Auction already closed")
            auction["closed"] = True
            auction["closed_at"] = current_timestamp()
            reserve = auction.get("reserve_price", 0)
            highest = auction.get("highest_bid", 0)
            if highest >= reserve and auction.get("highest_bidder"):
                auction["sold"] = True
                auction["winning_bidder"] = auction["highest_bidder"]
                auction["sale_price"] = highest
            else:
                auction["sold"] = False
                auction["reserve_not_met"] = highest < reserve
            auction["updated_at"] = current_timestamp()
        self._audit("close_auction", auction_id, {"sold": auction.get("sold", False)})
        return auction

    def calculate_seller_proceeds(self, auction_id: str, commission_rate: float = 0.08) -> dict:
        """Calculate net proceeds after auction commission and fees."""
        if commission_rate < 0 or commission_rate > 0.5:
            raise ValidationError("Commission rate must be between 0 and 0.5")
        auctions = self.list_unbound()
        auction = next((a for a in auctions if a["id"] == auction_id), None)
        if not auction:
            raise NotFoundError(f"Auction {auction_id} not found")
        if not auction.get("sold"):
            return {"auction_id": auction_id, "status": "not_sold", "proceeds": 0.0}
        sale_price = auction.get("sale_price", 0.0)
        commission = sale_price * commission_rate
        listing_fee = 150.0
        title_transfer = 75.0
        total_fees = commission + listing_fee + title_transfer
        return {
            "auction_id": auction_id,
            "sale_price": round(sale_price, 2),
            "commission": round(commission, 2),
            "listing_fee": listing_fee,
            "title_transfer": title_transfer,
            "total_fees": round(total_fees, 2),
            "net_proceeds": round(sale_price - total_fees, 2),
        }

    def get_auction_analytics(self) -> dict:
        """Generate analytics across all auctions."""
        auctions = self.list_unbound()
        closed = [a for a in auctions if a.get("closed")]
        sold = [a for a in closed if a.get("sold")]
        total_revenue = sum(a.get("sale_price", 0) for a in sold)
        avg_bids = sum(a.get("bid_count", 0) for a in closed) / max(len(closed), 1)
        avg_sale = total_revenue / max(len(sold), 1)
        prices_vs_start = []
        for a in sold:
            start = a.get("starting_price", 1)
            if start > 0:
                prices_vs_start.append(a.get("sale_price", 0) / start)
        avg_markup = sum(prices_vs_start) / max(len(prices_vs_start), 1) if prices_vs_start else 0
        return {
            "total_auctions": len(auctions),
            "closed": len(closed),
            "sold": len(sold),
            "unsold": len(closed) - len(sold),
            "active": len(auctions) - len(closed),
            "sell_through_rate": round(len(sold) / max(len(closed), 1) * 100, 1),
            "total_revenue": round(total_revenue, 2),
            "avg_sale_price": round(avg_sale, 2),
            "avg_bids_per_auction": round(avg_bids, 1),
            "avg_price_to_start_ratio": round(avg_markup, 2),
        }
