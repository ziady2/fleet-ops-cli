"""Tests for freight billing formatters."""

from fleet_ops.freight_billing_formatters import (
    format_invoice,
    format_invoice_compact,
    format_invoice_diff,
    format_invoice_summary,
    format_invoice_table,
    format_status_badge,
    invoice_to_csv,
    invoice_to_json_report,
)


class TestFormatSingle:
    def test_basic_format(self):
        item = {"id": "abc123", "amount": "test", "billing_date": "val"}
        result = format_invoice(item)
        assert "abc123" in result

    def test_verbose(self):
        item = {"id": "abc123", "amount": "v", "billing_date": "v", "customer_id": "v", "invoice_number": "v"}
        result = format_invoice(item, verbose=True)
        assert len(result) > 0


class TestTable:
    def test_basic_table(self):
        items = [{"id": "1", "amount": "v0", "billing_date": "v1", "customer_id": "v2", "invoice_number": "v3"}]
        result = format_invoice_table(items)
        assert "v0" in result

    def test_empty(self):
        result = format_invoice_table([])
        assert "No" in result


class TestSummary:
    def test_with_data(self):
        items = [
            {"payment_terms": "cat_a", "total_amount": 10},
            {"payment_terms": "cat_a", "total_amount": 20},
            {"payment_terms": "cat_b", "total_amount": 30},
        ]
        result = format_invoice_summary(items)
        assert "Total records: 3" in result

    def test_empty(self):
        result = format_invoice_summary([])
        assert "No data" in result


class TestCsv:
    def test_basic_csv(self):
        items = [{"id": "1", "amount": "val"}]
        result = invoice_to_csv(items)
        assert "val" in result

    def test_empty(self):
        result = invoice_to_csv([])
        assert result == ""


class TestJsonReport:
    def test_with_meta(self):
        items = [{"id": "1"}]
        result = invoice_to_json_report(items)
        assert "generated_at" in result

    def test_without_meta(self):
        result = invoice_to_json_report([{"id": "1"}], include_meta=False)
        assert "generated_at" not in result


class TestCompact:
    def test_compact_format(self):
        item = {"id": "abcd1234xyz", "amount": "test", "invoice_status": "active"}
        result = format_invoice_compact(item)
        assert "abcd1234" in result


class TestDiff:
    def test_with_changes(self):
        result = format_invoice_diff({"name": "old"}, {"name": "new"})
        assert "Changes" in result

    def test_no_changes(self):
        item = {"name": "same"}
        result = format_invoice_diff(item, item)
        assert "No changes" in result


class TestStatusBadge:
    def test_known_status(self):
        assert format_status_badge("active") == "[ACTIVE]"

    def test_unknown_status(self):
        result = format_status_badge("custom")
        assert "CUSTOM" in result
