from fleet_ops.formatters import (
    format_delivery,
    format_driver,
    format_route,
    format_summary,
    format_table,
    format_timestamp,
    format_vehicle,
)


class TestFormatters:
    def test_format_vehicle(self):
        v = {
            "plate_number": "ABC-123",
            "make": "Ford",
            "model": "F-150",
            "vehicle_type": "truck",
        }
        result = format_vehicle(v)
        assert "[ABC-123]" in result
        assert "Ford" in result

    def test_format_vehicle_defaults(self):
        result = format_vehicle({})
        assert "N/A" in result

    def test_format_driver(self):
        d = {
            "name": "Alice",
            "license_number": "DL-999",
            "driver_status": "active",
        }
        result = format_driver(d)
        assert "Alice" in result
        assert "DL-999" in result

    def test_format_route(self):
        r = {
            "origin": "NYC",
            "destination": "BOS",
            "distance_km": 350,
        }
        result = format_route(r)
        assert "NYC" in result
        assert "350" in result

    def test_format_delivery(self):
        d = {
            "tracking_number": "TRK-001",
            "delivery_status": "delivered",
            "recipient": "Bob",
        }
        result = format_delivery(d)
        assert "TRK-001" in result
        assert "Bob" in result

    def test_format_table(self):
        items = [{"name": "a", "value": "1"}]
        result = format_table(items, ["name", "value"])
        assert "name" in result
        assert "a" in result
        assert "---" in result

    def test_format_table_empty(self):
        result = format_table([], ["name"])
        assert "No records" in result

    def test_format_table_custom_widths(self):
        items = [{"x": "hi"}]
        result = format_table(items, ["x"], widths=[20])
        assert "x" in result

    def test_format_summary(self):
        result = format_summary("Stats", {"count": 5, "avg": 2.5})
        assert "=== Stats ===" in result
        assert "count: 5" in result

    def test_format_timestamp(self):
        assert (
            format_timestamp("2025-01-15T10:30:00+00:00")
            == "2025-01-15 10:30:00"
        )
        assert format_timestamp("") == "N/A"

    def test_format_timestamp_with_ms(self):
        result = format_timestamp("2025-01-15T10:30:00.123456")
        assert result == "2025-01-15 10:30:00"
