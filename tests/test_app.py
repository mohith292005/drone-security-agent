from app import (
    alerts_to_rows,
    build_patrol_agent,
    frames_to_rows,
    objects_to_rows,
    run_benchmark_stats,
)


def test_dashboard_helpers_daily_and_emergency():
    with build_patrol_agent("daily") as daily_agent:
        alert_rows = alerts_to_rows(daily_agent)
        assert len(alert_rows) == 2
        assert {r["Rule"] for r in alert_rows} == {"repeat_vehicle", "night_loitering"}

        frame_rows = frames_to_rows(daily_agent.indexer.all_frames())
        assert len(frame_rows) == 22

        obj_rows = objects_to_rows(daily_agent)
        assert any(r["Object"] == "blue Ford F150" and r["Visits"] == 2 for r in obj_rows)

    with build_patrol_agent("emergency") as emerg_agent:
        emerg_alerts = alerts_to_rows(emerg_agent)
        assert any(r["Severity"] == "CRITICAL" for r in emerg_alerts)


def test_dashboard_benchmark_stats():
    stats = run_benchmark_stats(100)
    assert stats["frames"] == 100
    assert stats["fps"] > 0
    assert stats["query_ms"] >= 0
    assert stats["context_retained"] == 100
