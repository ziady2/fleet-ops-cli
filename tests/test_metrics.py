from fleet_ops.metrics import MetricsCollector


class TestMetricsCollector:
    def test_increment(self):
        m = MetricsCollector()
        m.increment("requests")
        assert m.get_counter("requests") == 1
        m.increment("requests", 5)
        assert m.get_counter("requests") == 6

    def test_counter_default(self):
        m = MetricsCollector()
        assert m.get_counter("nonexistent") == 0

    def test_record_time(self):
        m = MetricsCollector()
        m.record_time("query", 0.5)
        m.record_time("query", 1.5)
        stats = m.get_timer_stats("query")
        assert stats["count"] == 2
        assert stats["min"] == 0.5
        assert stats["max"] == 1.5
        assert stats["avg"] == 1.0

    def test_timer_stats_empty(self):
        m = MetricsCollector()
        stats = m.get_timer_stats("empty")
        assert stats["count"] == 0

    def test_gauge(self):
        m = MetricsCollector()
        m.set_gauge("cpu", 75.5)
        assert m.get_gauge("cpu") == 75.5
        assert m.get_gauge("missing") == 0.0

    def test_start_stop_timer(self):
        m = MetricsCollector()
        start = m.start_timer()
        elapsed = m.stop_timer("op", start)
        assert elapsed >= 0
        stats = m.get_timer_stats("op")
        assert stats["count"] == 1

    def test_snapshot(self):
        m = MetricsCollector()
        m.increment("req")
        m.record_time("dur", 0.1)
        m.set_gauge("mem", 42.0)
        snap = m.snapshot()
        assert snap["counters"]["req"] == 1
        assert snap["timers"]["dur"]["count"] == 1
        assert snap["gauges"]["mem"] == 42.0

    def test_reset(self):
        m = MetricsCollector()
        m.increment("req")
        m.set_gauge("mem", 10.0)
        m.record_time("dur", 0.1)
        m.reset()
        assert m.get_counter("req") == 0
        assert m.get_gauge("mem") == 0.0
        assert m.get_timer_stats("dur")["count"] == 0
