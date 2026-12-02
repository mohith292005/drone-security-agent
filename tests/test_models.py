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
    with pytest.raises(ValidationError):
        Telemetry.model_validate(
            {"timestamp": datetime(2026, 12, 2, 12, 0), "zone": "garage", "battery_pct": -5}
        )

    with pytest.raises(ValidationError):
        Telemetry.model_validate(
            {"timestamp": datetime(2026, 12, 2, 12, 0), "zone": "garage", "battery_pct": 105}
        )

    with pytest.raises(ValidationError):
        Telemetry.model_validate({"timestamp": datetime(2026, 12, 2, 12, 0)})  # missing zone