"""SecurityAgent orchestrating indexing, context tracking, alerts, Q&A, and LangChain tools."""

import re
from datetime import datetime
from pathlib import Path

from langchain_core.tools import BaseTool, tool

from drone_agent.alerts import AlertEngine
from drone_agent.context import ContextManager
from drone_agent.indexer import FrameIndexer
from drone_agent.models import Alert, Frame, Severity

_STOP_WORDS = frozenset(
    {
        "a",
        "about",
        "all",
        "an",
        "and",
        "any",
        "are",
        "at",
        "can",
        "detected",
        "did",
        "do",
        "drone",
        "enter",
        "entered",
        "event",
        "events",
        "find",
        "for",
        "frame",
        "frames",
        "give",
        "happen",
        "happened",
        "how",
        "in",
        "is",
        "list",
        "many",
        "me",
        "of",
        "on",
        "patrol",
        "please",
        "seen",
        "show",
        "spotted",
        "tell",
        "the",
        "there",
        "time",
        "times",
        "video",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "who",
        "you",
        "zone",
    }
)


def _extract_search_terms(question: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9_]+", question)
    keywords = [t for t in tokens if t.lower() not in _STOP_WORDS]
    return " ".join(keywords)


class SecurityAgent:
    """Coordinates frame indexing, object context, rule alerts, and natural-language queries."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        self.indexer = FrameIndexer(db_path=db_path)
        self.context = ContextManager()
        self.alerts = AlertEngine()

    def process_frame(self, frame: Frame) -> list[Alert]:
        """Index a frame, update object context, and evaluate security rules."""
        self.indexer.add_frame(frame)
        self.context.update(frame)
        return self.alerts.evaluate(frame, self.context)

    def summarize_patrol(self) -> str:
        """Return a narrative single-sentence summary of key patrol events and alerts."""
        frames = self.indexer.all_frames()
        if not frames:
            return "No patrol frames have been processed yet."

        events: list[tuple[datetime, str]] = []
        for obj in self.indexer.list_objects():
            history = self.context.get_history(obj)
            if not history:
                continue
            visits = self.context.visit_count(obj)
            first_ts_obj = history[0].timestamp
            first_ts = first_ts_obj.strftime("%H:%M")
            last_ts = history[-1].timestamp.strftime("%H:%M")
            zone = history[0].zone
            if visits >= 2:
                clause = f"a {obj} was seen at {zone} at {first_ts} and returned at {last_ts}"
            elif any((o.activity or "").lower() == "loitering" for o in history):
                clause = f"a {obj} loitered at {zone} around {last_ts}"
            elif any((o.activity or "").lower() == "breach" for o in history):
                clause = f"an {obj} breached {zone} at {first_ts}"
            else:
                clause = f"a {obj} appeared at {zone} at {first_ts}"
            events.append((first_ts_obj, clause))

        events.sort(key=lambda item: item[0])
        clauses = [clause for _, clause in events]

        total_alerts = len(self.alerts.alerts)
        critical_count = sum(
            1 for a in self.alerts.alerts if a.severity == Severity.CRITICAL
        )
        if clauses:
            if len(clauses) > 1:
                narrative = ", ".join(clauses[:-1]) + ", and " + clauses[-1]
            else:
                narrative = clauses[0]
            narrative = narrative[0].upper() + narrative[1:]
        else:
            narrative = f"Routine patrol completed across {len(frames)} frames with no objects detected"

        if total_alerts == 0:
            return f"{narrative}, with no security alerts."
        crit_note = f" ({critical_count} critical)" if critical_count else ""
        return f"{narrative}, triggering {total_alerts} alert(s){crit_note}."

    def recommend_actions(self) -> list[str]:
        """Generate actionable security recommendations based on triggered alerts."""
        if not self.alerts.alerts:
            return ["Continue routine patrol; no immediate action required."]

        rule_actions = {
            "perimeter_breach": "Dispatch security response to the breached perimeter zone and inspect fence integrity.",
            "low_battery": "Recall drone to docking station immediately for battery recharge.",
            "night_loitering": "Activate zone lighting, monitor live feed, and verify individual at main gate.",
            "repeat_vehicle": "Verify repeat vehicle authorization and log visit details.",
        }
        seen_rules: set[str] = set()
        recommendations: list[str] = []
        for alert in self.alerts.alerts:
            if alert.rule not in seen_rules:
                seen_rules.add(alert.rule)
                rec = rule_actions.get(
                    alert.rule,
                    f"Review {alert.rule} alert at {alert.timestamp.strftime('%H:%M')}.",
                )
                recommendations.append(rec)
        return recommendations

    def answer_question(self, question: str) -> str:
        """Answer a natural-language question using indexed frames, context, and alerts."""
        q_lower = question.strip().lower()

        if "what objects" in q_lower or "list objects" in q_lower:
            objects = self.indexer.list_objects()
            if not objects:
                return "No objects were detected in the patrol."
            return "Objects detected: " + ", ".join(objects) + "."

        if "summary" in q_lower or "summarize" in q_lower:
            return self.summarize_patrol()

        if any(p in q_lower for p in ("suspicious", "anything wrong", "any issue", "incident", "alert")):
            if not self.alerts.alerts:
                return "All clear — no suspicious activity or security alerts were triggered."
            return "; ".join(
                f"[{a.severity.value.upper()}] {a.rule}: {a.message} (frames {a.frame_ids})"
                for a in self.alerts.alerts
            )

        if "who" in q_lower:
            person_frames = self.indexer.query_by_object("person")
            if "night" in q_lower:
                person_frames = [
                    f for f in person_frames
                    if f.telemetry.timestamp.hour >= 22 or f.telemetry.timestamp.hour < 5
                ]
            if "gate" in q_lower:
                person_frames = [
                    f for f in person_frames if "gate" in f.telemetry.zone.lower()
                ]
            if person_frames:
                return "\n".join(
                    f"Frame {f.frame_id} [{f.telemetry.timestamp.strftime('%H:%M')} @ {f.telemetry.zone}]: {f.caption}"
                    for f in person_frames
                )
            return "No matching person sightings were found for that time or zone."

        terms = _extract_search_terms(question)
        matches = self.indexer.query_by_object(terms) if terms else []
        if not matches and terms and " " in terms:
            seen_ids: set[int] = set()
            for token in terms.split():
                for frame in self.indexer.query_by_object(token):
                    if frame.frame_id not in seen_ids:
                        seen_ids.add(frame.frame_id)
                        matches.append(frame)

        if "how many" in q_lower:
            if not matches:
                return f"No sightings found for '{terms or question}'."
            enter_count = sum(
                1
                for f in matches
                if any((d.activity or "").lower() == "entering" for d in f.detections)
            )
            times_str = ", ".join(
                f.telemetry.timestamp.strftime("%H:%M") for f in matches
            )
            if "enter" in q_lower:
                return (
                    f"'{terms}' was seen {len(matches)} time(s) "
                    f"({enter_count} entering) at {times_str}."
                )
            return f"'{terms}' appeared {len(matches)} time(s) at {times_str}."

        if matches:
            lines = [
                f"Frame {f.frame_id} [{f.telemetry.timestamp.strftime('%H:%M')} @ {f.telemetry.zone}]: {f.caption}"
                for f in matches
            ]
            return "\n".join(lines)

        return (
            f"No matching events found for '{question}'. "
            "Try asking about detected objects, trucks, people, alerts, or a patrol summary."
        )

    def as_langchain_tools(self) -> list[BaseTool]:
        """Expose agent capabilities as LangChain @tool functions."""
        agent = self

        @tool
        def summarize_patrol() -> str:
            """Summarize the drone patrol in one sentence."""
            return agent.summarize_patrol()

        @tool
        def answer_question(question: str) -> str:
            """Answer a security question about objects, events, or alerts in the patrol."""
            return agent.answer_question(question)

        @tool
        def query_by_object(object_text: str) -> str:
            """Find all patrol frames matching an object description or label."""
            frames = agent.indexer.query_by_object(object_text)
            if not frames:
                return f"No frames found for '{object_text}'."
            return "\n".join(
                f"Frame {f.frame_id} ({f.telemetry.zone}): {f.caption}"
                for f in frames
            )

        return [summarize_patrol, answer_question, query_by_object]

    def close(self) -> None:
        """Release indexer database resources."""
        self.indexer.close()

    def __enter__(self) -> "SecurityAgent":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
