"""Fleet domain module: FleetRouteDistanceMatrixManager."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRouteDistanceMatrixManager(BaseManager):
    """Manager for route distance matrix calculation using Haversine formula."""

    COLLECTION_NAME = "fleet_route_distance_matrix"

    EARTH_RADIUS_KM = 6371.0

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"origin_name", "origin_lat", "origin_lng", "dest_name", "dest_lat", "dest_lng"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("origin_name", "")) > 200:
            raise ValidationError("origin_name too long (max 200)")
        if len(data.get("dest_name", "")) > 200:
            raise ValidationError("dest_name too long (max 200)")
        for coord_field in ["origin_lat", "dest_lat"]:
            val = data.get(coord_field, 0)
            if not isinstance(val, (int, float)) or val < -90 or val > 90:
                raise ValidationError(f"{coord_field} must be between -90 and 90")
        for coord_field in ["origin_lng", "dest_lng"]:
            val = data.get(coord_field, 0)
            if not isinstance(val, (int, float)) or val < -180 or val > 180:
                raise ValidationError(f"{coord_field} must be between -180 and 180")
        if len(data.get("notes", "")) > 500:
            raise ValidationError("notes too long (max 500)")

    def _allowed_fields(self) -> set[str]:
        return {
            "origin_name",
            "origin_lat",
            "origin_lng",
            "dest_name",
            "dest_lat",
            "dest_lng",
            "road_distance_km",
            "avg_speed_kmh",
            "toll_cost",
            "fuel_cost_estimate",
            "notes",
            "tags",
        }

    def _haversine(self, lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """Calculate great-circle distance between two points using Haversine formula."""
        import math

        lat1_r = math.radians(lat1)
        lat2_r = math.radians(lat2)
        dlat = math.radians(lat2 - lat1)
        dlng = math.radians(lng2 - lng1)
        a = math.sin(dlat / 2) ** 2 + math.cos(lat1_r) * math.cos(lat2_r) * math.sin(dlng / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return self.EARTH_RADIUS_KM * c

    def calculate_distance(self, route_id: str) -> dict:
        """Calculate straight-line and estimated road distance for a route."""
        item = self.get(route_id)
        if not item:
            raise NotFoundError(f"Route {route_id} not found")
        olat = item.get("origin_lat", 0)
        olng = item.get("origin_lng", 0)
        dlat = item.get("dest_lat", 0)
        dlng = item.get("dest_lng", 0)
        for val in [olat, olng, dlat, dlng]:
            if not isinstance(val, (int, float)):
                return {"route_id": route_id, "error": "Invalid coordinates"}
        straight_line = self._haversine(olat, olng, dlat, dlng)
        road_distance = item.get("road_distance_km")
        if not isinstance(road_distance, (int, float)) or road_distance <= 0:
            road_distance = straight_line * 1.3
        circuity_factor = road_distance / straight_line if straight_line > 0 else 1.0
        avg_speed = item.get("avg_speed_kmh", 60)
        if not isinstance(avg_speed, (int, float)) or avg_speed <= 0:
            avg_speed = 60
        est_time_hrs = road_distance / avg_speed
        est_time_min = est_time_hrs * 60
        return {
            "route_id": route_id,
            "origin": item.get("origin_name", ""),
            "destination": item.get("dest_name", ""),
            "straight_line_km": round(straight_line, 2),
            "road_distance_km": round(road_distance, 2),
            "circuity_factor": round(circuity_factor, 3),
            "estimated_time_hours": round(est_time_hrs, 2),
            "estimated_time_minutes": round(est_time_min, 0),
            "avg_speed_kmh": avg_speed,
        }

    def build_distance_matrix(self) -> dict:
        """Build a full NxN distance matrix for all routes."""
        items = self.list_unbound()
        locations: dict[str, tuple[float, float]] = {}
        for item in items:
            oname = item.get("origin_name", "")
            dname = item.get("dest_name", "")
            olat = item.get("origin_lat", 0)
            olng = item.get("origin_lng", 0)
            dlat = item.get("dest_lat", 0)
            dlng = item.get("dest_lng", 0)
            if isinstance(olat, (int, float)) and isinstance(olng, (int, float)):
                locations[oname] = (olat, olng)
            if isinstance(dlat, (int, float)) and isinstance(dlng, (int, float)):
                locations[dname] = (dlat, dlng)
        loc_names = sorted(locations.keys())
        matrix: dict[str, dict[str, float]] = {}
        for a in loc_names:
            matrix[a] = {}
            for b in loc_names:
                if a == b:
                    matrix[a][b] = 0.0
                else:
                    dist = self._haversine(locations[a][0], locations[a][1], locations[b][0], locations[b][1])
                    matrix[a][b] = round(dist, 2)
        return {"locations": loc_names, "matrix": matrix}

    def get_routes_by_distance(self, min_km: float = 0, max_km: float = 99999) -> list[dict]:
        items = self.list_unbound()
        result = []
        for item in items:
            olat = item.get("origin_lat", 0)
            olng = item.get("origin_lng", 0)
            dlat = item.get("dest_lat", 0)
            dlng = item.get("dest_lng", 0)
            if not all(isinstance(v, (int, float)) for v in [olat, olng, dlat, dlng]):
                continue
            dist = self._haversine(olat, olng, dlat, dlng)
            if min_km <= dist <= max_km:
                result.append(item)
        return result

    def update_road_distance(self, route_id: str, road_distance_km: float) -> dict:
        if road_distance_km <= 0:
            raise ValidationError("Road distance must be positive")
        with self._guarded_write("update_road_distance", route_id) as items:
            item = next((i for i in items if i["id"] == route_id), None)
            if not item:
                raise NotFoundError(f"Route {route_id} not found")
            item["road_distance_km"] = road_distance_km
            item["updated_at"] = current_timestamp()
        self._audit("update_road_distance", route_id, {"road_distance_km": road_distance_km})
        return item
