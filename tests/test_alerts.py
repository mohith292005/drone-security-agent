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
    low_bat = rule_low_battery(f1, ctx)
    assert low_bat is not None
    assert low_bat.severity == Severity.CRITICAL
    breach = rule_perimeter_breach(f1, ctx)
    assert breach is not None
    assert breach.severity == Severity.CRITICAL


def test_low_battery_dedupes_within_episode_and_refires_after_recovery():
    ctx = ContextManager()
    engine = AlertEngine()
    t0 = datetime(2026, 12, 2, 12, 0, 0)

    def make_frame(fid: int, mins: int, bat: float) -> Frame:
        return Frame(
            frame_id=fid,
            telemetry=Telemetry(
                timestamp=t0 + __import__("datetime").timedelta(minutes=mins),
                zone="garage",
                battery_pct=bat,
            ),
            caption="Patrol frame",
        )

    # Repeated low-battery frames (18%, 15%, 12%) -> 1 alert
    for fid, (mins, bat) in enumerate([(0, 18.0), (1, 15.0), (2, 12.0)], start=1):
        f = make_frame(fid, mins, bat)
        ctx.update(f)
        engine.evaluate(f, ctx)

    assert len([a for a in engine.alerts if a.rule == "low_battery"]) == 1

    # Recovery above 20%, then new drop -> second alert
    f_recover = make_frame(4, 3, 55.0)
    ctx.update(f_recover)
    engine.evaluate(f_recover, ctx)

    f_drop_again = make_frame(5, 4, 17.0)
    ctx.update(f_drop_again)
    engine.evaluate(f_drop_again, ctx)

    assert len([a for a in engine.alerts if a.rule == "low_battery"]) == 2


def test_low_battery_escalates_below_10_percent():
    from datetime import timedelta

    ctx = ContextManager()
    engine = AlertEngine()
    t0 = datetime(2026, 12, 2, 12, 0, 0)

    for fid, (mins, bat) in enumerate([(0, 18.0), (1, 9.0), (2, 7.0)], start=1):
        f = Frame(
            frame_id=fid,
            telemetry=Telemetry(timestamp=t0 + timedelta(minutes=mins), zone="garage", battery_pct=bat),
            caption="Patrol frame",
        )
        ctx.update(f)
        engine.evaluate(f, ctx)

    # First at 18%, escalated once at 9%, deduped at 7% -> 2 alerts
    assert len([a for a in engine.alerts if a.rule == "low_battery"]) == 2


def test_repeat_vehicle_consecutive_vs_return():
    from datetime import timedelta

    ctx = ContextManager()
    engine = AlertEngine()
    t0 = datetime(2026, 12, 2, 12, 0, 0)

    # Consecutive frames of same parked vehicle -> no repeat_vehicle alert
    f1 = Frame(
        frame_id=1,
        telemetry=Telemetry(timestamp=t0, zone="garage"),
        caption="Truck parked",
        detections=[Detection(label="truck", description="blue Ford F150", activity="parked")],
    )
    f2 = Frame(
        frame_id=2,
        telemetry=Telemetry(timestamp=t0 + timedelta(minutes=1), zone="garage"),
        caption="Truck still parked",
        detections=[Detection(label="truck", description="blue Ford F150", activity="parked")],
    )
    for f in (f1, f2):
        ctx.update(f)
        engine.evaluate(f, ctx)
    assert [a for a in engine.alerts if a.rule == "repeat_vehicle"] == []

    # Vehicle absent in frame 3, then returns in frame 4 -> repeat_vehicle fires
    f3 = Frame(
        frame_id=3,
        telemetry=Telemetry(timestamp=t0 + timedelta(minutes=5), zone="garage"),
        caption="Garage empty",
        detections=[],
    )
    f4 = Frame(
        frame_id=4,
        telemetry=Telemetry(timestamp=t0 + timedelta(minutes=10), zone="garage"),
        caption="Truck returned",
        detections=[Detection(label="truck", description="blue Ford F150", activity="entering")],
    )
    for f in (f3, f4):
        ctx.update(f)
        engine.evaluate(f, ctx)

    repeats = [a for a in engine.alerts if a.rule == "repeat_vehicle"]
    assert len(repeats) == 1
    assert repeats[0].frame_ids == [1, 2, 4]


def test_daily_scenario_f150_triggers_repeat_vehicle():
    ctx = ContextManager()
    engine = AlertEngine()
    for frame in generate_scenario("daily"):
        ctx.update(frame)
        engine.evaluate(frame, ctx)

    repeats = [a for a in engine.alerts if a.rule == "repeat_vehicle"]
    assert len(repeats) == 1
    assert "F150" in repeats[0].message


def test_alert_messages_are_concise_and_non_redundant():
    ctx = ContextManager()
    engine = AlertEngine()
    for frame in generate_scenario("emergency"):
        ctx.update(frame)
        engine.evaluate(frame, ctx)

    breaches = [a for a in engine.alerts if a.rule == "perimeter_breach"]
    assert len(breaches) == 1
    assert breaches[0].message == "Perimeter breach at north perimeter, 00:05."
    assert "battery" not in breaches[0].message.lower()

    for alert in engine.alerts:
        assert alert.message.endswith(".")
        assert ":" not in alert.message or alert.message.count(":") == 1  # only HH:MM timestamp


def test_no_night_loitering_at_noon():
    from datetime import timedelta

    ctx = ContextManager()
    engine = AlertEngine()
    noon = datetime(2026, 12, 2, 12, 0, 0)
    for i in range(4):
        f = Frame(
            frame_id=i + 1,
            telemetry=Telemetry(timestamp=noon + timedelta(minutes=i), zone="main gate"),
            caption="Person at main gate at noon",
            detections=[Detection(label="person", description="visitor", activity="loitering")],
        )
        ctx.update(f)
        engine.evaluate(f, ctx)

    assert [a for a in engine.alerts if a.rule == "night_loitering"] == []
