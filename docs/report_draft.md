# Drone Security Analyst Agent — Project Report

## 1. Approach & Problem Overview
This prototype implements an autonomous **Drone Security Analyst Agent** for a docked property-monitoring drone. Rather than treating each video frame in isolation, the system combines synchronized telemetry and object detections into a stateful pipeline:
1. **Simulate / Ingest** structured `Frame` objects (`simulator.py`, `models.py`).
2. **Index** every frame in SQLite + FTS5 for fast object and time-range retrieval (`indexer.py`).
3. **Track Context** across frames—visits, recurrence, and zone dwell times (`context.py`).
4. **Evaluate Rules** with per-episode deduplication and escalation (`alerts.py`).
5. **Summarize, Recommend & Answer Questions** via `SecurityAgent` and LangChain tools (`agent.py`, `cli.py`).

## 2. Assumptions
- **Simulated VLM Captions:** Because real-time GPU VLM inference (CLIP/BLIP) is outside the offline prototype scope, `simulator.py` generates realistic structured `Detection` labels/descriptions and text captions alongside drone `Telemetry`.
- **Fixed Property Zones:** Patrols cover named zones (`main gate`, `garage`, `driveway`, `north perimeter`, `east perimeter`, `courtyard`).
- **Deterministic Local Execution:** Q&A and summarization run deterministically without external API keys so the prototype is reproducible and testable offline.

## 3. Tool & Architecture Justification
- **Pydantic v2 (`models.py`):** Guarantees strict validation of telemetry bounds (e.g. `battery_pct` in `[0, 100]`) and clean JSON serialization.
- **SQLite + FTS5 (`indexer.py`):** Provides zero-config persistence and full-text search across captions, zones, and detections (~9 ms query latency over 1,000 frames).
- **LangChain Core (`langchain_core.tools.tool`):** Wraps `summarize_patrol`, `answer_question`, and `query_by_object` as standard tools, making it trivial to attach an LLM planner (e.g., OpenAI/Gemini/Anthropic) later.
- **CLIP vs. BLIP (for production VLM):** For a production upgrade, **BLIP-2 / Florence-2** is preferable for generating rich captions (`"blue Ford F150 parked at garage"`), while **CLIP** embeddings can complement FTS5 for semantic similarity search.

## 4. Example Outputs
- **Daily Scenario (`demo --scenario daily`):** 22 frames across 24h; detects repeat `blue Ford F150` visits (`12:00` and `16:30`) and `night_loitering` (`00:01–00:03`), while remaining quiet during midday.
- **Emergency Scenario (`demo --scenario emergency`):** 7 frames; triggers `night_loitering` (WARNING), `perimeter_breach` (CRITICAL), and `low_battery` (CRITICAL), paired with actionable recommendations.
- **Bonus Features Implemented:**
  - **1-Sentence Video/Patrol Summary:** `Patrol processed 22 frames, observed 3 distinct objects, and triggered 2 alerts (0 critical).`
  - **Follow-Up Q&A:** Handles `"what objects were in the video?"`, `"show all truck events"`, and `"how many times did the F150 enter?"`.

## 5. Future Improvements (With More Time)
- Integrate **OpenCV** + **BLIP-2 / YOLO** to extract live frames and detections from `.mp4` drone feeds.
- Add **CLIP vector embeddings** alongside FTS5 for semantic queries (e.g. `"suspicious package"`).
- Connect `SecurityAgent.as_langchain_tools()` to a live chat LLM for multi-turn operator investigations.

## 6. How AI Tools Assisted Development
- **Antigravity / Gemini** expedited scaffolding the `src/` package, designing the SQLite FTS5 schema, diagnosing and fixing edge-case bugs (e.g., `repeat_vehicle` consecutive-frame false positives, per-episode alert deduplication), and writing the 30-test `pytest` suite.
