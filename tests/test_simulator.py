import pytest

from drone_agent.models import Frame
from drone_agent.simulator import generate_benchmark_frames, generate_scenario


def test_daily_scenario_has_repeat_f150():
    frames = generate_scenario("daily")
    assert 20 <= len(frames) <= 30
    assert all(isinstance(f, Frame) for f in frames)

    f150_frames = [
        f for f in frames
        if any("F150" in d.description for d in f.detections)
    ]
    assert len(f150_frames) == 2
    assert f150_frames[0].telemetry.timestamp.hour == 12
    assert f150_frames[0].telemetry.zone == "garage"
    assert f150_frames[1].telemetry.timestamp.hour == 16
    assert f150_frames[1].telemetry.timestamp > f150_frames[0].telemetry.timestamp

    loitering = [
        f for f in frames
        if f.telemetry.zone == "main gate"
        and f.telemetry.timestamp.hour == 0
        and any(d.activity == "loitering" for d in f.detections)
    ]
    assert len(loitering) >= 3
    assert loitering[0].telemetry.timestamp.minute == 1


def test_emergency_scenario_events():
    frames = generate_scenario("emergency")
    assert len(frames) >= 6

    loitering = [
        f for f in frames
        if f.telemetry.zone == "main gate"
        and f.telemetry.timestamp.hour == 0
        and any(d.activity == "loitering" for d in f.detections)
    ]
    assert len(loitering) >= 3
    assert loitering[0].telemetry.timestamp.minute == 1

    breaches = [
        f for f in frames
        if any(d.activity == "breach" for d in f.detections)
    ]
    assert len(breaches) >= 1

    low_battery = [f for f in frames if f.telemetry.battery_pct < 20.0]
    assert len(low_battery) >= 1


def test_unknown_scenario_raises():
    with pytest.raises(ValueError):
        generate_scenario("unknown")


def test_generate_benchmark_frames():
    frames = generate_benchmark_frames(25)
    assert len(frames) == 25
    assert frames[0].frame_id == 1
    assert frames[-1].frame_id == 25
    assert all(isinstance(f, Frame) for f in frames)
