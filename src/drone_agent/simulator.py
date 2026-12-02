"""Synthetic drone patrol scenario and benchmark frame generators."""

from datetime import datetime, timedelta
from typing import Literal

from drone_agent.models import Detection, Frame, Telemetry


def _make_daily_frames() -> list[Frame]:
    """Build a 24-hour daily patrol scenario (22 frames) with quiet stretches and alerts."""
    return [
        Frame(
            frame_id=1,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 6, 0, 0),
                zone="main gate",
                altitude_m=20.0,
                speed_mps=4.0,
                battery_pct=98.0,
            ),
            caption="Dawn patrol over main gate; all clear.",
            detections=[],
        ),
        Frame(
            frame_id=2,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 7, 15, 0),
                zone="north perimeter",
                altitude_m=22.0,
                speed_mps=4.5,
                battery_pct=95.0,
            ),
            caption="Morning sweep along north perimeter; fence intact.",
            detections=[],
        ),
        Frame(
            frame_id=3,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 8, 30, 0),
                zone="driveway",
                altitude_m=18.0,
                speed_mps=5.0,
                battery_pct=92.0,
            ),
            caption="White delivery van arriving on driveway.",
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
                timestamp=datetime(2026, 12, 2, 9, 45, 0),
                zone="courtyard",
                altitude_m=19.0,
                speed_mps=3.5,
                battery_pct=89.0,
            ),
            caption="Mid-morning check over courtyard; no activity.",
            detections=[],
        ),
        Frame(
            frame_id=5,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 11, 0, 0),
                zone="east perimeter",
                altitude_m=21.0,
                speed_mps=4.0,
                battery_pct=86.0,
            ),
            caption="East perimeter clear.",
            detections=[],
        ),
        Frame(
            frame_id=6,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 12, 0, 0),
                zone="garage",
                altitude_m=15.0,
                speed_mps=2.0,
                battery_pct=83.0,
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
        # Midday quiet no-alert stretch
        Frame(
            frame_id=7,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 12, 30, 0),
                zone="main gate",
                altitude_m=20.0,
                speed_mps=4.0,
                battery_pct=80.0,
            ),
            caption="Midday check at main gate; all clear.",
            detections=[],
        ),
        Frame(
            frame_id=8,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 13, 15, 0),
                zone="north perimeter",
                altitude_m=22.0,
                speed_mps=4.5,
                battery_pct=78.0,
            ),
            caption="Quiet midday patrol along north perimeter.",
            detections=[],
        ),
        Frame(
            frame_id=9,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 14, 0, 0),
                zone="courtyard",
                altitude_m=18.0,
                speed_mps=3.5,
                battery_pct=75.0,
            ),
            caption="Courtyard quiet at early afternoon.",
            detections=[],
        ),
        Frame(
            frame_id=10,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 14, 45, 0),
                zone="driveway",
                altitude_m=19.0,
                speed_mps=4.0,
                battery_pct=72.0,
            ),
            caption="Driveway clear; no vehicles present.",
            detections=[],
        ),
        Frame(
            frame_id=11,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 15, 30, 0),
                zone="east perimeter",
                altitude_m=21.0,
                speed_mps=4.0,
                battery_pct=69.0,
            ),
            caption="Afternoon sweep of east perimeter; all clear.",
            detections=[],
        ),
        Frame(
            frame_id=12,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 16, 30, 0),
                zone="garage",
                altitude_m=15.0,
                speed_mps=2.5,
                battery_pct=66.0,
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
            frame_id=13,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 18, 0, 0),
                zone="north perimeter",
                altitude_m=22.0,
                speed_mps=4.0,
                battery_pct=62.0,
            ),
            caption="Dusk sweep along north perimeter; no activity.",
            detections=[],
        ),
        Frame(
            frame_id=14,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 19, 30, 0),
                zone="courtyard",
                altitude_m=18.0,
                speed_mps=3.5,
                battery_pct=58.0,
            ),
            caption="Evening courtyard patrol; all clear.",
            detections=[],
        ),
        Frame(
            frame_id=15,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 21, 0, 0),
                zone="main gate",
                altitude_m=20.0,
                speed_mps=4.0,
                battery_pct=54.0,
            ),
            caption="Nightfall check at main gate; quiet.",
            detections=[],
        ),
        Frame(
            frame_id=16,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 2, 22, 30, 0),
                zone="east perimeter",
                altitude_m=21.0,
                speed_mps=4.0,
                battery_pct=50.0,
            ),
            caption="Late evening east perimeter sweep; clear.",
            detections=[],
        ),
        Frame(
            frame_id=17,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 0, 1, 0),
                zone="main gate",
                altitude_m=14.0,
                speed_mps=0.5,
                battery_pct=46.0,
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
            frame_id=18,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 0, 2, 0),
                zone="main gate",
                altitude_m=14.0,
                speed_mps=0.5,
                battery_pct=45.0,
            ),
            caption="Person still loitering at main gate.",
            detections=[
                Detection(
                    label="person",
                    description="person in dark hoodie",
                    activity="loitering",
                )
            ],
        ),
        Frame(
            frame_id=19,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 0, 3, 0),
                zone="main gate",
                altitude_m=14.0,
                speed_mps=0.5,
                battery_pct=44.0,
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
            frame_id=20,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 2, 0, 0),
                zone="north perimeter",
                altitude_m=22.0,
                speed_mps=4.0,
                battery_pct=40.0,
            ),
            caption="Late night north perimeter patrol; all clear.",
            detections=[],
        ),
        Frame(
            frame_id=21,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 4, 0, 0),
                zone="courtyard",
                altitude_m=19.0,
                speed_mps=3.5,
                battery_pct=37.0,
            ),
            caption="Pre-dawn courtyard sweep; quiet.",
            detections=[],
        ),
        Frame(
            frame_id=22,
            telemetry=Telemetry(
                timestamp=datetime(2026, 12, 3, 5, 30, 0),
                zone="main gate",
                altitude_m=20.0,
                speed_mps=4.0,
                battery_pct=35.0,
            ),
            caption="End of 24h patrol cycle at main gate; all clear.",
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
            caption="Perimeter breach detected at north perimeter.",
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
