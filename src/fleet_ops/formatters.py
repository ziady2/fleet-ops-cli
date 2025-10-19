"""Output formatters for fleet operations data."""


def format_vehicle(vehicle: dict) -> str:
    """Format a vehicle record for display."""
    plate = vehicle.get("plate_number", "N/A")
    make = vehicle.get("make", "")
    model = vehicle.get("model", "")
    v_type = vehicle.get("vehicle_type", "")
    return f"[{plate}] {make} {model} ({v_type})"


def format_driver(driver: dict) -> str:
    """Format a driver record for display."""
    name = driver.get("name", "N/A")
    license_no = driver.get("license_number", "")
    status = driver.get("driver_status", "unknown")
    return f"{name} (License: {license_no}) - {status}"


def format_route(route: dict) -> str:
    """Format a route record for display."""
    origin = route.get("origin", "N/A")
    destination = route.get("destination", "N/A")
    distance = route.get("distance_km", 0)
    return f"{origin} -> {destination} ({distance} km)"


def format_delivery(delivery: dict) -> str:
    """Format a delivery record for display."""
    tracking = delivery.get("tracking_number", "N/A")
    status = delivery.get("delivery_status", "unknown")
    recipient = delivery.get("recipient", "N/A")
    return f"[{tracking}] {recipient} - {status}"


def format_table(
    items: list[dict], columns: list[str], widths: list[int] | None = None
) -> str:
    """Format a list of dicts as a text table."""
    if not items:
        return "No records found."
    if widths is None:
        widths = [max(len(c), 10) for c in columns]
    header = " | ".join(c.ljust(w) for c, w in zip(columns, widths))
    separator = "-+-".join("-" * w for w in widths)
    rows = []
    for item in items:
        row = " | ".join(
            str(item.get(c, "")).ljust(w) for c, w in zip(columns, widths)
        )
        rows.append(row)
    return "\n".join([header, separator] + rows)


def format_summary(title: str, data: dict) -> str:
    """Format a summary section with key-value pairs."""
    lines = [f"=== {title} ==="]
    for key, value in data.items():
        lines.append(f"  {key}: {value}")
    return "\n".join(lines)


def format_timestamp(ts: str) -> str:
    """Format an ISO timestamp for human-readable display."""
    if not ts:
        return "N/A"
    return ts.replace("T", " ").split("+")[0].split(".")[0]

