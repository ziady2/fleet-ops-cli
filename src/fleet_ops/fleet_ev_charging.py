"""Fleet electric vehicle charging management."""

from .base_manager import BaseManager
from .exceptions import NotFoundError, ValidationError
from .utils import current_timestamp
from .validators import sanitize_text


class FleetEvChargingManager(BaseManager):
    """Fleet EV charging station and session management."""

    COLLECTION_NAME = "fleet_ev_charging"

    def _validate_data(self, data: dict) -> None:
        for _key, _val in data.items():
            if isinstance(_val, str):
                data[_key] = sanitize_text(_val)
        required = {"station_id", "location", "connector_type"}
        missing = required - set(data.keys())
        if missing:
            raise ValidationError(f"Missing required fields: {missing}")
        if len(data.get("station_id", "")) > 100:
            raise ValidationError("station_id too long (max 100)")
        if len(data.get("location", "")) > 300:
            raise ValidationError("location too long (max 300)")
        if len(data.get("connector_type", "")) > 50:
            raise ValidationError("connector_type too long (max 50)")

    def _allowed_fields(self) -> set:
        return {
            "avg_session_kwh",
            "charge_rate_kw",
            "connector_type",
            "cost_per_kwh",
            "daily_sessions",
            "downtime_hours",
            "energy_delivered_kwh",
            "installation_cost",
            "last_maintenance_date",
            "location",
            "network_provider",
            "notes",
            "operational_status",
            "station_id",
            "tags",
            "total_sessions",
            "utilization_pct",
        }

    def station_overview(self) -> dict:
        """Overview of EV charging stations."""
        items = self.list_unbound()
        total_energy = 0.0
        total_sessions = 0
        by_connector: dict[str, dict] = {}
        operational = 0
        offline = 0
        for item in items:
            energy = float(item.get("energy_delivered_kwh", 0))
            sessions = int(item.get("total_sessions", 0))
            connector = item.get("connector_type", "unknown")
            op_status = item.get("operational_status", "online")
            total_energy += energy
            total_sessions += sessions
            if op_status == "online":
                operational += 1
            else:
                offline += 1
            if connector not in by_connector:
                by_connector[connector] = {"count": 0, "energy": 0.0}
            by_connector[connector]["count"] += 1
            by_connector[connector]["energy"] += energy
        result: list[dict] = []
        for connector, data in by_connector.items():
            result.append(
                {
                    "connector_type": connector,
                    "stations": data["count"],
                    "energy_kwh": round(data["energy"], 1),
                }
            )
        return {
            "total_stations": len(items),
            "operational": operational,
            "offline": offline,
            "total_energy_delivered_kwh": round(total_energy, 1),
            "total_sessions": total_sessions,
            "by_connector_type": result,
        }

    def utilization_analysis(self) -> dict:
        """Analyze charging station utilization."""
        items = self.list_unbound()
        utilizations: list[dict] = []
        for item in items:
            util = float(item.get("utilization_pct", 0))
            daily = int(item.get("daily_sessions", 0))
            utilizations.append(
                {
                    "station_id": item.get("station_id", ""),
                    "location": item.get("location", ""),
                    "utilization_pct": util,
                    "daily_sessions": daily,
                }
            )
        utilizations.sort(key=lambda x: x["utilization_pct"], reverse=True)
        avg_util = (
            round(sum(u["utilization_pct"] for u in utilizations) / len(utilizations), 1) if utilizations else 0.0
        )
        return {
            "avg_utilization_pct": avg_util,
            "highest_utilization": utilizations[:5],
            "lowest_utilization": utilizations[-5:] if len(utilizations) >= 5 else utilizations,
        }

    def cost_analysis(self) -> dict:
        """Analyze EV charging costs."""
        items = self.list_unbound()
        total_cost = 0.0
        total_install = 0.0
        by_network: dict[str, dict] = {}
        for item in items:
            rate = float(item.get("cost_per_kwh", 0))
            energy = float(item.get("energy_delivered_kwh", 0))
            install = float(item.get("installation_cost", 0))
            network = item.get("network_provider", "own")
            cost = rate * energy
            total_cost += cost
            total_install += install
            if network not in by_network:
                by_network[network] = {"cost": 0.0, "energy": 0.0}
            by_network[network]["cost"] += cost
            by_network[network]["energy"] += energy
        result: list[dict] = []
        for network, data in by_network.items():
            result.append(
                {
                    "network": network,
                    "total_cost": round(data["cost"], 2),
                    "energy_kwh": round(data["energy"], 1),
                    "avg_cost_per_kwh": (round(data["cost"] / data["energy"], 3) if data["energy"] > 0 else 0.0),
                }
            )
        return {
            "total_charging_cost": round(total_cost, 2),
            "total_installation_cost": round(total_install, 2),
            "by_network": result,
        }

    def downtime_report(self) -> dict:
        """Report on station downtime."""
        items = self.list_unbound()
        total_downtime = 0.0
        downtime_stations: list[dict] = []
        for item in items:
            dt = float(item.get("downtime_hours", 0))
            total_downtime += dt
            if dt > 0:
                downtime_stations.append(
                    {
                        "station_id": item.get("station_id", ""),
                        "downtime_hours": dt,
                        "last_maintenance": item.get("last_maintenance_date", ""),
                    }
                )
        downtime_stations.sort(key=lambda x: x["downtime_hours"], reverse=True)
        return {
            "total_downtime_hours": round(total_downtime, 1),
            "stations_with_downtime": len(downtime_stations),
            "worst_downtime": downtime_stations[:10],
        }

    def set_operational_status(self, station_id: str, op_status: str) -> dict:
        """Set a charging station's operational status."""
        valid = {"online", "offline", "maintenance", "decommissioned"}
        if op_status not in valid:
            raise ValidationError(f"Invalid status. Must be: {valid}")
        with self._guarded_write("set_operational_status", station_id) as items:
            item = next((i for i in items if i["id"] == station_id), None)
            if not item:
                raise NotFoundError(f"Station {station_id} not found")
            item["operational_status"] = op_status
            item["updated_at"] = current_timestamp()
        self._audit("set_operational_status", station_id, {"status": op_status})
        return item
