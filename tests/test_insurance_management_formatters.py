"""Tests for insurance management formatters."""

from fleet_ops.insurance_management_formatters import (
    format_policy,
    format_policy_compact,
    format_policy_diff,
    format_policy_summary,
    format_policy_table,
    format_status_badge,
    policy_to_csv,
    policy_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "coverage_type": "test", "policy_number": "val"}
        result = format_policy(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "coverage_type": "v", "policy_number": "v", "provider": "v", "vehicle_id": "v"}
        result = format_policy(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "coverage_type": "v0", "policy_number": "v1", "provider": "v2", "vehicle_id": "v3"}]
        result = format_policy_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_policy_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"coverage_type": "cat_a", "premium": 10},
            {"coverage_type": "cat_a", "premium": 20},
            {"coverage_type": "cat_b", "premium": 30},
        ]
        result = format_policy_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_policy_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "coverage_type": "val"}]
        result = policy_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = policy_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = policy_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = policy_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "coverage_type": "test", "policy_status": "active"}
        result = format_policy_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_policy_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_policy_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
