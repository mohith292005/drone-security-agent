"""Streamlit dashboard for the Drone Security Analyst Agent."""

import sys
import time
from pathlib import Path
from typing import Any

import streamlit as st

_SRC_DIR = Path(__file__).resolve().parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from drone_agent.agent import SecurityAgent  # noqa: E402
from drone_agent.models import Severity  # noqa: E402
from drone_agent.simulator import generate_benchmark_frames, generate_scenario  # noqa: E402


def build_patrol_agent(scenario: str) -> SecurityAgent:
    """Create a SecurityAgent and process all frames for the selected scenario."""
    agent = SecurityAgent(":memory:")
    for frame in generate_scenario(scenario):
        agent.process_frame(frame)
    return agent


def alerts_to_rows(agent: SecurityAgent) -> list[dict[str, Any]]:
    """Convert triggered alerts into display-ready table rows."""
    return [
        {
            "Severity": a.severity.value.upper(),
            "Rule": a.rule,
            "Time": a.timestamp.strftime("%H:%M"),
            "Frames": ", ".join(str(fid) for fid in a.frame_ids),
            "Message": a.message,
        }
        for a in agent.alerts.alerts
    ]


def frames_to_rows(frames: list[Any]) -> list[dict[str, Any]]:
    """Convert Frame objects into display-ready table rows."""
    return [
        {
            "Frame": f.frame_id,
            "Time": f.telemetry.timestamp.strftime("%Y-%m-%d %H:%M"),
            "Zone": f.telemetry.zone,
            "Battery %": round(f.telemetry.battery_pct, 1),
            "Detections": ", ".join(
                f"{d.description} ({d.activity})" if d.activity else d.description
                for d in f.detections
            )
            or "—",
            "Caption": f.caption,
        }
        for f in frames
    ]


def objects_to_rows(agent: SecurityAgent) -> list[dict[str, Any]]:
    """Summarize tracked objects with frame counts and distinct visits."""
    rows: list[dict[str, Any]] = []
    for obj in agent.indexer.list_objects():
        rows.append(
            {
                "Object": obj,
                "Frames": agent.context.recurrence_count(obj),
                "Visits": agent.context.visit_count(obj),
            }
        )
    return rows


def run_benchmark_stats(num_frames: int) -> dict[str, Any]:
    """Run a synthetic frame benchmark and return throughput, query latency, and context metrics."""
    frames = generate_benchmark_frames(num_frames)
    with SecurityAgent(":memory:") as agent:
        t0 = time.perf_counter()
        for frame in frames:
            agent.process_frame(frame)
        elapsed_s = max(time.perf_counter() - t0, 1e-9)

        q0 = time.perf_counter()
        matches = agent.indexer.query_by_object("F150")
        query_ms = (time.perf_counter() - q0) * 1000.0

        retained = agent.context.context_size()
        max_hist = agent.context.max_history

    return {
        "frames": num_frames,
        "elapsed_s": round(elapsed_s, 3),
        "fps": round(num_frames / elapsed_s, 1),
        "matches": len(matches),
        "query_ms": round(query_ms, 2),
        "context_retained": retained,
        "context_max": max_hist,
    }


def _style_severity(val: str) -> str:
    colors = {
        "CRITICAL": "background-color: #7f1d1d; color: #fecaca; font-weight: 700;",
        "WARNING": "background-color: #78350f; color: #fde68a; font-weight: 700;",
        "INFO": "background-color: #164e63; color: #bae6fd; font-weight: 700;",
    }
    return colors.get(val, "")


def main() -> None:
    """Render the Streamlit Drone Security Analyst Agent dashboard."""
    st.set_page_config(
        page_title="Drone Security Analyst Agent",
        page_icon="🛸",
        layout="wide",
    )

    st.title("Drone Security Analyst Agent")
    st.caption(
        "Docked property patrol monitor — synchronized telemetry, FTS5 frame indexing, "
        "context tracking, deduplicated alerts, and follow-up Q&A."
    )

    with st.sidebar:
        st.header("Patrol Controls")
        scenario = st.selectbox(
            "Select Scenario",
            options=["daily", "emergency"],
            format_func=lambda s: "Daily 24h Patrol (22 frames)" if s == "daily" else "Emergency Patrol (7 frames)",
        )
        st.divider()
        st.subheader("Sample Follow-Up Questions")
        sample_questions = [
            "What objects were in the video?",
            "show all truck events",
            "how many times did the F150 enter?",
            "summarize the patrol",
        ]
        for q in sample_questions:
            if st.button(q, use_container_width=True):
                st.session_state["pending_question"] = q

    agent = build_patrol_agent(scenario)
    try:
        all_frames = agent.indexer.all_frames()
        all_objects = agent.indexer.list_objects()
        all_alerts = agent.alerts.alerts
        critical_count = sum(1 for a in all_alerts if a.severity == Severity.CRITICAL)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Frames Processed", len(all_frames))
        c2.metric("Distinct Objects", len(all_objects))
        c3.metric("Alerts Triggered", len(all_alerts))
        c4.metric("Critical Alerts", critical_count)

        st.info(f"**1-Sentence Summary:** {agent.summarize_patrol()}")

        tab_alerts, tab_frames, tab_qa, tab_bench = st.tabs(
            ["Alerts & Context", "Indexed Frames & Logs", "Follow-Up Q&A", "Scalability Benchmark"]
        )

        with tab_alerts:
            col_left, col_right = st.columns([3, 2])
            with col_left:
                st.subheader("Security Alerts")
                alert_rows = alerts_to_rows(agent)
                if alert_rows:
                    import pandas as pd

                    df_alerts = pd.DataFrame(alert_rows)
                    st.dataframe(
                        df_alerts.style.map(_style_severity, subset=["Severity"]),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.success("No security alerts triggered during this patrol.")

                st.subheader("Recommended Actions")
                for rec in agent.recommend_actions():
                    st.markdown(f"- {rec}")

            with col_right:
                st.subheader("Tracked Objects")
                obj_rows = objects_to_rows(agent)
                if obj_rows:
                    st.dataframe(obj_rows, use_container_width=True, hide_index=True)
                else:
                    st.write("No objects detected.")

        with tab_frames:
            st.subheader("Search Indexed Frames (SQLite + FTS5)")
            search_col, zone_col = st.columns([2, 1])
            search_text = search_col.text_input(
                "Search by object, caption, or activity",
                placeholder="e.g., F150, truck, loitering, breach",
            )
            zones = ["All zones"] + sorted({f.telemetry.zone for f in all_frames})
            selected_zone = zone_col.selectbox("Filter by zone", options=zones)

            filtered = (
                agent.indexer.query_by_object(search_text)
                if search_text.strip()
                else all_frames
            )
            if selected_zone != "All zones":
                filtered = [f for f in filtered if f.telemetry.zone == selected_zone]

            st.caption(f"Showing {len(filtered)} of {len(all_frames)} indexed frames")
            st.dataframe(frames_to_rows(filtered), use_container_width=True, hide_index=True)

        with tab_qa:
            st.subheader("Ask Follow-Up Questions")
            default_q = st.session_state.pop("pending_question", "")
            question = st.text_input(
                "Ask about objects, vehicle counts, alerts, or events",
                value=default_q,
                placeholder="e.g., What objects were in the video?",
            )
            if question.strip():
                q_lower = question.strip().lower()
                if "what objects" in q_lower or "list objects" in q_lower:
                    st.dataframe(objects_to_rows(agent), use_container_width=True, hide_index=True)
                else:
                    st.success(agent.answer_question(question))

        with tab_bench:
            st.subheader("Scalability Benchmark")
            st.write(
                "Simulate high-volume frame ingestion to verify SQLite + FTS5 indexing speed, "
                "query latency, and bounded `ContextManager` memory."
            )
            num_frames = st.select_slider(
                "Synthetic frames to simulate",
                options=[1000, 2500, 5000, 10000],
                value=1000,
            )
            if st.button("Run Benchmark", type="primary"):
                with st.spinner(f"Processing {num_frames:,} synthetic frames..."):
                    stats = run_benchmark_stats(num_frames)
                b1, b2, b3, b4 = st.columns(4)
                b1.metric("Throughput", f"{stats['fps']} fps")
                b2.metric("Total Time", f"{stats['elapsed_s']} s")
                b3.metric("FTS5 Query Latency", f"{stats['query_ms']} ms")
                b4.metric(
                    "Context Window",
                    f"{stats['context_retained']} / {stats['context_max']}",
                )
    finally:
        agent.close()


if __name__ == "__main__":
    main()
