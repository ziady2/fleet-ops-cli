from fleet_ops.error_tracking import ErrorTracker


class TestErrorTracker:
    def test_track(self, tmp_storage):
        tracker = ErrorTracker(tmp_storage)
        try:
            raise ValueError("test error")
        except ValueError as e:
            entry = tracker.track(e, context="test")
        assert entry["error_type"] == "ValueError"
        assert entry["message"] == "ValueError"
        assert entry["context"] == "test"
        assert "traceback_summary" in entry
        assert isinstance(entry["traceback_summary"], list)
        assert len(entry["traceback_summary"]) > 0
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
        try:
            raise ValueError("bad input with sensitive data")
        except ValueError as e:
            tb = e.__traceback__
        redacted = tracker._redact_traceback(tb)
        assert isinstance(redacted, list)
        assert len(redacted) > 0
        for frame in redacted:
            assert "bad input" not in frame
            assert "sensitive data" not in frame
            assert " in " in frame

    def test_redact_traceback_none(self, tmp_storage):
        tracker = ErrorTracker(tmp_storage)
        assert tracker._redact_traceback(None) == []
