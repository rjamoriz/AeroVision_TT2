# AeroVision TT — v1.2 development revision

Local webcam computer vision laboratory for the **combined cyclist–bicycle projected frontal area**, at nominal zero yaw. Python + OpenCV + browser dashboard. No account, external API, model weights, or GPU required. Python 3.10–3.12 recommended. An ordinary webcam (preferably 1080p or higher), indoor trainer, matte contrasting background, rigid metric reference and fixed camera support are required.

## Installation

Windows PowerShell (from extracted directory):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

macOS / Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Open http://localhost:8765 in a current desktop Chrome or Edge browser; grant camera access. If an external camera is preferred, choose it using browser camera settings before starting. Stop with Ctrl+C. Port override: `python app.py --port 8766`. Do not expose the server to the network. Single-user state is held in memory; camera images are not written to disk. Export CSV before reloading the page. A different browser or tab can overwrite the server-side background; use one tab only.

## Experimental protocol

1. Mount camera straight ahead of the bike, optical axis aligned with bicycle longitudinal axis and approximately at the vertical centre of the frontal silhouette. Keep sensor plane vertical. Use the longest practical working distance (try 4–6 m), avoid ultra-wide optics and use optical zoom if available. Frame the complete wheel and rider with generous margins. Lock focus, exposure and white balance via camera software if possible. Ensure a contrast-rich matte backdrop and diffuse lighting. Keep trainer fixed; avoid shadows, bystanders or moving objects.
2. Start camera. Capture empty scene with the trainer alone, before installing the bike. If the bike cannot be removed, a background containing it is NOT valid for total rider+bike area; move the bike, then restore it precisely. If removal moves the trainer, recapture. A wheel-on trainer may be easier than direct-drive for this protocol. Static trainer pixels are suppressed, but occlusion/shadow differences can cause errors. Keep reference out of the empty background.
3. Put a rigid ruler or bar with two clearly marked endpoints (e.g. 0.500 m apart) perpendicular to the optical axis near the representative rider depth. Click Freeze & mark reference, then the two endpoints. Remove the ruler. One scale is applied to the entire image: this is a planar approximation, not an orthographic or depth-corrected measurement.
4. Install bike if not already mounted. Examine foreground overlay. Adjust threshold and min component size to preserve narrow bike features and genuine holes between arms/legs. Closing is off by default. Optional ROI should contain the entire rider and bike; do not crop the tire to hide trainer artifacts. If the bike shares foreground colors with the background, change background or lighting. Inspect the mask against the camera view before every run.
5. Warm up on the trainer. Record 30–60 s in baseline position at steady power and cadence. Repeat at least three times, changing nothing in acquisition. Test individual position changes (head, shoulders, elbows, hands, torso). Return to baseline between trials; repeat in alternating order. Keep helmet, clothes, equipment, cadence and power constant. A candidate is only worth pursuing if improvement exceeds measured repeatability and is sustainable. Check visibility and steering on the road before adopting it.
6. Export position and frame CSV. First valid recording under each acquisition setup is reference. Changes to scale, background, segmentation or ROI start a new comparison group. Power, speed and assumed Cd are recorded per trial; matching them is necessary for power comparisons. Frame series are approximate 3–5 Hz depending on hardware, resolution and browser; sampling can alias the crank cycle. Avoid treating frame samples as independent replicates. Position trials use equally weighted accepted frames; irregular frame timing may bias dynamic averages. Check time stamps and repeat at different cadence / higher frame rate in future versions.

## Numerical model

`scale = reference_length_m / reference_pixel_distance`

`A_est = foreground_pixels * scale**2` (m²)

`CdA_est = A_est * Cd_assumed`

`P_aero = 0.5 * rho * CdA_est * (speed_kmh/3.6)**3` (still air)

`Cd_derived = independent_measured_CdA / A_est` (same configuration and yaw)

No drag coefficient is inferred from appearance alone. CdA estimate is conditional on an assumed Cd. Cd derived from measured CdA inherits uncertainty in both measurements. The combined mask counts visible union pixels once. Air density and assumed Cd defaults are illustrative. No rolling resistance, drivetrain loss, wind, gradient or acceleration is included.

### Measurement uncertainty

Perspective: for a pinhole camera, `s(z)=z/f`; using scale at depth `D` for an element at depth `D+dz` yields estimated/true area `D²/(D+dz)²`. At D=5 m and dz=±0.25 m, local area error is approximately −9.3% to +10.8%. Whole-silhouette bias depends on the distribution of depth and occlusion. Increasing distance reduces but does not eliminate error. A homography of a reference plane alone cannot correct object depth. No lens distortion calibration in v0.1. Validate with known planar shapes at several locations and depths. Test scale repeatability and compare masks with manually labelled ground truth. Report trial-level repeatability, not just frame SD. Small changes may be below error. Do not claim absolute accuracy before validation.

### Validation / future development

- Unit tests: `python -m unittest discover -s tests -v`.
- Calibrate intrinsic camera matrix and distortion with a checkerboard; validate independently on known areas.
- Add bicycle/rider semantic segmentation (e.g. prompted model or fine-tuning) with trainer exclusion, dataset and IoU/area-bias metrics.
- Add sequential side-view pose estimation with the same webcam first, then optional synchronized cameras for head/torso/hip angles; use depth or multi-view 3D for orthographic projection and yaw sweeps.
- Integrate FIT/power/speed and field CdA estimation (virtual elevation / controlled out-and-back). Validate with known conditions, repeatability, and wind measurement where possible.
- Use reconstructed geometry with OpenFOAM and measured calibration; optimize CdA, power, comfort and sustainability as a multiobjective problem. CFD requires mesh, boundary-condition and convergence validation.

## Project layout

- `app.py` local HTTP API, JPEG decode, fixed background reference and overlay.
- `engine.py` OpenCV binary mask, connected components, area and physics utilities.
- `index.html` webcam, calibration, acquisition, visualization and CSV export.
- `tests/test_engine.py` synthetic geometry and power regression tests.

## References

- Olds & Olive, *Methodological considerations in the determination of projected frontal area in cyclists*, 1999. https://pubmed.ncbi.nlm.nih.gov/10373042/
- Debraux et al., *Aerodynamic drag in cycling: methods of assessment*, 2011. https://pubmed.ncbi.nlm.nih.gov/21936289/
- *Estimating the projected frontal surface area of cyclists from images using a variational framework and statistical shape and appearance models*. https://doi.org/10.1177/1754337117705489
- Crouch et al., *Riding against the wind: a review of competition cycling aerodynamics*, 2017. https://doi.org/10.1007/s12283-017-0234-1
- *Field-measured drag area is a key correlate of level cycling time trial performance*. https://pmc.ncbi.nlm.nih.gov/articles/PMC4540006/

Status: experimental MVP. Synthetic numerical and HTTP tests run in development environment; real webcam, browser permission workflow and athlete measurements not yet validated.

## Docker and VS Code (v0.1.1 development bundle)

Install Docker Desktop (Windows WSL2 backend recommended) and VS Code with the Dev Containers extension. From the repository root:

```bash
docker compose build
docker compose up -d
docker compose ps
```

Open http://localhost:8765 in the **host browser**, allow camera access, and follow the experimental protocol. The API listens on all interfaces *inside* the container; Compose publishes only on host loopback. Keep it local and single-user. `docker compose logs -f` shows logs; `docker compose down` stops it. Background and current trials are ephemeral; export CSV before stopping/reloading.

For agent-driven development, open this folder in VS Code, choose **Dev Containers: Reopen in Container** and run `python app.py --host 0.0.0.0` in the integrated terminal. Open the forwarded port on the host. Stop the Compose instance first to avoid port conflicts. The Dev Container is a development environment, not the hardened runtime. Read `AGENTS.md`, `docs/TECHNICAL_PAPER.md`, `docs/IMPLEMENTATION_BACKLOG.md` and `docs/VALIDATION_LOG.md`.

Docker and VS Code development configuration are implemented. Runtime and development builds have been verified on the host; the browser camera, physical calibration, repeatability and athlete validation remain pending. CPU baseline only; GPU is not required.

## v1.1 development revision — one webcam, two sequential views

**The browser has FRONT/SIDE setup controls; measurements remain FRONT-only.** Switching views discards an unfinished recording and requires a fresh trainer-only background and calibration after remounting the same camera. Camera stop, disconnect or resolution change also resets setup. Experiment, position and replicate fields are browser-memory placeholders, not paired exports. SIDE supports a frozen mask and square-grid preview only (AV-F02); numerical flow, streamlines and SIDE recording are not integrated. It provides no frontal area, CdA, drag, wake or optimization evidence. No new GPU or camera hardware is required.

The browser detects video dimension and reported device/resize-mode changes, but cannot detect every physical camera movement or unreported crop change. Stop and restart setup whenever geometry or camera settings change. A cancelled background request must finish before another background can be captured, because the legacy server has one shared background. Use one browser tab.

Start your coding agent with `docs/AI_AGENT_START.md`, then read `AGENTS.md`, `docs/TECHNICAL_PAPER.md`, `docs/FLOW2D_SPECIFICATION.md`, `docs/IMPLEMENTATION_BACKLOG.md`, `docs/VALIDATION_LOG.md` and `docs/adr/0001-single-camera-flow2d.md`. AV-F01 adds the browser setup lifecycle; AV-F02 adds frozen SIDE geometry mapping, not flow integration. Existing Dockerfile includes SciPy and the offline solver. Run `python -m unittest discover -s tests -v`. The reference solver accepts a padded Boolean mask in normalized side coordinates, and returns a velocity field; `trace` integrates numerical streamlines. The example is offline, not live webcam data. Real camera checks remain pending.

### Frozen SIDE mapping (AV-F02, experimental geometry)

Remount the single camera level and perpendicular to the bicycle, select SIDE, capture the trainer-only empty scene, calibrate and remove the reference. Choose the bicycle's facing direction **in the captured image**, set cell size and independent upstream/downstream/transverse padding, then click **Freeze SIDE snapshot & map**. The camera canvas and foreground overlay refer to that frozen source; the separate grid preview is white solid / black fluid, with normalized inlet +x. A new freeze replaces the source ID/generation. Setup, facing, grid changes, background capture, disconnect and view switching invalidate it.

The pure typed `aerodynamics/flow2d/mapping.py` API accepts a Boolean mask, metric pixel scale and explicit facing. It uses conservative any-solid-pixel blocks, rounds requested spacing up to whole calibrated pixels, preserves resolvable holes and reports raster solid-area/topology changes. Subcell gaps or holes can disappear: refine when warned. No morphological cleanup is added by mapping. Padding is rounded up without cropping; oversized grids are rejected. Coordinate inversion, domain extents, mask hashes and diagnostics are included. These area diagnostics are **rasterization bookkeeping**, not SIDE frontal area or aerodynamic evidence.

Local `POST /side/map` accepts a frozen PNG/JPEG frame, existing segmentation settings, `view_mode: "SIDE"`, `source_id`, `generation`, `setup_id`, `calibration_id`, the `/background` response's `background_id`, `scale_m_per_px`, `facing` (`LEFT`/`RIGHT`), `h_m`, `upstream_m`, `downstream_m`, `transverse_m`. It returns source overlay, lossless grid PNG and mapping metadata, not a solve. At most one mapping runs; concurrent mapping returns 429. SIDE image dimensions are checked before decoding (5M pixels, 8192 per axis), and grids are limited to 262144 cells. Legacy routes remain available.

This is the legacy **single-user, single-tab** server, not the planned session API. Source/setup/calibration identifiers are browser-supplied provenance, not independently validated calibration; background identity is server-checked. Trainer/shadow exclusion, physical orientation, lens/scale accuracy and repeatability still require actual observations. No images are saved automatically. See `docs/FLOW2D_SPECIFICATION.md` for the transform convention and `docs/VALIDATION_LOG.md` for actual checks.

Optional offline demonstration from the repository root: `python -m examples.flow2d_demo`. Open `outputs/flow2d_demo.svg` in a browser. It contains actual numerically integrated streamlines around a synthetic cylinder, not a cyclist or webcam measurement. The runtime container is read-only; run this demo in the writable VS Code workspace (or a native environment), not in the runtime image.

## v1.2 current revision — hybrid aerodynamic analysis

Read `docs/AI_AGENT_START.md` first for agent workflow. The new authoritative `docs/VISCOUS_FLOW_SPECIFICATION.md` covers ideal pressure, Thwaites integral boundary layer, D2Q9 LBM, independent 2D Navier–Stokes, wake momentum, tuft tracking and field CdA. `docs/adr/0002-hybrid-2d-evidence.md` records the decision. Exactly one webcam remains mandatory. The initial FRONT/potential SIDE release gate comes first. New offline reference functions in `aerodynamics/viscous/diagnostics.py` calculate ideal pressure, prescribed-edge-velocity laminar risk and lattice scaling; **no LBM/NS solver or live side flow UI is delivered**. New features are explicitly scheduled in AV-V01–V12. The field CdA branch can proceed after physical metrology, independent of viscous simulations. No GPU or new Python dependency required for this revision. `docs/HYBRID_RESULT_EXAMPLE.json` is a proposed result example, not a running endpoint. Run the entire native unit suite and then verify Docker on your host. Never use 2D outputs alone as evidence of actual drag reduction.

## v2.0 target roadmap

The future AeroVision TT digital twin targets an interactive virtual wind tunnel with frontal area, sequential-side geometry, ideal and viscous 2D fields, optional 3D CFD, CFD-trained surrogates and constrained position recommendations. The deployment path remains the sequential one-webcam MVP; synchronized dual cameras, OpenFOAM, PhysicsNeMo, GPU inference and real-time 3D fields are later optional phases documented in `docs/IMPLEMENTATION_BACKLOG.md`.

The proposed targets include 20–30 FPS rendering after a solved field, 5 Hz surrogate updates only after measured validation, held-out surrogate CdA error targets, CFD mesh convergence and independent field/wind-tunnel CdA validation. These are proposed targets, not implemented performance claims. 2D force, ideal streamlines and surrogate predictions must never be presented as physical cyclist CdA.

## What webcam recordings can support

The webcam can directly support projected-area repeatability, clipping and setup-quality checks, frontal shoulder/elbow/head geometry, side torso/hip/helmet/back geometry and a frozen 2D obstacle. It can feed conditional CdA/power calculations and ideal or viscous 2D screening, but it cannot identify a real coefficient, pressure distribution or wake from pixels alone.

The optimization sequence is: measure matched frontal-area repeats, add paired side geometry and numerical screening, validate candidate configurations with repeated field or wind-tunnel CdA estimates, then rank only posture changes that remain safe, comfortable and physiologically sustainable. L2 conditional values and L4 2D simulation values must remain separate from L5 independently validated CdA.

## System architecture

The implementation order shown below follows the attached MVP architecture. Cyan nodes are delivered or partially delivered; violet nodes are planned; orange nodes represent independent validation.

```mermaid
flowchart TD
    CAM["HD webcam<br/>Live video acquisition"] --> CAL["Camera calibration<br/>Pixel-to-metric transformation<br/>OpenCV"]
    CAL --> SEG["Image segmentation<br/>Rider+bicycle mask"]
    CAL --> POSE["Pose estimation<br/>Biomechanical angles"]

    SEG --> MATH["Aerodynamic mathematical engine<br/>Projected area, conditional CdA, power"]
    POSE -. "Planned" .-> MATH
    MATH --> DASH["Real-time dashboard<br/>Position comparison, trial export"]

    SEG -. "Later 2D/SIDE branch" .-> FLOW["Offline or live potential flow<br/>Streamlines and ideal pressure"]
    FLOW -. "Later numerical branch" .-> VISC["LBM, Navier-Stokes and boundary layer"]
    VISC -. "Must remain separate" .-> FIELD["Independent field or wind-tunnel CdA"]
    FIELD --> OPT["Safe constrained position ranking"]
    COMFORT["Sustainable power, comfort, visibility, safety"] --> OPT
    OPT --> DASH

    classDef delivered fill:#12334d,stroke:#59e4c1,color:#ffffff
    classDef planned fill:#2d2a55,stroke:#b89cff,color:#ffffff,stroke-dasharray:8 4
    classDef physical fill:#503b26,stroke:#ffd27e,color:#ffffff
    class CAM,CAL,SEG,MATH,DASH delivered
    class POSE,FLOW,VISC planned
    class FIELD,COMFORT,OPT physical
```

### Architecture status against the attached design

| Diagram block | Current status | Evidence / boundary |
|:--|:--|:--|
| HD webcam | Implemented | Browser `getUserMedia`, sequential FRONT/SIDE lifecycle and stale-generation invalidation |
| Camera calibration | Partial | Rigid planar reference scaling is implemented; intrinsic lens calibration and held-out area accuracy remain pending |
| Image segmentation | Implemented | Fixed trainer-only background subtraction, ROI, component filtering, hole preservation and clipping rejection |
| Pose estimation | Planned | No body/landmark model is live; side angular features require AV-009/manual validation |
| Aerodynamic mathematical engine | Partial | Front area and assumed-Cd conditional power are implemented; offline Flow2D, ideal-Cp and Thwaites are reference code, not live cyclist results |
| Real-time dashboard | Partial | Live frontal metrics and CSV position exports exist; live SIDE streamlines and scientific recommendations are not implemented |
| LBM/Navier-Stokes/boundary layer | Planned | Reference diagnostics exist; full viscous solvers require separate AV-V gates |
| Independent field/wind-tunnel CdA | Planned | Required before any actual aerodynamic improvement claim |

## Conceptual SIDE aerodynamic pose

The following is a schematic of a sequential SIDE observation. It shows the type of future streamlines and pose variables, not a measured aerodynamic wake, pressure field or real flow separation.

```mermaid
flowchart LR
    WIND["Freestream 38-40 km/h / model input"] --> H1["Upper streamline"]
    WIND --> H2["Mid-upper streamline"]
    WIND --> H3["Near-body streamline"]
    WIND --> H4["Lower streamline"]

    subgraph POSE["Frozen SIDE posture schematic"]
        direction TB
        HELMET["Helmet alignment"] --> TORSO["Torso inclination"]
        TORSO --> SHOULDER["Shoulder / arm position"]
        SHOULDER --> HIP["Hip angle"]
        HIP --> LEG["Knee / crank phase"]
        LEG --> BIKE["Bicycle silhouette"]
        TORSO --> BACK["Back curvature"]
        SHOULDER --> ELBOW["Elbow separation"]
        BIKE --> WHEEL["Wheel geometry"]
    end

    H1 --> OBSTACLE["Frozen rider+bicycle obstacle"]
    H2 --> OBSTACLE
    H3 --> OBSTACLE
    H4 --> OBSTACLE

    OBSTACLE --> W1["Wake / recirculation region"]
    OBSTACLE --> C1["Ideal Cp / pressure screen"]
    OBSTACLE --> B1["Laminar separation-risk screen"]

    W1 -. "2D numerical extension" .-> LBM["Reduced-Re LBM"]
    C1 -. "Needs contour extraction" .-> CFD["Later 3D CFD evidence"]
    B1 -. "Laminar hypothesis only" .-> FIELD["Independent CdA validation"]

    classDef freestream fill:#12334d,stroke:#59e4c1,color:#ffffff
    classDef geometry fill:#2b3540,stroke:#a9bbc6,color:#ffffff
    classDef numeric fill:#2d2a55,stroke:#b89cff,color:#ffffff
    classDef physical fill:#503b26,stroke:#ffd27e,color:#ffffff
    class WIND,H1,H2,H3,H4 freestream
    class HELMET,TORSO,SHOULDER,HIP,LEG,BIKE,WHEEL,BACK,ELBOW,OBSTACLE geometry
    class W1,C1,B1,LBM numeric
    class CFD,FIELD physical
```

The final aerodynamic recommendation must combine matched frontal-area evidence, frozen SIDE geometry, numerical screening and independent field or wind-tunnel CdA. It must also preserve sustainable power, comfort, visibility, steering and safety.
