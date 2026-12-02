from datetime import datetime

from drone_agent.alerts import (
    AlertEngine,
    rule_low_battery,
    rule_night_loitering,
    rule_perimeter_breach,
    rule_repeat_vehicle,
)
from drone_agent.context import ContextManager
from drone_agent.models import Detection, Frame, Severity, Telemetry
from drone_agent.simulator import generate_scenario


def test_emergency_scenario_triggers_all_rules():
    ctx = ContextManager()
    engine = AlertEngine()

    for frame in generate_scenario("emergency"):
        ctx.update(frame)
        engine.evaluate(frame, ctx)

    rules_fired = {a.rule for a in engine.alerts}
    assert rules_fired == {
        "repeat_vehicle",
        "night_loitering",
        "perimeter_breach",
        "low_battery",
    }
    assert all(len(a.frame_ids) >= 1 for a in engine.alerts)

    low_bat = [a for a in engine.alerts if a.rule == "low_battery"]
    assert all(a.severity == Severity.CRITICAL for a in low_bat)


def test_night_loitering_requires_more_than_two_frames():
    ctx = ContextManager()
    frames = [
        Frame(
            frame_id=i,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 0, i, 0),
                zone="main gate",
            ),
            caption="Person at gate",
            detections=[Detection(label="person", description="visitor", activity="loitering")],
        )
        for i in (1, 2, 3)
    ]

    ctx.update(frames[0])
    assert rule_night_loitering(frames[0], ctx) is None

    ctx.update(frames[1])
    assert rule_night_loitering(frames[1], ctx) is None

    ctx.update(frames[2])
    alert = rule_night_loitering(frames[2], ctx)
    assert alert is not None
    assert alert.frame_ids == [1, 2, 3]


def test_daytime_person_does_not_trigger_night_loitering():
    ctx = ContextManager()
    for i in (1, 2, 3):
        f = Frame(
            frame_id=i,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 14, i, 0),
                zone="main gate",
            ),
            caption="Person at gate",
            detections=[Detection(label="person", description="worker")],
        )
        ctx.update(f)
        assert rule_night_loitering(f, ctx) is None


def test_repeat_vehicle_and_low_battery_and_breach_rules():
    ctx = ContextManager()
    f1 = Frame(
        frame_id=10,
        telemetry=Telemetry(
            timestamp=datetime(2026, 12, 2, 12, 0, 0),
            zone="garage",
            battery_pct=19.5,
        ),
        caption="Perimeter breach at garage",
        detections=[Detection(label="truck", description="blue Ford F150")],
    )
    ctx.update(f1)
    assert rule_repeat_vehicle(f1, ctx) is None
    assert rule_low_battery(f1, ctx).severity == Severity.CRITICAL
    assert rule_perimeter_breach(f1, ctx).severity == Severity.CRITICAL
