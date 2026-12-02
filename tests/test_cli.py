from drone_agent.cli import main


def test_cli_demo_daily(capsys):
    rc = main(["demo", "--scenario", "daily"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Scenario: daily" in out
    assert "Patrol processed 22 frames" in out
    assert "repeat_vehicle" in out
    assert "night_loitering" in out


def test_cli_demo_emergency(capsys):
    rc = main(["demo", "--scenario", "emergency"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Scenario: emergency" in out
    assert "CRITICAL" in out
    assert "night_loitering" in out
    assert "Recommendations:" in out


def test_cli_query(capsys):
    rc = main(["query", "show all truck events", "--scenario", "daily"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Ford F150" in out


def test_cli_benchmark(capsys):
    rc = main(["benchmark", "--frames", "50"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "frames/sec" in out
    assert "Query latency" in out
