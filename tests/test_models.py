from datetime import datetime
import pytest
from pydantic import ValidationError

from drone_agent.models import Telemetry, Frame, Detection


def test_frame_builds():
    t = Telemetry(timestamp=datetime(2026, 12, 2, 0, 1), zone="main gate",
                  altitude_m=15, battery_pct=80)
    f = Frame(frame_id=1, telemetry=t, caption="Person at gate",
              detections=[Detection(label="person", description="person",
                                    activity="loitering")])
    assert f.telemetry.zone == "main gate"
    assert f.detections[0].activity == "loitering"


def test_telemetry_validation_errors():
    bad_low: float = -5
    bad_high: float = 105
    missing_zone: dict[str, object] = {"timestamp": datetime(2026, 12, 2, 12, 0)}

    with pytest.raises(ValidationError):
        Telemetry(timestamp=datetime(2026, 12, 2, 12, 0), zone="garage", battery_pct=bad_low)

    with pytest.raises(ValidationError):
        Telemetry(timestamp=datetime(2026, 12, 2, 12, 0), zone="garage", battery_pct=bad_high)

    with pytest.raises(ValidationError):
        Telemetry.model_validate(missing_zone)