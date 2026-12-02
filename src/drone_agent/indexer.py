"""SQLite + FTS5 indexer for drone frames, telemetry, and detections."""

import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterable

from drone_agent.models import Detection, Frame, Telemetry


def _sanitize_fts_query(text: str) -> str:
    """Convert user search text into a safe FTS5 AND query."""
    tokens = re.findall(r"[A-Za-z0-9_]+", text)
    if not tokens:
        return ""
    return " AND ".join(f'"{token}"' for token in tokens)


class FrameIndexer:
    """Stores Frame objects in SQLite with an FTS5 full-text search index."""

    def __init__(self, db_path: str | Path = ":memory:") -> None:
        """Open the SQLite database and ensure tables and FTS5 index exist."""
        self.db_path = str(db_path)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS frames (
                    frame_id INTEGER PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    zone TEXT NOT NULL,
                    caption TEXT NOT NULL,
                    detections_json TEXT NOT NULL,
                    telemetry_json TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS frames_fts USING fts5(
                    frame_id UNINDEXED,
                    zone,
                    caption,
                    detections_text
                )
                """
            )

    def _row_to_frame(self, row: sqlite3.Row) -> Frame:
        telemetry = Telemetry.model_validate_json(row["telemetry_json"])
        raw_detections = json.loads(row["detections_json"])
        detections = [Detection.model_validate(d) for d in raw_detections]
        return Frame(
            frame_id=row["frame_id"],
            telemetry=telemetry,
            caption=row["caption"],
            detections=detections,
        )

    def _insert_frame_rows(self, frame: Frame) -> None:
        ts = frame.telemetry.timestamp.isoformat()
        detections_json = json.dumps([d.model_dump() for d in frame.detections])
        telemetry_json = frame.telemetry.model_dump_json()
        detections_text = " ".join(
            f"{d.label} {d.description} {d.activity or ''}".strip()
            for d in frame.detections
        )
        self._conn.execute(
            """
            INSERT OR REPLACE INTO frames (
                frame_id, timestamp, zone, caption, detections_json, telemetry_json
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                frame.frame_id,
                ts,
                frame.telemetry.zone,
                frame.caption,
                detections_json,
                telemetry_json,
            ),
        )
        self._conn.execute(
            "DELETE FROM frames_fts WHERE frame_id = ?",
            (frame.frame_id,),
        )
        self._conn.execute(
            """
            INSERT INTO frames_fts (frame_id, zone, caption, detections_text)
            VALUES (?, ?, ?, ?)
            """,
            (frame.frame_id, frame.telemetry.zone, frame.caption, detections_text),
        )

    def add_frame(self, frame: Frame) -> None:
        """Index a single Frame into SQLite and FTS5."""
        with self._conn:
            self._insert_frame_rows(frame)

    def add_frames(self, frames: Iterable[Frame]) -> None:
        """Index multiple Frame objects in a single transaction."""
        with self._conn:
            for frame in frames:
                self._insert_frame_rows(frame)

    def query_by_object(self, text: str) -> list[Frame]:
        """Search frames matching text across captions, zones, and detections."""
        fts_query = _sanitize_fts_query(text)
        if not fts_query:
            return []
        rows = self._conn.execute(
            """
            SELECT f.*
            FROM frames f
            JOIN frames_fts fts ON f.frame_id = fts.frame_id
            WHERE frames_fts MATCH ?
            ORDER BY f.timestamp ASC, f.frame_id ASC
            """,
            (fts_query,),
        ).fetchall()
        return [self._row_to_frame(row) for row in rows]

    def query_by_time(
        self, start: datetime | str, end: datetime | str
    ) -> list[Frame]:
        """Return frames whose timestamp falls within [start, end] inclusive."""
        start_iso = start.isoformat() if isinstance(start, datetime) else start
        end_iso = end.isoformat() if isinstance(end, datetime) else end
        rows = self._conn.execute(
            """
            SELECT *
            FROM frames
            WHERE timestamp BETWEEN ? AND ?
            ORDER BY timestamp ASC, frame_id ASC
            """,
            (start_iso, end_iso),
        ).fetchall()
        return [self._row_to_frame(row) for row in rows]

    def list_objects(self) -> list[str]:
        """Return sorted unique object descriptions seen across all indexed frames."""
        rows = self._conn.execute("SELECT detections_json FROM frames").fetchall()
        seen: set[str] = set()
        for row in rows:
            for det in json.loads(row["detections_json"]):
                name = (det.get("description") or det.get("label") or "").strip()
                if name:
                    seen.add(name)
        return sorted(seen)

    def all_frames(self) -> list[Frame]:
        """Return all indexed frames ordered chronologically."""
        rows = self._conn.execute(
            "SELECT * FROM frames ORDER BY timestamp ASC, frame_id ASC"
        ).fetchall()
        return [self._row_to_frame(row) for row in rows]

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        self._conn.close()

    def __enter__(self) -> "FrameIndexer":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
