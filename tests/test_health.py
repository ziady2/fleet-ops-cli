from unittest.mock import MagicMock

from fleet_ops.health import HealthChecker


class TestHealthChecker:
    def test_check_storage_ok(self):
        storage = MagicMock()
        storage.load.return_value = []
        hc = HealthChecker(storage)
        result = hc._check_storage()
        assert result["status"] == "healthy"

    def test_check_storage_unhealthy(self):
        storage = MagicMock()
        storage.load.side_effect = Exception("disk error")
        hc = HealthChecker(storage)
        result = hc._check_storage()
        assert result["status"] == "unhealthy"
        assert "error" in result

    def test_check_collections_all_ok(self):
        storage = MagicMock()
        storage.load.return_value = []
        hc = HealthChecker(storage)
        results = hc._check_collections(["a", "b"])
        assert len(results) == 2
        assert all(r["status"] == "healthy" for r in results)

    def test_check_collections_one_bad(self):
        storage = MagicMock()
        storage.load.side_effect = [[], Exception("fail")]
        hc = HealthChecker(storage)
        results = hc._check_collections(["a", "b"])
        assert results[0]["status"] == "healthy"
        assert results[1]["status"] == "degraded"

    def test_check_overall_healthy(self):
        storage = MagicMock()
        storage.load.return_value = []
        hc = HealthChecker(storage)
        result = hc.check()
        assert result["status"] == "healthy"

    def test_check_with_collections(self):
        storage = MagicMock()
        storage.load.return_value = []
        hc = HealthChecker(storage)
        result = hc.check(collections=["vehicles", "drivers"])
        assert result["status"] == "healthy"
        assert len(result["collections"]) == 2

    def test_check_unhealthy(self):
        storage = MagicMock()
        storage.load.side_effect = Exception("down")
        hc = HealthChecker(storage)
        result = hc.check()
        assert result["status"] == "unhealthy"

    def test_check_degraded(self):
        storage = MagicMock()
        storage.load.side_effect = [
            [],
            [],
            Exception("partial"),
        ]
        hc = HealthChecker(storage)
        result = hc.check(collections=["a", "b"])
        assert result["status"] == "degraded"
