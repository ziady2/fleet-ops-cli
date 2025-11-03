"""Fleet weather-based route planning."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetWeatherRoutingManager(BaseManager):
    """Fleet weather-aware route planning and risk assessment."""

    COLLECTION_NAME = "fleet_weather_routing"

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
        if len(data.get("origin", "")) > 200:
            raise ValidationError("origin too long (max 200)")
        if len(data.get("destination", "")) > 200:
            raise ValidationError("destination too long (max 200)")

    def _allowed_fields(self) -> set:
        return {
            "alternate_route",
            "delay_estimate_hours",
            "destination",
            "distance_km",
            "notes",
            "origin",
            "precipitation_mm",
            "risk_level",
            "route_id",
            "tags",
            "temperature_c",
            "visibility_km",
            "weather_condition",
            "weather_date",
            "wind_speed_kmh",
        }

    def weather_risk_overview(self) -> dict:
        """Overview of weather risks on fleet routes."""
        items = self.list_unbound()
        by_condition: dict[str, int] = {}
        by_risk: dict[str, int] = {}
        total_delay = 0.0
        for item in items:
            condition = item.get("weather_condition", "clear")
            risk = item.get("risk_level", "low")
            delay = float(item.get("delay_estimate_hours", 0))
            by_condition[condition] = by_condition.get(condition, 0) + 1
            by_risk[risk] = by_risk.get(risk, 0) + 1
            total_delay += delay
        return {
            "total_routes_assessed": len(items),
            "total_estimated_delay_hours": round(total_delay, 1),
            "by_weather_condition": by_condition,
            "by_risk_level": by_risk,
        }

    def route_delay_analysis(self) -> dict:
        """Analyze weather-related delays by route."""
        items = self.list_unbound()
        route_delays: list[dict] = []
        for item in items:
            delay = float(item.get("delay_estimate_hours", 0))
            if delay > 0:
                route_delays.append(
                    {
                        "route_id": item.get("route_id", ""),
                        "origin": item.get("origin", ""),
                        "destination": item.get("destination", ""),
                        "delay_hours": delay,
                        "weather_condition": item.get("weather_condition", ""),
                    }
                )
        route_delays.sort(key=lambda x: x["delay_hours"], reverse=True)
        return {"delayed_routes": route_delays[:15]}

    def visibility_analysis(self) -> dict:
        """Analyze visibility conditions on routes."""
        items = self.list_unbound()
        low_visibility: list[dict] = []
        visibility_values: list[float] = []
        for item in items:
            vis = float(item.get("visibility_km", 0))
            if vis > 0:
                visibility_values.append(vis)
                if vis < 5:
                    low_visibility.append(
                        {
                            "route_id": item.get("route_id", ""),
                            "visibility_km": vis,
                            "weather_condition": item.get("weather_condition", ""),
                        }
                    )
        low_visibility.sort(key=lambda x: x["visibility_km"])
        return {
            "avg_visibility_km": (
                round(sum(visibility_values) / len(visibility_values), 1) if visibility_values else 0.0
            ),
            "low_visibility_routes": len(low_visibility),
            "worst_visibility": low_visibility[:10],
        }

    def wind_impact(self) -> dict:
        """Analyze wind impact on routes."""
        items = self.list_unbound()
        wind_speeds: list[float] = []
        high_wind: list[dict] = []
        for item in items:
            wind = float(item.get("wind_speed_kmh", 0))
            if wind > 0:
                wind_speeds.append(wind)
                if wind > 60:
                    high_wind.append(
                        {
                            "route_id": item.get("route_id", ""),
                            "wind_speed_kmh": wind,
                            "risk_level": item.get("risk_level", ""),
                        }
                    )
        high_wind.sort(key=lambda x: x["wind_speed_kmh"], reverse=True)
        return {
            "avg_wind_speed_kmh": (round(sum(wind_speeds) / len(wind_speeds), 1) if wind_speeds else 0.0),
            "high_wind_routes": len(high_wind),
            "worst_wind": high_wind[:10],
        }

    def update_risk_level(self, record_id: str, risk_level: str) -> dict:
        """Update route weather risk level."""
        valid_levels = {"low", "medium", "high", "extreme"}
        if risk_level not in valid_levels:
            raise ValidationError(f"Invalid risk level. Must be: {valid_levels}")
        with self._guarded_write("update_risk_level", record_id) as items:
            item = next((i for i in items if i["id"] == record_id), None)
            if not item:
                raise NotFoundError(f"Route {record_id} not found")
            item["risk_level"] = risk_level
            item["updated_at"] = current_timestamp()
        self._audit("update_risk_level", record_id, {"risk_level": risk_level})
        return item
