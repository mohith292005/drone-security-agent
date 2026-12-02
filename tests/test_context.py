from datetime import datetime, timedelta

from drone_agent.context import ContextManager
from drone_agent.models import Detection, Frame, Telemetry
from drone_agent.simulator import generate_scenario


def test_recurrence_count_daily_f150():
    ctx = ContextManager()
    for frame in generate_scenario("daily"):
        ctx.update(frame)

    assert ctx.recurrence_count("blue Ford F150") == 2
    assert ctx.recurrence_count("white delivery van") == 1
    assert ctx.recurrence_count("nonexistent") == 0


def test_dwell_time_in_zone():
    ctx = ContextManager()
    for frame in generate_scenario("emergency"):
        ctx.update(frame)

    # Person loitering at main gate at 00:01, 00:02, 00:03 -> 2 minutes
    dwell = ctx.dwell_time("person in dark hoodie", "main gate")
    assert dwell == timedelta(minutes=2)
    assert ctx.dwell_seconds("person in dark hoodie", "main gate") == 120.0
    assert ctx.zone_frame_count("person in dark hoodie", "main gate") == 3


def test_dwell_time_multiple_visits():
    ctx = ContextManager()
    t0 = datetime(2026, 12, 2, 10, 0, 0)
    frames = [
        Frame(
            frame_id=1,
            telemetry=Telemetry(timestamp=t0, zone="garage"),
            caption="Car in garage",
            detections=[Detection(label="car", description="red sedan")],
        ),
        Frame(
            frame_id=2,
            telemetry=Telemetry(timestamp=t0 + timedelta(minutes=5), zone="garage"),
            caption="Car still in garage",
            detections=[Detection(label="car", description="red sedan")],
        ),
        Frame(
            frame_id=3,
            telemetry=Telemetry(timestamp=t0 + timedelta(minutes=10), zone="driveway"),
            caption="Car on driveway",
            detections=[Detection(label="car", description="red sedan")],
        ),
        Frame(
            frame_id=4,
            telemetry=Telemetry(timestamp=t0 + timedelta(minutes=20), zone="garage"),
            caption="Car back in garage",
            detections=[Detection(label="car", description="red sedan")],
        ),
        Frame(
            frame_id=5,
            telemetry=Telemetry(timestamp=t0 + timedelta(minutes=23), zone="garage"),
            caption="Car parked in garage",
            detections=[Detection(label="car", description="red sedan")],
        ),
    ]
    for f in frames:
        ctx.update(f)

    # 5 min first stay + 3 min second stay = 8 min
    assert ctx.dwell_time("red sedan", "garage") == timedelta(minutes=8)
    assert ctx.recurrence_count("red sedan") == 5


def test_context_stays_bounded_by_max_history():
    ctx = ContextManager(max_history=5)
    t0 = datetime(2026, 12, 2, 10, 0, 0)
    for i in range(20):
        ctx.update(
            Frame(
                frame_id=i + 1,
                telemetry=Telemetry(timestamp=t0 + timedelta(seconds=i), zone="garage"),
                caption="Truck in garage",
                detections=[Detection(label="truck", description="blue Ford F150")],
            )
        )

    assert ctx.context_size() == 5
    assert len(ctx.get_history("blue Ford F150")) == 5
