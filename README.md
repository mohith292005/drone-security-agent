# Drone Security Analyst Agent

**Live Deployed App:** https://drone-security-agent-mmposxhjoewwwj3dz2dwhv.streamlit.app/

A Python prototype for a **docked autonomous security drone analyst** that processes synchronized video frame descriptions and telemetry in real time, indexes every frame in SQLite + FTS5, tracks cross-frame object context, fires deduplicated security alerts, and answers natural-language patrol queries.

---

## Feature Specification

**Value to Property Owners:** Enhances residential and commercial property security through automated 24/7 drone patrol monitoring—turning raw frame-by-frame observations and telemetry into searchable event logs, real-time alerts, and actionable recommendations without constant human supervision.

**Key Requirements:**
1. **Real-Time Telemetry & Frame Processing:** Ingest synchronized `Telemetry` (timestamp, zone, altitude, speed, battery) and `Detection` records (`Frame` objects) across daily and emergency patrol scenarios.
2. **Cross-Frame Context & Rule-Based Alerting:** Track object recurrence, distinct visits, and zone dwell times to detect `night_loitering`, `repeat_vehicle`, `perimeter_breach`, and `low_battery` with per-episode deduplication.
3. **Frame-by-Frame Indexing & Q&A:** Store every frame in SQLite with an FTS5 full-text search index for sub-10 ms object/time queries, 1-sentence patrol summaries, and LangChain `@tool` integration.

---

## Project Structure

```text
drone-security-agent/
├── app.py              # Streamlit web dashboard (deployable to Streamlit Community Cloud)
├── src/drone_agent/
│   ├── models.py       # Pydantic v2 schemas: Telemetry, Detection, Frame, Alert, Severity
│   ├── simulator.py    # 24h daily (22 frames), emergency (7 frames), & benchmark generators
│   ├── vlm.py          # Optional VLMCaptioner (Hugging Face BLIP or offline fallback)
│   ├── indexer.py      # SQLite + FTS5 frame-by-frame indexer (object & time-range queries)
│   ├── context.py      # ContextManager: bounded history, visits, recurrence, zone dwell time
│   ├── alerts.py       # AlertEngine + rule functions with per-episode deduplication
│   ├── agent.py        # SecurityAgent: process_frame, summarize, recommend, Q&A, LangChain tools
│   └── cli.py          # argparse CLI: colored tables, interactive Q&A, demo, query, benchmark
├── scripts/
│   └── benchmark.py    # 10k-50k frame scalability benchmark (throughput, FTS5 latency, bounded context)
├── tests/              # 36 pytest unit & integration tests
├── docs/
│   ├── architecture.md # System architecture & data-flow Mermaid diagrams
│   ├── testing.md      # QA validation, edge cases, & benchmark documentation
│   ├── sample_output.txt # Sample CLI & 10k benchmark outputs
│   └── drone-security-agent-report.pdf # Final project report
├── .env.example        # Optional VLM/LLM environment variables
├── pyproject.toml
└── requirements.txt
```

---

## Setup & Installation

**Prerequisites:** Python 3.11+ (tested on Windows PowerShell).

```powershell
# 1. Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies and package in editable mode
pip install -r requirements.txt
pip install -e .
```

---

## Running the Web Dashboard, CLI & Tests

### Run Web Dashboard (Streamlit)
```powershell
streamlit run app.py
```
To deploy live: push this repo to GitHub, open [share.streamlit.io](https://share.streamlit.io), select your repo, branch `main`, and main file `app.py`.

### Run Scenarios (with Interactive Follow-Up Q&A)
```powershell
# Routine 24-hour daily patrol (22 frames) + follow-up> prompt
python -m drone_agent.cli demo --scenario daily

# Emergency patrol (night loitering, perimeter breach, low battery)
python -m drone_agent.cli demo --scenario emergency

# Skip interactive prompt (for scripts/automation)
python -m drone_agent.cli demo --scenario daily --no-interactive
```

### Query Indexed Frames
```powershell
python -m drone_agent.cli query "show all truck events" --scenario daily
python -m drone_agent.cli query "what objects were in the video?" --scenario daily
python -m drone_agent.cli query "how many times did the F150 enter?" --scenario daily
```

### Run Scalability Benchmarks
```powershell
# Quick 1,000-frame CLI benchmark
python -m drone_agent.cli benchmark --frames 1000

# 10k-50k frame scalability benchmark (throughput, FTS5 latency, bounded context)
python scripts/benchmark.py --frames 10000
```

### Run Test Suite
```powershell
pytest -q
```

---

## Design Decisions & Architecture

- **Pydantic v2 Schemas (`models.py`):** Enforces strict validation at ingestion (e.g., `0 <= battery_pct <= 100`, required `zone` and `timestamp`) so malformed telemetry fails fast.
- **SQLite + FTS5 (`indexer.py`):** Zero-infrastructure, ACID-compliant frame storage paired with an FTS5 virtual table (`frames_fts`) for fast full-text search across captions, zones, and detections (~9 ms query latency at 1,000 frames).
- **Bounded Visit-Based Context (`context.py`):** Uses `collections.deque(maxlen=max_history)` (default `1000`) to keep memory bounded over 10k–50k+ frames while distinguishing consecutive frames of a parked vehicle from a true departure-and-return (`visit_count`), eliminating false-positive `repeat_vehicle` alerts.
- **Optional VLM Captioning (`vlm.py`):** `VLMCaptioner` supports Hugging Face BLIP (`Salesforce/blip-image-captioning-base`) when installed and falls back cleanly to deterministic offline captioning.
- **Per-Episode Alert Deduplication (`alerts.py`):** `AlertEngine` tracks active rule episodes and cooldown windows (default 10 minutes) in instance state, allowing `low_battery` escalation below `10%` without flooding operators.
- **Local Deterministic Q&A + LangChain Tools (`agent.py`):** Exposes `summarize_patrol`, `answer_question`, and `query_by_object` as `langchain_core.tools.tool` objects without requiring external LLM API keys to run or test.

See [docs/architecture.md](docs/architecture.md) for diagrams, [docs/testing.md](docs/testing.md) for QA details, [docs/sample_output.txt](docs/sample_output.txt) for sample outputs, and [docs/drone-security-agent-report.pdf](docs/drone-security-agent-report.pdf) for the full report.

---

## AI Tools Used in Workflow

- **Perplexity:** Researched SQLite FTS5 vs. vector databases, BLIP vs. CLIP trade-offs, and Streamlit Cloud memory limits.
- **ChatGPT:** Created the initial high-level project overview and system flowchart.
- **Claude:** Planned the module breakdown (`models → simulator → indexer → context → alerts → agent`), drafted implementation prompts, and specified edge-case fixes (`visit_count` absent → present rule, per-episode deduplication with 10-minute cooldown, and `< 10%` battery escalation).
- **Antigravity IDE (Gemini):** Executed prompts module-by-module to build the code, `pytest` suite (36 tests), and Streamlit dashboard while I reviewed each module and test run.
