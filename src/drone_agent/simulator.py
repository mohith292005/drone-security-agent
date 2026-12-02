"""Synthetic drone patrol scenario and benchmark frame generators."""

from datetime import datetime, timedelta
from typing import Literal

from drone_agent.models import Detection, Frame, Telemetry


def _make_daily_frames() -> list[Frame]:
    """Build a routine daily patrol scenario with repeat vehicle visits."""
    base = datetime(2026, 12, 2, 8, 0, 0)
    return [
        Frame(
            frame_id=1,
            telemetry=Telemetry(
                timestamp=base,
                zone="main gate",
                altitude_m=20.0,
                speed_mps=4.5,
                battery_pct=96.0,
            ),
            caption="Morning patrol over main gate; all clear.",
            detections=[],
        ),
        Frame(
            frame_id=2,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 12, 0, 0),
                zone="garage",
                altitude_m=15.0,
                speed_mps=2.0,
                battery_pct=88.0,
            ),
            caption="Blue Ford F150 parked at the garage.",
            detections=[
                Detection(
                    label="truck",
                    description="blue Ford F150",
                    activity="parked",
                )
            ],
        ),
        Frame(
            frame_id=3,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 13, 15, 0),
                zone="driveway",
                altitude_m=18.0,
                speed_mps=5.0,
                battery_pct=81.0,
            ),
            caption="White delivery van entering driveway.",
            detections=[
                Detection(
                    label="van",
                    description="white delivery van",
                    activity="entering",
                )
            ],
        ),
        Frame(
            frame_id=4,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 16, 30, 0),
                zone="garage",
                altitude_m=15.0,
                speed_mps=2.5,
                battery_pct=72.0,
            ),
            caption="Blue Ford F150 entering the garage again.",
            detections=[
                Detection(
                    label="truck",
                    description="blue Ford F150",
                    activity="entering",
                )
            ],
        ),
        Frame(
            frame_id=5,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 19, 0, 0),
                zone="north perimeter",
                altitude_m=22.0,
                speed_mps=4.0,
                battery_pct=65.0,
            ),
            caption="Evening sweep along north perimeter; no activity.",
            detections=[],
        ),
    ]


def _make_emergency_frames() -> list[Frame]:
    """Build an emergency patrol scenario with loitering, breach, and low battery."""
    return [
        Frame(
            frame_id=1,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 12, 0, 0),
                zone="garage",
                altitude_m=15.0,
                speed_mps=2.0,
                battery_pct=92.0,
            ),
            caption="Blue Ford F150 arrived at the garage.",
            detections=[
                Detection(
                    label="truck",
                    description="blue Ford F150",
                    activity="entering",
                )
            ],
        ),
        Frame(
            frame_id=2,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 15, 45, 0),
                zone="garage",
                altitude_m=15.0,
                speed_mps=2.0,
                battery_pct=78.0,
            ),
            caption="Blue Ford F150 spotted at the garage again.",
            detections=[
                Detection(
                    label="truck",
                    description="blue Ford F150",
                    activity="entering",
                )
            ],
        ),
        Frame(
            frame_id=3,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 0, 1, 0),
                zone="main gate",
                altitude_m=14.0,
                speed_mps=0.5,
                battery_pct=42.0,
            ),
            caption="Person loitering at main gate at 00:01.",
            detections=[
                Detection(
                    label="person",
                    description="person in dark hoodie",
                    activity="loitering",
                )
            ],
        ),
        Frame(
            frame_id=4,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 0, 2, 0),
                zone="main gate",
                altitude_m=14.0,
                speed_mps=0.5,
                battery_pct=36.0,
            ),
            caption="Person still loitering near main gate.",
            detections=[
                Detection(
                    label="person",
                    description="person in dark hoodie",
                    activity="loitering",
                )
            ],
        ),
        Frame(
            frame_id=5,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 0, 3, 0),
                zone="main gate",
                altitude_m=14.0,
                speed_mps=0.5,
                battery_pct=29.0,
            ),
            caption="Person remains loitering at main gate.",
            detections=[
                Detection(
                    label="person",
                    description="person in dark hoodie",
                    activity="loitering",
                )
            ],
        ),
        Frame(
            frame_id=6,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 0, 5, 0),
                zone="north perimeter",
                altitude_m=12.0,
                speed_mps=6.5,
                battery_pct=18.0,
            ),
            caption="Perimeter breach detected at north perimeter; battery low.",
            detections=[
                Detection(
                    label="person",
                    description="intruder scaling fence",
                    activity="breach",
                )
            ],
        ),
        Frame(
            frame_id=7,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 0, 6, 0),
                zone="north perimeter",
                altitude_m=12.0,
                speed_mps=7.0,
                battery_pct=12.0,
            ),
            caption="Drone tracking intruder; battery critically low.",
            detections=[
                Detection(
                    label="person",
                    description="intruder scaling fence",
                    activity="running",
                )
            ],
        ),
    ]


def generate_scenario(
    scenario: Literal["daily", "emergency"] | str = "daily",
) -> list[Frame]:
    """Generate a list of Frame objects for the requested patrol scenario."""
    key = scenario.strip().lower()
    if key == "daily":
        return _make_daily_frames()
    if key == "emergency":
        return _make_emergency_frames()
    raise ValueError(f"Unknown scenario '{scenario}'. Expected 'daily' or 'emergency'.")


def generate_benchmark_frames(n: int) -> list[Frame]:
    """Generate n synthetic Frame objects for indexing and query benchmarking."""
    if n < 0:
        raise ValueError("n must be non-negative")

    zones = ["main gate", "garage", "driveway", "north perimeter", "courtyard"]
    catalog = [
        ("truck", "blue Ford F150", "entering"),
        ("person", "security guard", "patrolling"),
        ("van", "white delivery van", "parked"),
        ("car", "silver sedan", "passing"),
        ("person", "visitor", "walking"),
    ]
    start = datetime(2026, 12, 2, 8, 0, 0)
    frames: list[Frame] = []

    for i in range(n):
        zone = zones[i % len(zones)]
        label, desc, activity = catalog[i % len(catalog)]
        battery = max(10.0, 100.0 - (i % 90))
        frames.append(
            Frame(
                frame_id=i + 1,
                telemetry=Telemetry(
                    timestamp=start + timedelta(seconds=i * 10),
                    zone=zone,
                    altitude_m=15.0 + (i % 10),
                    speed_mps=3.0,
                    battery_pct=battery,
                ),
                caption=f"{desc.capitalize()} {activity} at {zone}.",
                detections=[
                    Detection(label=label, description=desc, activity=activity)
                ],
            )
        )
    return frames
