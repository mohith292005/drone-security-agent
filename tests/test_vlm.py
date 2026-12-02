from datetime import datetime
from pathlib import Path

from drone_agent.models import Detection, Telemetry
from drone_agent.vlm import VLMCaptioner


def test_vlm_fallback_caption_and_frame(tmp_path: Path):
    img = tmp_path / "blue_ford_f150_garage.jpg"
    img.write_bytes(b"fake-image-bytes")

    captioner = VLMCaptioner(backend="fallback")
    assert captioner.active_backend == "fallback"

    caption = captioner.caption_image(img, zone="garage")
    assert "garage" in caption
    assert "blue ford f150 garage" in caption.lower()

    telemetry = Telemetry(timestamp=datetime(2026, 12, 2, 12, 0, 0), zone="garage")
    frame = captioner.frame_from_image(
        frame_id=1,
        image_path=img,
        telemetry=telemetry,
        detections=[Detection(label="truck", description="blue Ford F150")],
    )
    assert frame.frame_id == 1
    assert frame.telemetry.zone == "garage"
    assert len(frame.detections) == 1
