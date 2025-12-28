from fleet_ops.error_tracking import ErrorTracker


class TestErrorTracker:
    def test_track(self, tmp_storage):
        tracker = ErrorTracker(tmp_storage)
        try:
            raise ValueError("test error")
        except ValueError as e:
            entry = tracker.track(e, context="test")
        assert entry["error_type"] == "ValueError"
        assert entry["context"] == "test"
        assert "redacted_traceback" in entry
        assert "<redacted>" in entry["redacted_traceback"]
        assert "id" in entry
        assert "timestamp" in entry

    def test_get_recent(self, tmp_storage):
        tracker = ErrorTracker(tmp_storage)
        for i in range(5):
            try:
                raise RuntimeError(f"err {i}")
            except RuntimeError as e:
                tracker.track(e)
        recent = tracker.get_recent(limit=3)
        assert len(recent) == 3

    def test_get_by_type(self, tmp_storage):
        tracker = ErrorTracker(tmp_storage)
        try:
            raise ValueError("v")
        except ValueError as e:
            tracker.track(e)
        try:
            raise TypeError("t")
        except TypeError as e:
            tracker.track(e)
        vals = tracker.get_by_type("ValueError")
        assert len(vals) == 1

    def test_clear(self, tmp_storage):
        tracker = ErrorTracker(tmp_storage)
        try:
            raise ValueError("v")
        except ValueError as e:
            tracker.track(e)
        count = tracker.clear()
        assert count == 1
        assert tracker.get_recent() == []

    def test_summary(self, tmp_storage):
        tracker = ErrorTracker(tmp_storage)
        try:
            raise ValueError("v")
        except ValueError as e:
            tracker.track(e)
        try:
            raise ValueError("v2")
        except ValueError as e:
            tracker.track(e)
        try:
            raise TypeError("t")
        except TypeError as e:
            tracker.track(e)
        s = tracker.summary()
        assert s["total"] == 3
        assert s["by_type"]["ValueError"] == 2
        assert s["by_type"]["TypeError"] == 1

    def test_redact_traceback(self, tmp_storage):
        tracker = ErrorTracker(tmp_storage)
        tb = (
            "Traceback (most recent call last):\n"
            '  File "/app/main.py", line 10, in run\n'
            "    result = process(data)\n"
            "ValueError: bad input\n"
        )
        redacted = tracker._redact_traceback(tb)
        assert "bad input" not in redacted
        assert "<redacted>" in redacted
        assert "File" in redacted
