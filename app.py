"""Streamlit dashboard for the Drone Security Analyst Agent."""

import html
import sys
import time
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

_SRC_DIR = Path(__file__).resolve().parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from drone_agent.agent import SecurityAgent  # noqa: E402
from drone_agent.models import Severity  # noqa: E402
from drone_agent.simulator import generate_benchmark_frames, generate_scenario  # noqa: E402

_CUSTOM_CSS = """
<style>
.hero-banner {
    background: linear-gradient(135deg, #0f172a 0%, #0e7490 55%, #1e1b4b 100%);
    border: 1px solid rgba(56, 189, 248, 0.35);
    border-radius: 12px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.1rem;
    box-shadow: 0 8px 24px rgba(2, 132, 199, 0.18);
}
.hero-badge {
    display: inline-block;
    background: rgba(6, 182, 212, 0.22);
    color: #67e8f9;
    border: 1px solid rgba(103, 232, 249, 0.45);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    padding: 0.2rem 0.6rem;
    border-radius: 999px;
    text-transform: uppercase;
    margin-bottom: 0.45rem;
}
.hero-title {
    margin: 0;
    font-size: 1.85rem;
    font-weight: 800;
    color: #f8fafc;
}
.hero-sub {
    margin: 0.3rem 0 0 0;
    color: #cbd5e1;
    font-size: 0.94rem;
}
.kpi-card {
    background: #111827;
    border: 1px solid #1f2937;
    border-radius: 10px;
    padding: 0.85rem 1rem;
    margin-bottom: 0.8rem;
}
.kpi-cyan { border-top: 3px solid #06b6d4; }
.kpi-emerald { border-top: 3px solid #10b981; }
.kpi-amber { border-top: 3px solid #f59e0b; }
.kpi-rose { border-top: 3px solid #f43f5e; }
.kpi-label {
    font-size: 0.74rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #94a3b8;
    font-weight: 600;
}
.kpi-value {
    font-size: 1.65rem;
    font-weight: 800;
    color: #f8fafc;
    margin-top: 0.15rem;
}
.summary-box {
    background: linear-gradient(90deg, rgba(6, 182, 212, 0.14), rgba(59, 130, 246, 0.08));
    border-left: 4px solid #06b6d4;
    border-radius: 8px;
    padding: 0.85rem 1rem;
    margin: 0.4rem 0 1rem 0;
    color: #e2e8f0;
    font-size: 0.96rem;
}
.alert-card {
    border-radius: 8px;
    padding: 0.75rem 0.95rem;
    margin-bottom: 0.55rem;
    border: 1px solid #1f2937;
}
.alert-critical {
    background: rgba(153, 27, 27, 0.25);
    border-left: 4px solid #f43f5e;
}
.alert-warning {
    background: rgba(146, 64, 14, 0.25);
    border-left: 4px solid #f59e0b;
}
.alert-info {
    background: rgba(14, 116, 144, 0.25);
    border-left: 4px solid #06b6d4;
}
.rec-item {
    background: rgba(16, 185, 129, 0.12);
    border-left: 3px solid #10b981;
    border-radius: 6px;
    padding: 0.55rem 0.85rem;
    margin-bottom: 0.45rem;
    color: #d1fae5;
    font-size: 0.9rem;
}
</style>
"""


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
            "Altitude (m)": round(f.telemetry.altitude_m, 1),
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


def _render_kpi_card(label: str, value: Any, accent_cls: str) -> str:
    return (
        f'<div class="kpi-card {accent_cls}">'
        f'<div class="kpi-label">{html.escape(label)}</div>'
        f'<div class="kpi-value">{html.escape(str(value))}</div>'
        f"</div>"
    )


def main() -> None:
    """Render the Streamlit Drone Security Analyst Agent dashboard."""
    st.set_page_config(
        page_title="Drone Security Analyst Agent",
        page_icon="🛸",
        layout="wide",
    )
    st.markdown(_CUSTOM_CSS, unsafe_allow_html=True)

    with st.sidebar:
        st.markdown("### Patrol Command")
        scenario = st.selectbox(
            "Select Scenario",
            options=["daily", "emergency"],
            format_func=lambda s: (
                "Daily 24h Patrol (22 frames)" if s == "daily" else "Emergency Patrol (7 frames)"
            ),
        )
        st.divider()
        st.markdown("### Quick Follow-Up Questions")
        sample_questions = [
            "What objects were in the video?",
            "show all truck events",
            "how many times did the F150 enter?",
            "summarize the patrol",
        ]
        for q in sample_questions:
            if st.button(q, use_container_width=True):
                st.session_state["pending_question"] = q

        if st.button("Clear Q&A History", use_container_width=True):
            st.session_state["qa_history"] = []

    scenario_label = "DAILY 24H PATROL" if scenario == "daily" else "EMERGENCY PATROL"
    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-badge">Autonomous Docked Drone · {scenario_label}</div>
            <h1 class="hero-title">Drone Security Analyst Agent</h1>
            <p class="hero-sub">Synchronized telemetry &amp; frame ingestion · SQLite FTS5 indexing · Visit-aware context · Deduplicated alerts</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    agent = build_patrol_agent(scenario)
    try:
        all_frames = agent.indexer.all_frames()
        all_objects = agent.indexer.list_objects()
        all_alerts = agent.alerts.alerts
        critical_count = sum(1 for a in all_alerts if a.severity == Severity.CRITICAL)
        alert_frame_ids = {fid for a in all_alerts for fid in a.frame_ids}

        c1, c2, c3, c4 = st.columns(4)
        c1.markdown(_render_kpi_card("Frames Processed", len(all_frames), "kpi-cyan"), unsafe_allow_html=True)
        c2.markdown(_render_kpi_card("Distinct Objects", len(all_objects), "kpi-emerald"), unsafe_allow_html=True)
        c3.markdown(_render_kpi_card("Alerts Triggered", len(all_alerts), "kpi-amber"), unsafe_allow_html=True)
        c4.markdown(_render_kpi_card("Critical Alerts", critical_count, "kpi-rose"), unsafe_allow_html=True)

        st.markdown(
            f'<div class="summary-box"><strong>1-Sentence Patrol Summary:</strong> {html.escape(agent.summarize_patrol())}</div>',
            unsafe_allow_html=True,
        )

        tab_alerts, tab_frames, tab_qa, tab_bench = st.tabs(
            ["Alerts & Telemetry", "Indexed Frames & Logs", "Follow-Up Q&A", "Scalability Benchmark"]
        )

        with tab_alerts:
            col_left, col_right = st.columns([3, 2])
            with col_left:
                st.subheader("Security Alerts")
                if all_alerts:
                    for a in all_alerts:
                        sev = a.severity.value.upper()
                        cls = f"alert-{a.severity.value.lower()}"
                        frames_str = ", ".join(str(fid) for fid in a.frame_ids)
                        st.markdown(
                            f'<div class="alert-card {cls}">'
                            f"<strong>[{sev}] {html.escape(a.rule)}</strong> · "
                            f"{a.timestamp.strftime('%H:%M')} · Frames: [{frames_str}]<br/>"
                            f"{html.escape(a.message)}</div>",
                            unsafe_allow_html=True,
                        )
                else:
                    st.success("No security alerts triggered during this patrol.")

                st.subheader("Recommended Actions")
                for rec in agent.recommend_actions():
                    st.markdown(
                        f'<div class="rec-item">{html.escape(rec)}</div>',
                        unsafe_allow_html=True,
                    )

            with col_right:
                st.subheader("Tracked Objects")
                obj_rows = objects_to_rows(agent)
                if obj_rows:
                    st.dataframe(obj_rows, use_container_width=True, hide_index=True)
                else:
                    st.write("No objects detected.")

                st.subheader("Battery & Altitude Telemetry")
                telem_df = pd.DataFrame(
                    [
                        {
                            "Time": f.telemetry.timestamp.strftime("%H:%M"),
                            "Battery %": f.telemetry.battery_pct,
                            "Altitude (m)": f.telemetry.altitude_m,
                        }
                        for f in all_frames
                    ]
                ).set_index("Time")
                st.line_chart(telem_df, color=["#06b6d4", "#f59e0b"], height=230)

        with tab_frames:
            st.subheader("Search Indexed Frames (SQLite + FTS5)")
            f1, f2, f3, f4 = st.columns([2.2, 1.2, 1.2, 1.0])
            search_text = f1.text_input(
                "Search by object, caption, or activity",
                placeholder="e.g., F150, truck, loitering, breach",
            )
            zones = ["All zones"] + sorted({f.telemetry.zone for f in all_frames})
            selected_zone = f2.selectbox("Filter by zone", options=zones)
            max_battery = f3.slider("Max Battery %", min_value=0, max_value=100, value=100)
            only_alert_frames = f4.checkbox("Alert frames only", value=False)

            filtered = (
                agent.indexer.query_by_object(search_text)
                if search_text.strip()
                else all_frames
            )
            if selected_zone != "All zones":
                filtered = [f for f in filtered if f.telemetry.zone == selected_zone]
            filtered = [f for f in filtered if f.telemetry.battery_pct <= max_battery]
            if only_alert_frames:
                filtered = [f for f in filtered if f.frame_id in alert_frame_ids]

            st.caption(f"Showing {len(filtered)} of {len(all_frames)} indexed frames")
            st.dataframe(frames_to_rows(filtered), use_container_width=True, hide_index=True)

        with tab_qa:
            st.subheader("Interactive Follow-Up Q&A")
            if "qa_history" not in st.session_state:
                st.session_state["qa_history"] = []

            pending = st.session_state.pop("pending_question", None)
            typed = st.chat_input("Ask a follow-up question (e.g., What objects were in the video?)")
            active_q = pending or typed

            if active_q and active_q.strip():
                q_clean = active_q.strip()
                q_lower = q_clean.lower()
                if "what objects" in q_lower or "list objects" in q_lower:
                    st.session_state["qa_history"].append(
                        {"q": q_clean, "kind": "objects", "data": objects_to_rows(agent)}
                    )
                else:
                    st.session_state["qa_history"].append(
                        {"q": q_clean, "kind": "text", "data": agent.answer_question(q_clean)}
                    )

            if not st.session_state["qa_history"]:
                st.info("Click a sample question in the sidebar or type your own below.")

            for item in st.session_state["qa_history"]:
                with st.chat_message("user"):
                    st.write(item["q"])
                with st.chat_message("assistant"):
                    if item["kind"] == "objects":
                        st.dataframe(item["data"], use_container_width=True, hide_index=True)
                    else:
                        st.markdown(item["data"])

        with tab_bench:
            st.subheader("Scalability Benchmark")
            st.write(
                "Simulate high-volume frame ingestion to verify SQLite + FTS5 indexing speed, "
                "query latency, and bounded `ContextManager` memory (`deque(maxlen=1000)`)."
            )
            num_frames = st.select_slider(
                "Synthetic frames to simulate",
                options=[1000, 2500, 5000, 10000, 25000],
                value=1000,
            )
            if st.button("Run Benchmark", type="primary"):
                with st.spinner(f"Processing {num_frames:,} synthetic frames..."):
                    stats = run_benchmark_stats(num_frames)
                b1, b2, b3, b4 = st.columns(4)
                b1.markdown(_render_kpi_card("Throughput", f"{stats['fps']} fps", "kpi-cyan"), unsafe_allow_html=True)
                b2.markdown(_render_kpi_card("Total Time", f"{stats['elapsed_s']} s", "kpi-emerald"), unsafe_allow_html=True)
                b3.markdown(_render_kpi_card("FTS5 Query Latency", f"{stats['query_ms']} ms", "kpi-amber"), unsafe_allow_html=True)
                b4.markdown(
                    _render_kpi_card(
                        "Bounded Context",
                        f"{stats['context_retained']} / {stats['context_max']}",
                        "kpi-rose",
                    ),
                    unsafe_allow_html=True,
                )
    finally:
        agent.close()


if __name__ == "__main__":
    main()
