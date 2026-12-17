from so101_brain.object_tracker import ObjectTracker, Sample

XYZ = (0.1, -0.2, 0.3)


def test_latest_returns_none_when_no_sample_was_ever_stored():
    assert ObjectTracker().latest(now_s=10.0, max_age_s=1.0) is None


def test_latest_returns_none_when_stored_sample_is_older_than_max_age():
    tracker = ObjectTracker()
    tracker.update(XYZ, stamp_s=5.0)
    assert tracker.latest(now_s=7.5, max_age_s=2.0) is None


def test_latest_returns_sample_when_stored_sample_is_fresh():
    tracker = ObjectTracker()
    tracker.update(XYZ, stamp_s=5.0)
    assert tracker.latest(now_s=6.0, max_age_s=2.0) == Sample(xyz=XYZ, stamp_s=5.0)


def test_latest_keeps_only_the_most_recent_update():
    tracker = ObjectTracker()
    tracker.update((1.0, 1.0, 1.0), stamp_s=1.0)
    tracker.update(XYZ, stamp_s=2.0)
    assert tracker.latest(now_s=2.5, max_age_s=5.0) == Sample(xyz=XYZ, stamp_s=2.0)


def test_newer_than_returns_none_when_nothing_was_stored():
    assert ObjectTracker().newer_than(0.0) is None


def test_newer_than_returns_none_when_stored_sample_is_older():
    tracker = ObjectTracker()
    tracker.update(XYZ, stamp_s=3.0)
    assert tracker.newer_than(4.0) is None


def test_newer_than_returns_none_when_stored_sample_has_equal_stamp():
    tracker = ObjectTracker()
    tracker.update(XYZ, stamp_s=3.0)
    assert tracker.newer_than(3.0) is None


def test_newer_than_returns_sample_when_stored_sample_is_newer():
    tracker = ObjectTracker()
    tracker.update(XYZ, stamp_s=3.0)
    assert tracker.newer_than(2.0) == Sample(xyz=XYZ, stamp_s=3.0)
