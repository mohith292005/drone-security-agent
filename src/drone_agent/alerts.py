"""Rule-based security alert engine for drone patrol frames."""

from datetime import datetime, timedelta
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
    """Alert when the same vehicle leaves (absent >= 1 frame) and returns."""
    for det in frame.detections:
        if det.label.strip().lower() not in VEHICLE_LABELS:
            continue
        key = det.description.strip() or det.label.strip()
        visits = context.visit_count(key)
        if visits >= 2:
            history = context.get_history(key)
            frame_ids = sorted({obs.frame_id for obs in history})
            ts_str = frame.telemetry.timestamp.strftime("%H:%M")
            return Alert(
                rule="repeat_vehicle",
                severity=Severity.INFO,
                message=f"Repeat vehicle '{key}' at {frame.telemetry.zone}, {ts_str} ({visits} visits).",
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
        ts_str = frame.telemetry.timestamp.strftime("%H:%M")
        return Alert(
            rule="perimeter_breach",
            severity=Severity.CRITICAL,
            message=f"Perimeter breach at {frame.telemetry.zone}, {ts_str}.",
            timestamp=frame.telemetry.timestamp,
            frame_ids=[frame.frame_id],
        )
    return None


def rule_low_battery(frame: Frame, context: ContextManager) -> Alert | None:
    """Alert with CRITICAL severity when drone battery drops below 20%."""
    bat = frame.telemetry.battery_pct
    if bat < 20.0:
        ts_str = frame.telemetry.timestamp.strftime("%H:%M")
        prefix = "Critically low battery" if bat < 10.0 else "Low battery"
        return Alert(
            rule="low_battery",
            severity=Severity.CRITICAL,
            message=f"{prefix} ({bat:.1f}%) at {frame.telemetry.zone}, {ts_str}.",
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
    """Evaluates security rules against incoming frames with per-episode deduplication."""

    def __init__(
        self,
        rules: list[RuleFn] | None = None,
        cooldown: timedelta = timedelta(minutes=10),
    ) -> None:
        self.rules: list[RuleFn] = list(rules) if rules is not None else list(DEFAULT_RULES)
        self.cooldown = cooldown
        self.alerts: list[Alert] = []
        self._active_episodes: dict[str, datetime] = {}
        self._low_battery_escalated: bool = False

    def _rule_key(self, rule_fn: RuleFn) -> str:
        name = getattr(rule_fn, "__name__", "unknown")
        return name.removeprefix("rule_")

    def evaluate(self, frame: Frame, context: ContextManager) -> list[Alert]:
        """Run all configured rules on a frame, firing once per episode or after cooldown."""
        triggered: list[Alert] = []
        ts = frame.telemetry.timestamp

        for rule_fn in self.rules:
            rule_key = self._rule_key(rule_fn)
            alert = rule_fn(frame, context)

            if alert is None:
                self._active_episodes.pop(rule_key, None)
                if rule_key == "low_battery":
                    self._low_battery_escalated = False
                continue

            rule_name = alert.rule
            last_fired = self._active_episodes.get(rule_name)

            if last_fired is None:
                should_fire = True
                if rule_name == "low_battery" and frame.telemetry.battery_pct < 10.0:
                    self._low_battery_escalated = True
            elif (
                rule_name == "low_battery"
                and frame.telemetry.battery_pct < 10.0
                and not self._low_battery_escalated
            ):
                should_fire = True
                self._low_battery_escalated = True
            elif ts - last_fired >= self.cooldown:
                should_fire = True
            else:
                should_fire = False

            if should_fire:
                self._active_episodes[rule_name] = ts
                triggered.append(alert)
                self.alerts.append(alert)

        return triggered
