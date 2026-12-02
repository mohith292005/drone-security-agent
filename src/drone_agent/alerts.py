"""Rule-based security alert engine for drone patrol frames."""

from typing import Callable

from drone_agent.context import ContextManager
from drone_agent.models import Alert, Frame, Severity

RuleFn = Callable[[Frame, ContextManager], Alert | None]

VEHICLE_LABELS = frozenset({"truck", "car", "van", "vehicle", "suv", "motorcycle"})


def _is_night_hour(hour: int) -> bool:
    return hour >= 22 or hour < 5


def rule_night_loitering(frame: Frame, context: ContextManager) -> Alert | None:
    """Alert when a person appears in the same zone > 2 frames between 22:00 and 05:00."""
    if not _is_night_hour(frame.telemetry.timestamp.hour):
        return None

    zone = frame.telemetry.zone
    for det in frame.detections:
        if det.label.strip().lower() != "person":
            continue
        key = det.description.strip() or det.label.strip()
        history = context.get_history(key)
        night_zone_ids = sorted(
            {
                obs.frame_id
                for obs in history
                if obs.zone.strip().lower() == zone.strip().lower()
                and _is_night_hour(obs.timestamp.hour)
            }
        )
        if len(night_zone_ids) > 2:
            ts_str = frame.telemetry.timestamp.strftime("%H:%M")
            return Alert(
                rule="night_loitering",
                severity=Severity.WARNING,
                message=f"Person ({key}) loitering at {zone}, {ts_str}.",
                timestamp=frame.telemetry.timestamp,
                frame_ids=night_zone_ids,
            )
    return None


def rule_repeat_vehicle(frame: Frame, context: ContextManager) -> Alert | None:
    """Alert when the same vehicle is detected across 2 or more frames."""
    for det in frame.detections:
        if det.label.strip().lower() not in VEHICLE_LABELS:
            continue
        key = det.description.strip() or det.label.strip()
        history = context.get_history(key)
        frame_ids = sorted({obs.frame_id for obs in history})
        if len(frame_ids) >= 2:
            return Alert(
                rule="repeat_vehicle",
                severity=Severity.INFO,
                message=f"Repeat vehicle '{key}' detected ({len(frame_ids)} sightings).",
                timestamp=frame.telemetry.timestamp,
                frame_ids=frame_ids,
            )
    return None


def rule_perimeter_breach(frame: Frame, context: ContextManager) -> Alert | None:
    """Alert when a perimeter breach activity or caption is detected."""
    has_breach_det = any(
        (det.activity or "").strip().lower() == "breach"
        for det in frame.detections
    )
    has_breach_caption = "perimeter breach" in frame.caption.lower()
    if has_breach_det or has_breach_caption:
        return Alert(
            rule="perimeter_breach",
            severity=Severity.CRITICAL,
            message=f"Perimeter breach at {frame.telemetry.zone}: {frame.caption}",
            timestamp=frame.telemetry.timestamp,
            frame_ids=[frame.frame_id],
        )
    return None


def rule_low_battery(frame: Frame, context: ContextManager) -> Alert | None:
    """Alert with CRITICAL severity when drone battery drops below 20%."""
    if frame.telemetry.battery_pct < 20.0:
        return Alert(
            rule="low_battery",
            severity=Severity.CRITICAL,
            message=f"Low battery ({frame.telemetry.battery_pct:.1f}%) at {frame.telemetry.zone}.",
            timestamp=frame.telemetry.timestamp,
            frame_ids=[frame.frame_id],
        )
    return None


DEFAULT_RULES: list[RuleFn] = [
    rule_night_loitering,
    rule_repeat_vehicle,
    rule_perimeter_breach,
    rule_low_battery,
]


class AlertEngine:
    """Evaluates security rules against incoming frames and tracked context."""

    def __init__(self, rules: list[RuleFn] | None = None) -> None:
        self.rules: list[RuleFn] = list(rules) if rules is not None else list(DEFAULT_RULES)
        self.alerts: list[Alert] = []

    def evaluate(self, frame: Frame, context: ContextManager) -> list[Alert]:
        """Run all configured rules on a frame and record any triggered alerts."""
        triggered: list[Alert] = []
        for rule_fn in self.rules:
            alert = rule_fn(frame, context)
            if alert is not None:
                triggered.append(alert)
                self.alerts.append(alert)
        return triggered
