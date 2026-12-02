"""Per-object history, recurrence, and zone dwell-time tracking across frames."""

from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta

from drone_agent.models import Frame


@dataclass(frozen=True)
class ObjectObservation:
    """Single observation of a detected object in a frame."""

    frame_id: int
    timestamp: datetime
    zone: str
    label: str
    description: str
    activity: str | None = None


class ContextManager:
    """Tracks bounded per-object history, recurrence counts, visits, and zone dwell times."""

    def __init__(self, max_history: int = 1000) -> None:
        if max_history <= 0:
            raise ValueError("max_history must be positive")
        self.max_history = max_history
        self._history: dict[str, deque[ObjectObservation]] = defaultdict(
            lambda: deque(maxlen=self.max_history)
        )
        self._frame_timeline: deque[tuple[datetime, int]] = deque(maxlen=self.max_history)

    def _resolve_key(self, object_key: str) -> str:
        return object_key.strip().lower()

    def update(self, frame: Frame) -> None:
        """Record all detections from a Frame into bounded per-object history."""
        self._frame_timeline.append((frame.telemetry.timestamp, frame.frame_id))
        for det in frame.detections:
            raw_key = det.description.strip() or det.label.strip()
            key = self._resolve_key(raw_key)
            if not key:
                continue
            self._history[key].append(
                ObjectObservation(
                    frame_id=frame.frame_id,
                    timestamp=frame.telemetry.timestamp,
                    zone=frame.telemetry.zone,
                    label=det.label,
                    description=det.description,
                    activity=det.activity,
                )
            )

    def get_history(self, object_key: str) -> list[ObjectObservation]:
        """Return chronological observations for the given object description."""
        key = self._resolve_key(object_key)
        return sorted(self._history.get(key, []), key=lambda o: (o.timestamp, o.frame_id))

    def recurrence_count(self, object_key: str) -> int:
        """Return how many distinct frames the object has appeared in."""
        obs = self.get_history(object_key)
        return len({o.frame_id for o in obs})

    def visit_count(self, object_key: str) -> int:
        """Return distinct visits where the object was absent for >= 1 frame between sightings."""
        obs = self.get_history(object_key)
        if not obs:
            return 0
        present_ids = {o.frame_id for o in obs}
        ordered_frames = sorted(set(self._frame_timeline))
        if not ordered_frames:
            return 1

        visits = 0
        was_present = False
        for _, fid in ordered_frames:
            is_present = fid in present_ids
            if is_present and not was_present:
                visits += 1
            was_present = is_present
        return visits

    def zone_frame_count(self, object_key: str, zone: str) -> int:
        """Return how many distinct frames the object was seen in a given zone."""
        target_zone = zone.strip().lower()
        obs = self.get_history(object_key)
        return len({o.frame_id for o in obs if o.zone.strip().lower() == target_zone})

    def dwell_time(self, object_key: str, zone: str) -> timedelta:
        """Return total dwell time spent by an object across contiguous stays in a zone."""
        target_zone = zone.strip().lower()
        obs = self.get_history(object_key)
        if not obs:
            return timedelta(0)

        total = timedelta(0)
        stay_start: datetime | None = None
        stay_end: datetime | None = None

        for item in obs:
            if item.zone.strip().lower() == target_zone:
                if stay_start is None:
                    stay_start = item.timestamp
                stay_end = item.timestamp
            else:
                if stay_start is not None and stay_end is not None:
                    total += stay_end - stay_start
                    stay_start = None
                    stay_end = None

        if stay_start is not None and stay_end is not None:
            total += stay_end - stay_start
        return total

    def dwell_seconds(self, object_key: str, zone: str) -> float:
        """Return dwell time in seconds for an object in a given zone."""
        return self.dwell_time(object_key, zone).total_seconds()

    def tracked_objects(self) -> list[str]:
        """Return sorted list of tracked object keys."""
        return sorted(self._history.keys())

    def context_size(self) -> int:
        """Return the number of frames currently retained in the bounded window."""
        return len(self._frame_timeline)
