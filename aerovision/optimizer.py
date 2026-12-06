"""Position optimisation for the Ironman bike leg.

The fastest position on paper is not the fastest position on race day: a
low CdA is worthless if it cannot be held for 180 km or if it costs power.
Each candidate position is therefore evaluated with

* its drag area (``cda``),
* the fraction of the race it can realistically be held (``hold_fraction``);
  the remainder is ridden at ``recovery_cda`` (sitting up / base bar),
* the fraction of the rider's power it allows (``power_fraction``), capturing
  e.g. power lost to a closed hip angle (measure it on the trainer at equal
  heart rate versus your most open position),

and positions are ranked by predicted bike-split time.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, replace
from typing import List, Mapping, Optional, Sequence

from . import physics
from .biomechanics import PositionMetrics
from .frontal_area import DEFAULT_TT_DRAG_COEFFICIENT, estimate_cda, scale_cda_from_baseline
from .session import load_session
from .sustainability import assess_fit, assess_session

DEFAULT_MIN_FIT_SCORE = 60.0


def estimate_hold_fraction(
    fit_score: Optional[float] = None,
    session_score: Optional[float] = None,
    time_in_aero: Optional[float] = None,
) -> float:
    """Heuristic estimate of the share of a 180 km leg spent in the position.

    Scores (0-100) map linearly onto 50-95 %; the most pessimistic available
    estimate wins. With no information an optimistic 95 % is assumed. Replace
    this with your own measured value once you have done long trainer rides.
    """
    estimates = [0.95]
    for score in (fit_score, session_score):
        if score is not None:
            estimates.append(0.5 + 0.45 * max(0.0, min(100.0, score)) / 100.0)
    if time_in_aero is not None:
        estimates.append(max(0.0, min(1.0, time_in_aero)))
    return min(estimates)


@dataclass(frozen=True)
class Position:
    name: str
    cda: float
    hold_fraction: float = 0.95
    power_fraction: float = 1.0
    fit_score: Optional[float] = None
    session_score: Optional[float] = None
    frontal_area_m2: Optional[float] = None
    notes: Sequence[str] = ()

    def __post_init__(self) -> None:
        if self.cda <= 0:
            raise ValueError(f"{self.name}: cda must be positive")
        if not 0.0 <= self.hold_fraction <= 1.0:
            raise ValueError(f"{self.name}: hold_fraction must be between 0 and 1")
        if not 0.0 < self.power_fraction <= 1.5:
            raise ValueError(f"{self.name}: power_fraction must be in (0, 1.5]")


@dataclass(frozen=True)
class RaceScenario:
    power_w: float = 180.0
    distance_m: float = physics.IRONMAN_BIKE_DISTANCE_M
    recovery_cda: float = 0.32
    conditions: physics.RideConditions = field(default_factory=physics.RideConditions)

    def __post_init__(self) -> None:
        if self.power_w <= 0 or self.distance_m <= 0 or self.recovery_cda <= 0:
            raise ValueError("power_w, distance_m and recovery_cda must be positive")


@dataclass(frozen=True)
class PositionResult:
    position: Position
    time_s: float
    average_speed_ms: float
    aero_speed_ms: float
    eligible: bool
    delta_to_best_s: float = 0.0


def predict(position: Position, scenario: RaceScenario) -> PositionResult:
    """Predicted bike-split for a single position."""
    power = scenario.power_w * position.power_fraction
    d_aero = scenario.distance_m * position.hold_fraction
    d_rec = scenario.distance_m - d_aero
    v_aero = physics.speed_for_power(power, position.cda, scenario.conditions)
    time = d_aero / v_aero
    if d_rec > 0:
        time += d_rec / physics.speed_for_power(power, scenario.recovery_cda, scenario.conditions)
    return PositionResult(
        position=position,
        time_s=time,
        average_speed_ms=scenario.distance_m / time,
        aero_speed_ms=v_aero,
        eligible=True,
    )


def optimize(
    positions: Sequence[Position],
    scenario: RaceScenario,
    min_fit_score: float = DEFAULT_MIN_FIT_SCORE,
) -> List[PositionResult]:
    """Rank positions by predicted time; ineligible ones (poor fit) go last.

    The first element of the returned list is the recommended position.
    """
    if not positions:
        raise ValueError("no positions to optimise")
    results = []
    for p in positions:
        r = predict(p, scenario)
        eligible = p.fit_score is None or p.fit_score >= min_fit_score
        results.append(replace(r, eligible=eligible))
    results.sort(key=lambda r: (not r.eligible, r.time_s))
    best = results[0].time_s
    return [replace(r, delta_to_best_s=r.time_s - best) for r in results]


def position_from_dict(
    data: Mapping,
    baseline: Optional[Mapping] = None,
    base_dir: str = ".",
) -> Position:
    """Build a :class:`Position` from a JSON-like mapping.

    Keys: ``name``, either ``cda`` or ``frontal_area_m2`` (scaled from the
    ``baseline`` ``{"frontal_area_m2", "cda"}`` if given, otherwise multiplied
    by ``drag_coefficient``), optional ``metrics`` (joint angles, see
    :class:`PositionMetrics`), optional ``session_csv`` (path relative to
    ``base_dir``), and optional overrides ``hold_fraction`` /
    ``power_fraction``.
    """
    name = str(data.get("name", "position"))
    area = data.get("frontal_area_m2")
    if data.get("cda") is not None:
        cda = float(data["cda"])
    elif area is not None:
        if baseline:
            cda = scale_cda_from_baseline(
                float(area), float(baseline["frontal_area_m2"]), float(baseline["cda"])
            )
        else:
            cda = estimate_cda(float(area), float(data.get("drag_coefficient", DEFAULT_TT_DRAG_COEFFICIENT)))
    else:
        raise ValueError(f"{name}: provide 'cda' or 'frontal_area_m2'")

    notes: List[str] = []
    fit_score = None
    if data.get("metrics"):
        fit = assess_fit(PositionMetrics(**{k: float(v) for k, v in data["metrics"].items()}))
        fit_score = fit.score
        notes.extend(fit.issues)

    session_score = time_in_aero = None
    if data.get("session_csv"):
        path = data["session_csv"]
        if not os.path.isabs(path):
            path = os.path.join(base_dir, path)
        sa = assess_session(load_session(path))
        session_score, time_in_aero = sa.score, sa.time_in_aero
        notes.extend(sa.issues)

    hold = data.get("hold_fraction")
    if hold is None:
        hold = estimate_hold_fraction(fit_score, session_score, time_in_aero)

    return Position(
        name=name,
        cda=cda,
        hold_fraction=float(hold),
        power_fraction=float(data.get("power_fraction", 1.0)),
        fit_score=fit_score,
        session_score=session_score,
        frontal_area_m2=None if area is None else float(area),
        notes=tuple(notes),
    )
