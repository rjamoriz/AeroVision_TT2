"""Cycling power / speed model used to translate aerodynamics into race time.

The model is the classic steady-state road-cycling power equation::

    P * eta = 0.5 * rho * CdA * v_air**2 * v  +  Crr * m * g * cos(theta) * v
              + m * g * sin(theta) * v

where ``v_air = v + headwind``. All units are SI unless stated otherwise.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

G = 9.80665
R_DRY_AIR = 287.058  # J/(kg*K)
R_WATER_VAPOUR = 461.495  # J/(kg*K)

IRONMAN_BIKE_DISTANCE_M = 180_000.0


def pressure_at_altitude(altitude_m: float) -> float:
    """Standard-atmosphere barometric pressure (Pa) at ``altitude_m``."""
    return 101_325.0 * (1.0 - 2.25577e-5 * altitude_m) ** 5.25588


def air_density(
    temperature_c: float = 20.0,
    altitude_m: float = 0.0,
    relative_humidity: float = 0.5,
    pressure_pa: float | None = None,
) -> float:
    """Humid-air density (kg/m^3).

    ``relative_humidity`` is a fraction between 0 and 1. If ``pressure_pa`` is
    given it overrides the standard-atmosphere pressure for ``altitude_m``.
    """
    if not 0.0 <= relative_humidity <= 1.0:
        raise ValueError("relative_humidity must be between 0 and 1")
    t_k = temperature_c + 273.15
    if t_k <= 0:
        raise ValueError("temperature below absolute zero")
    p = pressure_at_altitude(altitude_m) if pressure_pa is None else pressure_pa
    # Tetens saturation vapour pressure (Pa).
    p_sat = 610.78 * 10.0 ** (7.5 * temperature_c / (temperature_c + 237.3))
    p_v = relative_humidity * p_sat
    p_d = p - p_v
    return p_d / (R_DRY_AIR * t_k) + p_v / (R_WATER_VAPOUR * t_k)


@dataclass(frozen=True)
class RideConditions:
    """Rider, equipment and environment parameters for the power model."""

    total_mass_kg: float = 85.0  # rider + bike + bottles/nutrition
    crr: float = 0.004
    drivetrain_efficiency: float = 0.975
    rho: float = 1.2
    grade: float = 0.0  # rise/run, e.g. 0.02 for 2 %
    headwind_ms: float = 0.0

    def __post_init__(self) -> None:
        if self.total_mass_kg <= 0:
            raise ValueError("total_mass_kg must be positive")
        if not 0 < self.drivetrain_efficiency <= 1:
            raise ValueError("drivetrain_efficiency must be in (0, 1]")
        if self.rho <= 0:
            raise ValueError("rho must be positive")
        if self.crr < 0:
            raise ValueError("crr must be non-negative")


def power_required(speed_ms: float, cda: float, cond: RideConditions = RideConditions()) -> float:
    """Pedal power (W) needed to ride at ``speed_ms`` with drag area ``cda``."""
    theta = math.atan(cond.grade)
    v_air = speed_ms + cond.headwind_ms
    p_aero = 0.5 * cond.rho * cda * v_air * abs(v_air) * speed_ms
    p_roll = cond.crr * cond.total_mass_kg * G * math.cos(theta) * speed_ms
    p_grav = cond.total_mass_kg * G * math.sin(theta) * speed_ms
    return (p_aero + p_roll + p_grav) / cond.drivetrain_efficiency


def speed_for_power(power_w: float, cda: float, cond: RideConditions = RideConditions()) -> float:
    """Steady-state speed (m/s) produced by ``power_w`` (solved by bisection)."""
    if power_w <= 0:
        raise ValueError("power_w must be positive")
    if cda <= 0:
        raise ValueError("cda must be positive")
    lo, hi = 0.0, 40.0
    if power_required(hi, cda, cond) < power_w:
        raise ValueError("power too high for the model's speed range")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if power_required(mid, cda, cond) < power_w:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-9:
            break
    return 0.5 * (lo + hi)


def time_for_distance(
    distance_m: float, power_w: float, cda: float, cond: RideConditions = RideConditions()
) -> float:
    """Time (s) to cover ``distance_m`` at constant ``power_w``."""
    if distance_m <= 0:
        raise ValueError("distance_m must be positive")
    return distance_m / speed_for_power(power_w, cda, cond)


def watts_saved(
    cda_from: float, cda_to: float, speed_ms: float, cond: RideConditions = RideConditions()
) -> float:
    """Power saved (W) at ``speed_ms`` when reducing CdA from ``cda_from`` to ``cda_to``."""
    return power_required(speed_ms, cda_from, cond) - power_required(speed_ms, cda_to, cond)


def format_duration(seconds: float) -> str:
    """Format seconds as ``H:MM:SS``."""
    total = int(round(seconds))
    sign = "-" if total < 0 else ""
    total = abs(total)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{sign}{h}:{m:02d}:{s:02d}"
