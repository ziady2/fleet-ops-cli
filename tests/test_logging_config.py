import json
import logging

from fleet_ops.logging_config import JsonFormatter, setup_logging


class TestJsonFormatter:
    def test_format_basic(self):
        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="hello",
            args=(),
            exc_info=None,
        )
        output = formatter.format(record)
        data = json.loads(output)
        assert data["message"] == "hello"
        assert data["level"] == "INFO"
        assert "timestamp" in data

    def test_format_with_exception(self):
        formatter = JsonFormatter()
        try:
            raise ValueError("test error")
        except ValueError:
            import sys

            exc_info = sys.exc_info()
        record = logging.LogRecord(
            name="test",
            level=logging.ERROR,
            pathname="test.py",
            lineno=10,
            msg="failed",
            args=(),
            exc_info=exc_info,
        )
        output = formatter.format(record)
        data = json.loads(output)
        assert "error_type" in data
        assert data["error_type"] == "ValueError"


class TestSetupLogging:
    def test_default(self):
        logger = setup_logging()
        assert logger.name == "fleet_ops"
        assert logger.level == logging.INFO
        logger.handlers.clear()

    def test_debug_level(self):
        logger = setup_logging(level="DEBUG")
        assert logger.level == logging.DEBUG
        logger.handlers.clear()

    def test_invalid_level(self):
        logger = setup_logging(level="INVALID")
        assert logger.level == logging.INFO
        logger.handlers.clear()

    def test_with_file(self, tmp_path):
        log_file = str(tmp_path / "test.log")
        logger = setup_logging(log_file=log_file)
        assert any(isinstance(h, logging.FileHandler) for h in logger.handlers)
        logger.handlers.clear()
