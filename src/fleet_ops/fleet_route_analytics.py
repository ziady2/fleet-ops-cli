"""Fleet route analytics and optimization insights."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetRouteAnalyticsManager(BaseManager):
    """Fleet route analytics and performance tracking."""

    COLLECTION_NAME = "fleet_route_analytics"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"route_id", "origin", "destination"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("route_id", "")) > 100:
            raise ValidationError("route_id too long (max 100)")
        if len(data.get("origin", "")) > 300:
            raise ValidationError("origin too long (max 300)")
        if len(data.get("destination", "")) > 300:
            raise ValidationError("destination too long (max 300)")

    def _allowed_fields(self) -> set:
        return {
            "actual_duration_hours",
            "avg_speed_kmh",
            "congestion_events",
            "destination",
            "distance_km",
            "driver_id",
            "estimated_duration_hours",
            "fuel_consumed_liters",
            "notes",
            "origin",
            "planned_stops",
            "road_type",
            "route_id",
            "route_score",
            "stop_count",
            "tags",
            "toll_cost",
            "traffic_delays_min",
            "vehicle_id",
            "weather_conditions",
        }

    def route_performance(self) -> dict:
        """Analyze route performance metrics."""
        items = self.list_unbound()
        total_distance = 0.0
        total_fuel = 0.0
        total_toll = 0.0
        on_time = 0
        delayed = 0
        for item in items:
            distance = float(item.get("distance_km", 0))
            fuel = float(item.get("fuel_consumed_liters", 0))
            toll = float(item.get("toll_cost", 0))
            estimated = float(item.get("estimated_duration_hours", 0))
            actual = float(item.get("actual_duration_hours", 0))
            total_distance += distance
            total_fuel += fuel
            total_toll += toll
            if actual <= estimated * 1.1:
                on_time += 1
            else:
                delayed += 1
        total = len(items)
        fuel_efficiency = round(total_distance / total_fuel, 2) if total_fuel > 0 else 0.0
        return {
            "total_routes": total,
            "total_distance_km": round(total_distance, 1),
            "total_fuel_liters": round(total_fuel, 1),
            "fuel_efficiency_km_per_l": fuel_efficiency,
            "total_toll_cost": round(total_toll, 2),
            "on_time_pct": (round(on_time / total * 100, 1) if total > 0 else 0.0),
            "delayed_count": delayed,
        }

    def congestion_analysis(self) -> dict:
        """Analyze traffic congestion patterns."""
        items = self.list_unbound()
        total_delays = 0.0
        congestion_routes: list[dict] = []
        by_road_type: dict[str, dict] = {}
        for item in items:
            delays = float(item.get("traffic_delays_min", 0))
            congestion = int(item.get("congestion_events", 0))
            road = item.get("road_type", "unknown")
            total_delays += delays
            if road not in by_road_type:
                by_road_type[road] = {
                    "routes": 0,
                    "total_delays": 0.0,
                    "congestion_events": 0,
                }
            by_road_type[road]["routes"] += 1
            by_road_type[road]["total_delays"] += delays
            by_road_type[road]["congestion_events"] += congestion
            if congestion > 0:
                congestion_routes.append(
                    {
                        "route_id": item.get("route_id", ""),
                        "origin": item.get("origin", ""),
                        "destination": item.get("destination", ""),
                        "delay_min": delays,
                        "congestion_events": congestion,
                    }
                )
        congestion_routes.sort(key=lambda x: x["delay_min"], reverse=True)
        road_summary: list[dict] = []
        for road, data in by_road_type.items():
            road_summary.append(
                {
                    "road_type": road,
                    "routes": data["routes"],
                    "avg_delay_min": round(data["total_delays"] / data["routes"], 1),
                }
            )
        return {
            "total_delay_minutes": round(total_delays, 1),
            "by_road_type": road_summary,
            "worst_congestion": congestion_routes[:10],
        }

    def stop_pattern_analysis(self) -> dict:
        """Analyze stop patterns across routes."""
        items = self.list_unbound()
        stop_counts: list[int] = []
        by_route: list[dict] = []
        for item in items:
            stops = int(item.get("stop_count", 0))
            planned = int(item.get("planned_stops", 0))
            stop_counts.append(stops)
            if stops != planned:
                by_route.append(
                    {
                        "route_id": item.get("route_id", ""),
                        "planned_stops": planned,
                        "actual_stops": stops,
                        "deviation": stops - planned,
                    }
                )
        avg_stops = round(sum(stop_counts) / len(stop_counts), 1) if stop_counts else 0.0
        return {
            "total_routes": len(items),
            "avg_stops_per_route": avg_stops,
            "routes_with_deviation": len(by_route),
            "deviations": by_route[:10],
        }

    def weather_impact(self) -> dict:
        """Analyze weather impact on route performance."""
        items = self.list_unbound()
        by_weather: dict[str, dict] = {}
        for item in items:
            weather = item.get("weather_conditions", "clear")
            duration = float(item.get("actual_duration_hours", 0))
            estimated = float(item.get("estimated_duration_hours", 0))
            score = float(item.get("route_score", 0))
            if weather not in by_weather:
                by_weather[weather] = {
                    "count": 0,
                    "total_duration": 0.0,
                    "total_estimated": 0.0,
                    "score_sum": 0.0,
                }
            by_weather[weather]["count"] += 1
            by_weather[weather]["total_duration"] += duration
            by_weather[weather]["total_estimated"] += estimated
            by_weather[weather]["score_sum"] += score
        result: list[dict] = []
        for weather, data in by_weather.items():
            count = data["count"]
            delay_pct = 0.0
            if data["total_estimated"] > 0:
                delay_pct = round(
                    (data["total_duration"] - data["total_estimated"]) / data["total_estimated"] * 100,
                    1,
                )
            result.append(
                {
                    "weather": weather,
                    "routes": count,
                    "avg_score": round(data["score_sum"] / count, 1),
                    "delay_pct": delay_pct,
                }
            )
        return {"by_weather": result}

    def update_route_score(self, route_id: str, score: float) -> dict:
        """Update a route performance score."""
        if score < 0 or score > 100:
            raise ValidationError("Score must be between 0 and 100")
        with self._guarded_write("update_route_score", route_id) as items:
            item = next((i for i in items if i["id"] == route_id), None)
            if not item:
                raise NotFoundError(f"Route {route_id} not found")
            item["route_score"] = score
            item["updated_at"] = current_timestamp()
        self._audit(
            "update_route_score",
            route_id,
            {"score": score},
        )
        return item
