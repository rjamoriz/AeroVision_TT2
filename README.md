# AeroVision_TT2
AeroVision TT — Computer Vision &amp; Aerodynamic Optimization Platform I propose developing AeroVision TT, a scientific software platform for measuring, analysing and optimizing your aerodynamic position on a time-trial bicycle using a conventional webcam, computer vision, biomechanical analysis and, eventually, CFD simulations.

## Cyclist–Bicycle Aerodynamic Optimization System

The goal is a **low-cost home aerodynamic laboratory** that you use while riding your
Specialized Transition on an indoor trainer. It is not about the lowest frontal area: it is about
finding the **fastest position you can actually sustain for the 180 km Ironman bike leg**.

Each candidate position is evaluated on three axes and ranked by its predicted bike split:

| Axis | How it is measured | Module |
|------|--------------------|--------|
| Aerodynamics (CdA) | Frontal webcam silhouette → frontal area (m²) → CdA (scaled from a baseline with known CdA, or area × Cd) | `aerovision.frontal_area`, `aerovision.capture` |
| Biomechanics / fit | Side webcam pose (MediaPipe) → hip, torso, shoulder, elbow, knee and neck angles scored against long-course ranges | `aerovision.biomechanics`, `aerovision.sustainability` |
| Sustainability | Trainer session: time in aero, frontal-area variability and upward drift, Pw:HR aerobic decoupling | `aerovision.session`, `aerovision.sustainability` |
| Race outcome | Power model (air density, Crr, mass, drivetrain) → 180 km time, accounting for the share of the race the position is held and any power lost | `aerovision.physics`, `aerovision.optimizer` |

### Home lab setup

1. **Trainer**: smart trainer or power meter recording power, heart rate and cadence (export to CSV).
2. **Frontal camera**: webcam straight in front of the bike at hip height, as far away as possible.
   Plain background behind the rider helps segmentation.
3. **Side camera** (optional): webcam perpendicular to the bike, showing the whole rider.
4. **Calibration**: hold an object of known size (e.g. A3 sheet = 0.1247 m², or a 1 m ruler) in the
   bike's centre plane and note its size in pixels.
5. **Baseline CdA** (recommended): one outdoor field test (e.g. Chung virtual-elevation method) in a
   reference position. All other positions are then scaled from it, which removes most of the
   uncertainty of assuming a drag coefficient.

### Install

```bash
pip install -e .            # analysis core (stdlib only)
pip install -e .[vision]    # + OpenCV / MediaPipe for webcam capture
pip install -e .[dev]       # + pytest
```

### Usage

```bash
# Record frontal area for 20 minutes (background is captured first, without the rider)
aerovision measure --output session.csv --ref-pixels 41000 --ref-area 0.1247 --duration 1200

# Merge trainer columns (power_w, heart_rate_bpm, cadence_rpm) into the CSV, then:
aerovision analyze examples/session_aggressive.csv

# Race prediction for a single CdA
aerovision predict --power 185 --cda 0.25 --temp 24 --mass 84

# Rank candidate positions for the Ironman bike leg
aerovision optimize examples/positions.json
```

Session CSV columns: `time_s, power_w, heart_rate_bpm, cadence_rpm, frontal_area_m2, torso_angle_deg`
(all but `time_s` optional). See `examples/positions.json` for the position configuration
(`cda` or `frontal_area_m2`, optional `metrics`, `session_csv`, `hold_fraction`, `power_fraction`).

Example output — the lowest-CdA position is **not** recommended because it cannot be held and
costs power:

```
 # position                CdA   fit  hold   pwr aero km/h     time    delta
 1 moderate-high-hands   0.248   100   95%  100%     35.84  5:02:34 +0:00:00
 2 baseline              0.255   100   95%  100%     35.53  5:05:03 +0:02:29
 3 aggressive-low        0.237    69   70%   96%     35.76  5:10:38 +0:08:04
```

### Suggested protocol

1. Measure the baseline position (frontal area + field-test CdA + side-view angles).
2. For each change (pad height/width, extension angle, saddle, helmet, head position), ride
   10–20 min at Ironman power and record frontal area and side keypoints.
3. Shortlist the positions with the best CdA and fit score; ride each for 60–90 min (and later 3–4 h)
   at race power to measure time in aero, drift and decoupling. Measure `power_fraction` as power at
   equal heart rate relative to your most open position.
4. Run `aerovision optimize` and validate the winner outdoors.

### Limitations

Frontal area from a single camera ignores depth and perspective; CdA from area assumes a constant
drag coefficient between similar positions. The hold-fraction heuristic and fit ranges are
starting points — replace them with your own long-ride measurements. A future step is CFD on a
3-D scan of the chosen position.

### Tests

```bash
python -m pytest
```
