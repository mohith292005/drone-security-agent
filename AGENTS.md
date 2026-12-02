# Project Memory & Engineering Rules — Drone Security Analyst Agent

## Persistent Engineering Constraints
- **Python 3.11+**, type hints on all functions, concise docstrings, no external API keys required for core offline execution.
- **Keep `requirements.txt` and `pyproject.toml` in sync** whenever dependencies change.
- **Never commit** `.venv/`, `__pycache__/`, `*.db`, `*.mp4`, `.env`, or secrets.
- **Never commit a failing state:** always run `pytest -q` before committing.

## Key Architectural Decisions (Learned & Refined)
1. **Repeat Vehicle State Rule (`context.py`):** Count distinct visits (`visit_count`) via absent → present transitions rather than raw frame counts, preventing false positives on parked vehicles.
2. **Bounded Context Memory (`context.py`):** Retain frame timeline and per-object observations in `collections.deque(maxlen=max_history)` (default `1000`) so memory stays *O*(1) across 10k–50k+ frames.
3. **Per-Episode Alert Deduplication (`alerts.py`):** Fire each rule once per active episode with a 10-minute cooldown, resetting on condition clear and allowing `low_battery` escalation below `10%`.
4. **FTS5 Query Sanitization (`indexer.py`):** Tokenize and quote user search terms before `MATCH` so punctuation in natural-language questions never raises SQLite syntax errors.
5. **Narrative Summary & Conversational Q&A (`agent.py`):** Generate chronological 1-sentence summaries from actual patrol events and handle odd phrasings with polite fallbacks.
