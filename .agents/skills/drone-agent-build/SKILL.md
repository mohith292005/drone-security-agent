---
name: drone-agent-build
description: >-
  Modular build workflow and initial prompts for developing and verifying the
  Drone Security Analyst Agent prototype.
---

# Drone Security Analyst Agent — Build Workflow & Prompts

## Pre-Prompt Architecture Breakdown (Planned with Claude & ChatGPT)
Before generating code, the problem was decomposed into strict layers:
1. `models.py` — Pydantic v2 data contracts (`Telemetry`, `Detection`, `Frame`, `Alert`, `Severity`)
2. `simulator.py` — 24h `daily`, `emergency`, and synthetic benchmark frame generators
3. `indexer.py` — SQLite + FTS5 frame-by-frame storage and search
4. `context.py` — Bounded cross-frame object history (`visit_count`, `dwell_time`)
5. `alerts.py` — Separate rule functions + per-episode deduplication
6. `agent.py` — `SecurityAgent` orchestrating indexer + context + alerts + LangChain `@tool`s
7. `cli.py` & `app.py` — Terminal CLI and Streamlit web dashboard

## Initial Build Prompt
```text
Project: Drone Security Analyst Agent prototype (Python 3.11, Windows, PowerShell).
Existing: src/drone_agent/models.py and tests/test_models.py. Keep these models.

GIT RULES:
- Work one module at a time. After each module: run pytest, and only if it passes, commit and push.
- One commit per module using conventional messages.
- Never commit .venv, __pycache__, *.db, *.mp4, .env, or secrets.

BUILD (in src/drone_agent/, with pytest tests in tests/ for each):
1. simulator.py: "daily" and "emergency" scenarios + N synthetic benchmark frames.
2. indexer.py: SQLite + FTS5 virtual table (add_frame, query_by_object, query_by_time, list_objects).
3. context.py: ContextManager tracking per-object recurrence and zone dwell time.
4. alerts.py: AlertEngine with night_loitering, repeat_vehicle, perimeter_breach, low_battery (<20%, critical).
5. agent.py: SecurityAgent with process_frame, summarize_patrol, answer_question, and LangChain @tool wrappers.
6. cli.py (argparse): demo, query, benchmark.
7. pyproject.toml so "pip install -e ." works.
```

## Verification Checklist (Per Module)
1. Run `pytest -q` and confirm all tests pass.
2. Run `git status` to verify no `.venv`, `*.db`, or `.env` files are staged.
3. Commit module + tests together with a conventional commit message.
