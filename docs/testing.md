# Testing & QA Documentation

## Test Strategy

The prototype is validated using **36 automated `pytest` tests** across 8 test files covering schema validation, scenario generation, VLM fallback, SQLite/FTS5 indexing, temporal context tracking, alert rule accuracy, LangChain tool execution, CLI commands, and Streamlit dashboard helpers.

| Test File | Coverage |
| :--- | :--- |
| `tests/test_models.py` | Valid `Frame`/`Telemetry` construction; `ValidationError` on out-of-range battery (`-5`, `105`) and missing `zone`. |
| `tests/test_simulator.py` | 24h `daily` scenario (22 frames, repeat F150, 00:01 loitering), `emergency` scenario, invalid scenario handling, `generate_benchmark_frames(N)`. |
| `tests/test_vlm.py` | `VLMCaptioner` offline fallback captioning and `Frame` construction. |
| `tests/test_indexer.py` | FTS5 `query_by_object`, `query_by_time` range filtering, `list_objects`, empty-query safety. |
| `tests/test_context.py` | `recurrence_count`, `visit_count`, `zone_frame_count`, `dwell_time`, and bounded `max_history` retention. |
| `tests/test_alerts.py` | `night_loitering` (>2 night frames, no alert at 12:00 noon), `repeat_vehicle` (consecutive vs. leave-and-return), `perimeter_breach`, `low_battery` (episode dedupe, recovery re-fire, `<10%` escalation), concise alert messages. |
| `tests/test_agent.py` | Narrative `summarize_patrol` (1 sentence), `recommend_actions`, Q&A (`show all truck events`, `what objects...`, `how many times...`, odd phrasings & polite fallback), LangChain `@tool` invocation, empty-DB & unseen-object queries. |
| `tests/test_cli.py` | `demo --scenario daily|emergency`, `query` tables, interactive follow-up Q&A, and `benchmark`. |
| `tests/test_app.py` | Streamlit dashboard data helpers (`alerts_to_rows`, `frames_to_rows`, `objects_to_rows`, `run_benchmark_stats`). |

## Running Tests

```powershell
pytest -q
# 36 passed
```

## Benchmark Results

- **1,000 frames (`cli.py benchmark --frames 1000`):** ~2,000 frames/sec, ~9.2 ms FTS5 query latency.
- **10,000 frames (`scripts/benchmark.py --frames 10000`):** 38.184 s (261.9 frames/sec), 152.192 ms FTS5 query (`'F150'`, 2,000 matches), `1000 / 1000 max_history` bounded context.
