# System Architecture & Design

## High-Level Architecture

```mermaid
flowchart LR
    Sim["Simulator / Drone Feed<br/>(Frame + Telemetry + Detections)"] --> Agent["SecurityAgent"]

    subgraph Core["SecurityAgent Core"]
        Agent --> Indexer["FrameIndexer<br/>(SQLite + FTS5)"]
        Agent --> Context["ContextManager<br/>(Visits, Recurrence, Dwell)"]
        Agent --> Alerts["AlertEngine<br/>(Rules + Episode Dedupe)"]
        Context --> Alerts
    end

    Indexer --> QA["Natural-Language Q&A<br/>& 1-Sentence Summary"]
    Alerts --> Recs["Actionable<br/>Recommendations"]
    Agent --> Tools["LangChain @tool<br/>Wrappers"]
    Agent --> CLI["CLI<br/>(demo | query | benchmark)"]
```

## Frame Processing Pipeline

```mermaid
flowchart TD
    F["Incoming Frame<br/>(frame_id, telemetry, caption, detections)"] --> V{"Pydantic Validation<br/>(0 <= battery <= 100, zone)"}
    V -- Invalid --> Err["Raise ValidationError"]
    V -- Valid --> DB["FrameIndexer.add_frame()<br/>Insert into frames + frames_fts"]
    DB --> Ctx["ContextManager.update()<br/>Update timeline & object history"]
    Ctx --> Rules["AlertEngine.evaluate()<br/>night_loitering | repeat_vehicle<br/>perimeter_breach | low_battery"]
    Rules --> Episode{"Active Episode or<br/>Cooldown / Escalation?"}
    Episode -- Suppress --> Out["Log Frame Only"]
    Episode -- Fire --> Emit["Emit Alert with frame_ids<br/>+ Recommendation"]
```

## Key Architectural Choices

1. **Separated Storage, Context, and Rules:** `FrameIndexer` handles persistence and search, `ContextManager` maintains temporal object state, and `AlertEngine` evaluates pure rule functions with per-episode state.
2. **FTS5 Full-Text Indexing:** Every frame's `zone`, `caption`, and flattened `detections` are indexed into `frames_fts`, enabling sub-10 ms object queries without an external vector database.
3. **Visit vs. Recurrence Separation:** `ContextManager.visit_count()` tracks frame-timeline absences so a parked vehicle appearing across consecutive frames is counted as 1 visit, whereas leaving and returning counts as 2 visits.
