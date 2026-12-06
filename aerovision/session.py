"""Indoor-trainer session data: power/HR/cadence plus camera-derived metrics.

A session CSV has a header row and one sample per row. Recognised columns
(all optional except ``time_s``)::

    time_s, power_w, heart_rate_bpm, cadence_rpm, frontal_area_m2, torso_angle_deg

Trainer data can be exported from most apps (Zwift, TrainerRoad, Garmin .fit
converted to CSV) and merged with the per-second camera output produced by
``aerovision measure``.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from typing import Iterable, List, Optional, TextIO

COLUMNS = {
    "time_s": "time_s",
    "power_w": "power_w",
    "heart_rate_bpm": "heart_rate_bpm",
    "cadence_rpm": "cadence_rpm",
    "frontal_area_m2": "frontal_area_m2",
    "torso_angle_deg": "torso_angle_deg",
}


@dataclass(frozen=True)
class Sample:
    time_s: float
    power_w: Optional[float] = None
    heart_rate_bpm: Optional[float] = None
    cadence_rpm: Optional[float] = None
    frontal_area_m2: Optional[float] = None
    torso_angle_deg: Optional[float] = None


@dataclass
class Session:
    samples: List[Sample] = field(default_factory=list)
    name: str = "session"

    def __post_init__(self) -> None:
        self.samples = sorted(self.samples, key=lambda s: s.time_s)

    def __len__(self) -> int:
        return len(self.samples)

    @property
    def duration_s(self) -> float:
        if len(self.samples) < 2:
            return 0.0
        return self.samples[-1].time_s - self.samples[0].time_s

    def series(self, attr: str) -> List[tuple]:
        """``(time_s, value)`` pairs for samples where ``attr`` is present."""
        return [(s.time_s, getattr(s, attr)) for s in self.samples if getattr(s, attr) is not None]


def _parse(value: Optional[str]) -> Optional[float]:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    return float(value)


def read_session_csv(stream: TextIO, name: str = "session") -> Session:
    """Parse a session CSV from an open text stream."""
    reader = csv.DictReader(stream)
    if reader.fieldnames is None or "time_s" not in [f.strip() for f in reader.fieldnames]:
        raise ValueError("session CSV must contain a 'time_s' column")
    samples = []
    for line_no, row in enumerate(reader, start=2):
        row = {(k or "").strip(): v for k, v in row.items()}
        try:
            values = {attr: _parse(row.get(col)) for attr, col in COLUMNS.items()}
        except ValueError as exc:
            raise ValueError(f"invalid number on line {line_no}: {exc}") from exc
        if values["time_s"] is None:
            raise ValueError(f"missing time_s on line {line_no}")
        samples.append(Sample(**values))
    return Session(samples, name=name)


def load_session(path: str) -> Session:
    """Load a session CSV from ``path``."""
    with open(path, newline="", encoding="utf-8") as fh:
        return read_session_csv(fh, name=path)


def write_session_csv(stream: TextIO, samples: Iterable[Sample]) -> None:
    """Write samples in the session CSV format."""
    writer = csv.writer(stream)
    writer.writerow(list(COLUMNS.values()))
    for s in samples:
        writer.writerow(["" if getattr(s, a) is None else getattr(s, a) for a in COLUMNS])
