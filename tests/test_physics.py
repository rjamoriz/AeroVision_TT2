import math

import pytest

from aerovision import physics


def test_air_density_sea_level_dry():
    rho = physics.air_density(15.0, 0.0, 0.0)
    assert rho == pytest.approx(1.225, abs=0.002)


def test_air_density_decreases_with_altitude_heat_and_humidity():
    base = physics.air_density(20, 0, 0.5)
    assert physics.air_density(20, 1500, 0.5) < base
    assert physics.air_density(35, 0, 0.5) < base
    assert physics.air_density(20, 0, 1.0) < physics.air_density(20, 0, 0.0)


def test_air_density_validation():
    with pytest.raises(ValueError):
        physics.air_density(20, 0, 1.5)


def test_speed_for_power_inverts_power_required():
    cond = physics.RideConditions()
    v = physics.speed_for_power(200, 0.25, cond)
    assert physics.power_required(v, 0.25, cond) == pytest.approx(200, rel=1e-6)
    assert 9 < v < 11  # ~36-40 km/h, realistic for 200 W in TT position


def test_lower_cda_is_faster():
    t_hi = physics.time_for_distance(180_000, 180, 0.28)
    t_lo = physics.time_for_distance(180_000, 180, 0.24)
    assert t_lo < t_hi


def test_grade_and_headwind_slow_down():
    flat = physics.speed_for_power(200, 0.25)
    assert physics.speed_for_power(200, 0.25, physics.RideConditions(grade=0.03)) < flat
    assert physics.speed_for_power(200, 0.25, physics.RideConditions(headwind_ms=3)) < flat


def test_watts_saved_positive():
    assert physics.watts_saved(0.27, 0.25, 10.0) > 0


def test_invalid_inputs():
    with pytest.raises(ValueError):
        physics.speed_for_power(0, 0.25)
    with pytest.raises(ValueError):
        physics.speed_for_power(200, 0)
    with pytest.raises(ValueError):
        physics.RideConditions(total_mass_kg=0)


def test_format_duration():
    assert physics.format_duration(5 * 3600 + 2 * 60 + 3.4) == "5:02:03"
    assert physics.format_duration(59.6) == "0:01:00"
