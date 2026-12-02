from datetime import datetime

from drone_agent.indexer import FrameIndexer
from drone_agent.simulator import generate_scenario


def test_add_and_query_by_object():
    frames = generate_scenario("daily")
    with FrameIndexer(":memory:") as idx:
        idx.add_frames(frames)

        f150 = idx.query_by_object("F150")
        assert len(f150) == 2
        assert all(f.telemetry.zone == "garage" for f in f150)

        trucks = idx.query_by_object("truck")
        assert len(trucks) == 2

        vans = idx.query_by_object("delivery van")
        assert len(vans) == 1

        empty = idx.query_by_object("   ")
        assert empty == []


def test_query_by_time_range():
    frames = generate_scenario("daily")
    with FrameIndexer(":memory:") as idx:
        for frame in frames:
            idx.add_frame(frame)

        start = datetime(2026, 12, 2, 11, 30, 0)
        end = datetime(2026, 12, 2, 14, 0, 0)
        window = idx.query_by_time(start, end)
        assert [f.frame_id for f in window] == [6, 7, 8, 9]


def test_list_objects():
    frames = generate_scenario("daily")
    with FrameIndexer(":memory:") as idx:
        idx.add_frames(frames)
        objs = idx.list_objects()
        assert objs == ["blue Ford F150", "person in dark hoodie", "white delivery van"]
