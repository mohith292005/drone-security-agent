from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Telemetry(BaseModel):
    """One telemetry reading from the drone."""
    timestamp: datetime
    zone: str                      # e.g. "main gate", "garage"
    altitude_m: float = 0.0
    speed_mps: float = 0.0
    battery_pct: float = Field(100.0, ge=0, le=100)


class Detection(BaseModel):
    """One object or activity found in a frame."""
    label: str                     # "truck", "person"
    description: str               # "blue Ford F150"
    activity: Optional[str] = None  # "loitering", "entering"


class Frame(BaseModel):
    """One video frame plus its synchronized telemetry."""
    frame_id: int
    telemetry: Telemetry
    caption: str                   # raw text: "Blue truck at gate"
    detections: list[Detection] = []


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Alert(BaseModel):
    """A real-time alert, linked to the frames that triggered it."""
    rule: str                      # "night_loitering"
    severity: Severity
    message: str                   # "Person loitering at main gate, 00:01."
    timestamp: datetime
    frame_ids: list[int]           # evidence