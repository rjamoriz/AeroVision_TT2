"""Command line interface: ``aerovision {predict,analyze,optimize,measure}``."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import List, Optional

from . import physics
from .frontal_area import Calibration
from .optimizer import DEFAULT_MIN_FIT_SCORE, RaceScenario, optimize, position_from_dict
from .session import load_session
from .sustainability import assess_session


CONDITION_DEFAULTS = {
    "mass": 85.0,
    "crr": 0.004,
    "temp": 20.0,
    "altitude": 0.0,
    "humidity": 0.5,
    "efficiency": 0.975,
}


def _add_conditions(p: argparse.ArgumentParser) -> None:
    p.add_argument("--mass", type=float, help="rider + bike mass in kg (default 85)")
    p.add_argument("--crr", type=float, help="rolling resistance coefficient (default 0.004)")
    p.add_argument("--temp", type=float, help="air temperature in deg C (default 20)")
    p.add_argument("--altitude", type=float, help="course altitude in m (default 0)")
    p.add_argument("--humidity", type=float, help="relative humidity 0-1 (default 0.5)")
    p.add_argument("--efficiency", type=float, help="drivetrain efficiency (default 0.975)")


def _conditions(args: argparse.Namespace, race: Optional[dict] = None) -> physics.RideConditions:
    """Command-line values override the config ``race`` section, which overrides defaults."""
    race = race or {}
    v = {}
    for key, default in CONDITION_DEFAULTS.items():
        cli = getattr(args, key)
        v[key] = float(cli if cli is not None else race.get(key, default))
    rho = physics.air_density(v["temp"], v["altitude"], v["humidity"])
    return physics.RideConditions(
        total_mass_kg=v["mass"], crr=v["crr"], drivetrain_efficiency=v["efficiency"], rho=rho
    )


def _kmh(v: float) -> float:
    return v * 3.6


def cmd_predict(args: argparse.Namespace) -> int:
    cond = _conditions(args)
    v = physics.speed_for_power(args.power, args.cda, cond)
    t = args.distance * 1000.0 / v
    print(f"Air density: {cond.rho:.3f} kg/m^3")
    print(f"Speed:       {_kmh(v):.2f} km/h")
    print(f"Time for {args.distance:g} km: {physics.format_duration(t)}")
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    session = load_session(args.session)
    a = assess_session(session, target_area_m2=args.target_area)

    def fmt(v, spec, unit=""):
        return "n/a" if v is None else f"{v:{spec}}{unit}"

    print(f"Session: {session.name} ({len(session)} samples, {physics.format_duration(a.duration_s)})")
    print(f"  Mean power:          {fmt(a.mean_power_w, '.0f', ' W')}")
    print(f"  Aerobic decoupling:  {fmt(a.decoupling_pct, '.1f', ' %')}")
    print(f"  Frontal area CV:     {fmt(a.area_cv_pct, '.1f', ' %')}")
    print(f"  Frontal area drift:  {fmt(a.area_drift_pct_per_hour, '+.1f', ' %/h')}")
    print(f"  Time in aero:        {fmt(None if a.time_in_aero is None else 100 * a.time_in_aero, '.0f', ' %')}")
    print(f"  Sustainability:      {fmt(a.score, '.0f', ' / 100')}")
    for issue in a.issues:
        print(f"  ! {issue}")
    return 0


def cmd_optimize(args: argparse.Namespace) -> int:
    with open(args.config, encoding="utf-8") as fh:
        cfg = json.load(fh)
    base_dir = os.path.dirname(os.path.abspath(args.config))
    race = cfg.get("race", {})
    power = args.power if args.power is not None else race.get("power_w", 180.0)
    scenario = RaceScenario(
        power_w=float(power),
        distance_m=float(race.get("distance_km", 180.0)) * 1000.0,
        recovery_cda=float(race.get("recovery_cda", 0.32)),
        conditions=_conditions(args, race),
    )
    positions = [position_from_dict(p, cfg.get("baseline"), base_dir) for p in cfg["positions"]]
    results = optimize(positions, scenario, min_fit_score=args.min_fit_score)

    print(
        f"Ironman bike leg: {scenario.distance_m / 1000:g} km @ {scenario.power_w:.0f} W, "
        f"rho={scenario.conditions.rho:.3f}, recovery CdA={scenario.recovery_cda:.3f}"
    )
    header = f"{'#':>2} {'position':<20} {'CdA':>6} {'fit':>5} {'hold':>5} {'pwr':>5} {'aero km/h':>9} {'time':>8} {'delta':>8}"
    print(header)
    print("-" * len(header))
    for i, r in enumerate(results, 1):
        p = r.position
        fit = "-" if p.fit_score is None else f"{p.fit_score:.0f}"
        flag = "" if r.eligible else "  (fit below minimum)"
        print(
            f"{i:>2} {p.name:<20} {p.cda:>6.3f} {fit:>5} {100 * p.hold_fraction:>4.0f}% "
            f"{100 * p.power_fraction:>4.0f}% {_kmh(r.aero_speed_ms):>9.2f} "
            f"{physics.format_duration(r.time_s):>8} {'+' + physics.format_duration(r.delta_to_best_s):>8}{flag}"
        )
    best = results[0]
    print(f"\nRecommended position: {best.position.name}")
    for note in best.position.notes:
        print(f"  ! {note}")
    return 0


def cmd_measure(args: argparse.Namespace) -> int:  # pragma: no cover - requires a webcam
    from .capture import measure_frontal_area

    if args.ref_area is not None:
        cal = Calibration.from_reference_area(args.ref_pixels, args.ref_area)
    elif args.ref_length is not None:
        cal = Calibration.from_reference_length(args.ref_pixels, args.ref_length)
    else:
        raise SystemExit("provide --ref-area or --ref-length with --ref-pixels")
    measure_frontal_area(
        cal, args.output, camera_index=args.camera, duration_s=args.duration, preview=not args.no_preview
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aerovision", description="AeroVision TT - home aerodynamic lab for Ironman positioning"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("predict", help="speed and time for a given power and CdA")
    p.add_argument("--power", type=float, required=True, help="average power in W")
    p.add_argument("--cda", type=float, required=True, help="drag area in m^2")
    p.add_argument("--distance", type=float, default=180.0, help="distance in km (default 180)")
    _add_conditions(p)
    p.set_defaults(func=cmd_predict)

    p = sub.add_parser("analyze", help="sustainability analysis of a trainer session CSV")
    p.add_argument("session", help="session CSV file")
    p.add_argument("--target-area", type=float, default=None, help="aero frontal area target in m^2")
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("optimize", help="rank candidate positions by predicted 180 km bike split")
    p.add_argument("config", help="positions JSON file (see examples/positions.json)")
    p.add_argument("--power", type=float, default=None, help="override race power in W")
    p.add_argument("--min-fit-score", type=float, default=DEFAULT_MIN_FIT_SCORE)
    _add_conditions(p)
    p.set_defaults(func=cmd_optimize)

    p = sub.add_parser("measure", help="record frontal area from a frontal webcam (needs OpenCV)")
    p.add_argument("--output", required=True, help="output session CSV")
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--duration", type=float, default=600.0, help="seconds to record")
    p.add_argument("--ref-pixels", type=float, required=True, help="calibration object size in pixels")
    p.add_argument("--ref-area", type=float, help="calibration object area in m^2")
    p.add_argument("--ref-length", type=float, help="calibration object length in m")
    p.add_argument("--no-preview", action="store_true")
    p.set_defaults(func=cmd_measure)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, KeyError, OSError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
