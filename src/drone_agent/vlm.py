"""Optional Vision-Language Model (VLM) captioner with offline fallback."""

import os
from pathlib import Path
from typing import Any

from drone_agent.models import Detection, Frame, Telemetry


class VLMCaptioner:
    """Captions drone camera frames using Hugging Face BLIP when available, or an offline fallback."""

    def __init__(
        self,
        model_name: str | None = None,
        backend: str | None = None,
    ) -> None:
        self.model_name = model_name or os.getenv(
            "BLIP_MODEL", "Salesforce/blip-image-captioning-base"
        )
        self.backend = (backend or os.getenv("VLM_BACKEND", "auto")).strip().lower()
        self._processor: Any = None
        self._model: Any = None
        self._active_backend = "fallback"

        if self.backend in {"auto", "blip"}:
            self._try_load_blip()

    def _try_load_blip(self) -> None:
        try:
            from transformers import BlipForConditionalGeneration, BlipProcessor  # type: ignore

            self._processor = BlipProcessor.from_pretrained(self.model_name)
            self._model = BlipForConditionalGeneration.from_pretrained(self.model_name)
            self._active_backend = "blip"
        except Exception:
            self._processor = None
            self._model = None
            self._active_backend = "fallback"

    @property
    def active_backend(self) -> str:
        """Return the active captioning backend ('blip' or 'fallback')."""
        return self._active_backend

    def caption_image(self, image_path: str | Path, zone: str = "unknown") -> str:
        """Generate a descriptive caption for an image file."""
        path = Path(image_path)
        if self._active_backend == "blip" and self._processor is not None and self._model is not None:
            from PIL import Image  # type: ignore

            image = Image.open(path).convert("RGB")
            inputs = self._processor(image, return_tensors="pt")
            out = self._model.generate(**inputs, max_new_tokens=30)
            return str(self._processor.decode(out[0], skip_special_tokens=True)).strip()

        stem = path.stem.replace("_", " ").replace("-", " ").strip() or "patrol scene"
        return f"Simulated VLM caption at {zone}: {stem}."

    def frame_from_image(
        self,
        frame_id: int,
        image_path: str | Path,
        telemetry: Telemetry,
        detections: list[Detection] | None = None,
    ) -> Frame:
        """Build a Frame object from an image path and synchronized telemetry."""
        caption = self.caption_image(image_path, zone=telemetry.zone)
        return Frame(
            frame_id=frame_id,
            telemetry=telemetry,
            caption=caption,
            detections=detections or [],
        )
