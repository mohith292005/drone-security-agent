# Testing & QA Documentation

## Test Strategy

The prototype is validated using **30 automated `pytest` tests** covering schema validation, scenario generation, SQLite/FTS5 indexing, temporal context tracking, alert rule accuracy, LangChain tool execution, and CLI commands.

| Test File | Coverage |
| :--- | :--- |
| `tests/test_models.py` | Valid `Frame`/`Telemetry` construction; `ValidationError` on out-of-range battery (`-5`, `105`) and missing `zone`. |
| `tests/test_simulator.py` | 24h `daily` scenario (22 frames, repeat F150, 00:01 loitering), `emergency` scenario, invalid scenario handling, `generate_benchmark_frames(N)`. |
| `tests/test_indexer.py` | FTS5 `query_by_object`, `query_by_time` range filtering, `list_objects`, empty-query safety. |
| `tests/test_context.py` | `recurrence_count`, `zone_frame_count`, `dwell_time` across single and multi-visit stays. |
| `tests/test_alerts.py` | `night_loitering` (>2 night frames, no alert at 12:00 noon), `repeat_vehicle` (consecutive vs. leave-and-return), `perimeter_breach`, `low_battery` (episode dedupe, recovery re-fire, `<10%` escalation), concise alert messages. |
| `tests/test_agent.py` | `summarize_patrol` (1 sentence), `recommend_actions`, Q&A (`show all truck events`, `what objects...`, `how many times...`), LangChain `@tool` invocation, empty-DB & unseen-object queries. |
| `tests/test_cli.py` | `demo --scenario daily|emergency`, `query`, and `benchmark`. |

## Running Tests

```powershell
pytest -q
# 30 passed
```

## Benchmark Results

Executed via `python -m drone_agent.cli benchmark --frames 1000`:
- **Throughput:** ~2,000 frames/sec (1,000 frames processed in ~0.50s)
- **FTS5 Query Latency:** ~9.2 ms for `query_by_object("F150")` (200 matching frames)
