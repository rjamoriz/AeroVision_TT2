"""Sustainability assessment of an aero position for a 180 km Ironman bike leg.

Two complementary views are combined:

* **Fit sustainability** - static joint angles compared to long-course fit
  ranges (hip closure, shoulder stack, neck extension...).
* **Session stability** - what actually happened while riding the position on
  the trainer: did the rider stay in it, fidget, drift upward, or show
  cardiovascular decoupling at constant power?

The default ranges are typical starting points from long-course bike-fit
practice; they are configurable because every athlete is different.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .biomechanics import PositionMetrics
from .session import Session

INF = float("inf")


@dataclass(frozen=True)
class Criterion:
    """Trapezoidal score: 1 inside [ideal_min, ideal_max], 0 outside [hard_min, hard_max]."""

    metric: str
    hard_min: float
    ideal_min: float
    ideal_max: float
    hard_max: float
    weight: float = 1.0
    advice_low: str = ""
    advice_high: str = ""

    def __post_init__(self) -> None:
        if not self.hard_min <= self.ideal_min <= self.ideal_max <= self.hard_max:
            raise ValueError(f"criterion {self.metric}: ranges must be ordered")
        if self.weight <= 0:
            raise ValueError("weight must be positive")

    def score(self, value: float) -> float:
        if self.ideal_min <= value <= self.ideal_max:
            return 1.0
        if value < self.ideal_min:
            if value <= self.hard_min:
                return 0.0
            return (value - self.hard_min) / (self.ideal_min - self.hard_min)
        if value >= self.hard_max:
            return 0.0
        return (self.hard_max - value) / (self.hard_max - self.ideal_max)


LONG_COURSE_CRITERIA: Tuple[Criterion, ...] = (
    Criterion(
        "hip_angle", 36, 46, 180, 180, weight=2.0,
        advice_low="Hip angle too closed: raise the pads, shorten the crank or move the saddle forward.",
    ),
    Criterion(
        "torso_angle", 0, 10, 90, 90, weight=1.0,
        advice_low="Very flat back: hard to hold for 180 km; raise the front end slightly.",
    ),
    Criterion(
        "shoulder_angle", 70, 85, 100, 115, weight=1.0,
        advice_low="Pads too far back: shoulders are over-stacked; move pads forward.",
        advice_high="Pads too far forward: load on shoulders/neck; move pads back.",
    ),
    Criterion(
        "elbow_angle", 70, 90, 115, 135, weight=0.5,
        advice_low="Elbows very bent: extend reach or lower the extensions.",
        advice_high="Arms too straight: shorten reach or raise extensions.",
    ),
    Criterion(
        "knee_extension", 130, 140, 150, 160, weight=1.0,
        advice_low="Knee too bent at the bottom of the stroke: raise the saddle.",
        advice_high="Knee over-extended: lower the saddle.",
    ),
    Criterion(
        "neck_extension", 0, 0, 35, 60, weight=1.5,
        advice_high="Large neck extension: raise the stack or use a helmet that lets the head drop.",
    ),
)


@dataclass
class FitAssessment:
    score: float  # 0-100
    components: Dict[str, float]
    issues: List[str] = field(default_factory=list)


def assess_fit(
    metrics: PositionMetrics, criteria: Sequence[Criterion] = LONG_COURSE_CRITERIA
) -> FitAssessment:
    """Score static joint angles against long-course ranges."""
    values = metrics.as_dict()
    components: Dict[str, float] = {}
    issues: List[str] = []
    total_w = 0.0
    total = 0.0
    for c in criteria:
        value = values[c.metric]
        s = c.score(value)
        components[c.metric] = s
        total += s * c.weight
        total_w += c.weight
        if s < 1.0:
            advice = c.advice_low if value < c.ideal_min else c.advice_high
            if advice:
                issues.append(f"{c.metric}={value:.1f}: {advice}")
    return FitAssessment(score=100.0 * total / total_w, components=components, issues=issues)


def linear_slope(points: Sequence[Tuple[float, float]]) -> float:
    """Least-squares slope of ``(x, y)`` points."""
    if len(points) < 2:
        raise ValueError("need at least two points")
    mx = statistics.fmean(p[0] for p in points)
    my = statistics.fmean(p[1] for p in points)
    sxx = sum((p[0] - mx) ** 2 for p in points)
    if sxx == 0:
        raise ValueError("x values are all identical")
    return sum((p[0] - mx) * (p[1] - my) for p in points) / sxx


def aerobic_decoupling(session: Session) -> Optional[float]:
    """Pw:HR decoupling in percent (first half vs second half).

    Positive values mean heart rate rose relative to power - a sign that the
    position (or effort) is not sustainable. Returns ``None`` without data.
    """
    pairs = [
        (s.time_s, s.power_w, s.heart_rate_bpm)
        for s in session.samples
        if s.power_w is not None and s.heart_rate_bpm
    ]
    if len(pairs) < 4:
        return None
    mid_t = pairs[0][0] + (pairs[-1][0] - pairs[0][0]) / 2
    first = [p for p in pairs if p[0] <= mid_t]
    second = [p for p in pairs if p[0] > mid_t]
    if not first or not second:
        return None
    ef1 = statistics.fmean(p[1] for p in first) / statistics.fmean(p[2] for p in first)
    ef2 = statistics.fmean(p[1] for p in second) / statistics.fmean(p[2] for p in second)
    if ef1 == 0:
        return None
    return 100.0 * (ef1 - ef2) / ef1


def _ramp(value: float, good: float, bad: float) -> float:
    """1 at ``good``, 0 at ``bad``, linear in between (works in both directions)."""
    if good == bad:
        raise ValueError("good and bad must differ")
    t = (value - bad) / (good - bad)
    return max(0.0, min(1.0, t))


@dataclass
class SessionAssessment:
    duration_s: float
    mean_power_w: Optional[float]
    decoupling_pct: Optional[float]
    area_cv_pct: Optional[float]
    area_drift_pct_per_hour: Optional[float]
    time_in_aero: Optional[float]
    score: Optional[float]  # 0-100, None when nothing could be assessed
    issues: List[str] = field(default_factory=list)


def assess_session(
    session: Session,
    target_area_m2: Optional[float] = None,
    area_tolerance: float = 0.05,
    target_torso_deg: Optional[float] = None,
    torso_tolerance_deg: float = 8.0,
) -> SessionAssessment:
    """Assess how well a position was held during a trainer session.

    A sample counts as "in aero" when its frontal area is within
    ``area_tolerance`` of the target (default: session median), or - if no
    area is available - when its torso angle is within
    ``torso_tolerance_deg`` of the target torso angle.
    """
    issues: List[str] = []
    parts: List[Tuple[float, float]] = []  # (score, weight)

    powers = [p for _, p in session.series("power_w")]
    mean_power = statistics.fmean(powers) if powers else None

    decoupling = aerobic_decoupling(session)
    if decoupling is not None:
        parts.append((_ramp(decoupling, 3.0, 10.0), 1.5))
        if decoupling > 5.0:
            issues.append(
                f"Aerobic decoupling {decoupling:.1f}% (>5%): the position or effort is costing physiologically."
            )

    areas = session.series("frontal_area_m2")
    cv = drift = None
    in_aero: Optional[float] = None
    if len(areas) >= 2:
        values = [a for _, a in areas]
        mean_a = statistics.fmean(values)
        cv = 100.0 * statistics.pstdev(values) / mean_a
        parts.append((_ramp(cv, 3.0, 12.0), 1.0))
        if cv > 6.0:
            issues.append(f"Frontal area varies {cv:.1f}% (fidgeting / unstable upper body).")
        try:
            slope = linear_slope(areas)  # m^2 per second
            drift = 100.0 * slope * 3600.0 / mean_a
            parts.append((_ramp(drift, 2.0, 10.0), 1.0))
            if drift > 5.0:
                issues.append(f"Frontal area creeping up {drift:.1f}%/h: rider is gradually sitting up.")
        except ValueError:
            drift = None
        target = target_area_m2 if target_area_m2 is not None else statistics.median(values)
        in_aero = sum(1 for v in values if v <= target * (1 + area_tolerance)) / len(values)
    else:
        torso = session.series("torso_angle_deg")
        if torso:
            values = [t for _, t in torso]
            target = target_torso_deg if target_torso_deg is not None else statistics.median(values)
            in_aero = sum(1 for v in values if v <= target + torso_tolerance_deg) / len(values)

    if in_aero is not None:
        parts.append((_ramp(in_aero, 0.95, 0.6), 2.0))
        if in_aero < 0.85:
            issues.append(f"Only {100 * in_aero:.0f}% of the session spent in the aero position.")

    score = None
    if parts:
        score = 100.0 * sum(s * w for s, w in parts) / sum(w for _, w in parts)

    return SessionAssessment(
        duration_s=session.duration_s,
        mean_power_w=mean_power,
        decoupling_pct=decoupling,
        area_cv_pct=cv,
        area_drift_pct_per_hour=drift,
        time_in_aero=in_aero,
        score=score,
        issues=issues,
    )
