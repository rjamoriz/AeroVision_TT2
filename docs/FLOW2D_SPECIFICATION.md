# Flow2D — single-camera virtual wind tunnel specification

**Version 1.1 | Normative MVP extension | 5 December 2026**

Status: offline CPU reference solver and AV-F01 browser FRONT/SIDE lifecycle implemented; AV-F02 frozen SIDE mask/grid mapping implemented with synthetic tests. Live flow integration, real camera tests and physical validation remain pending. This document takes precedence over earlier plans that defer all side-view work or require two synchronized cameras. `TECHNICAL_PAPER.md` contains the scientific framework; `AGENTS.md` defines guardrails; the backlog defines order. No 3D, GPU, CFD or ML dependency is required for this MVP.

## 1. Measurement model and acquisition

Use exactly one physical RGB webcam, sequentially remounted in two fixed orientations. FRONT measures the combined rider/bicycle projected area at nominal zero yaw; SIDE provides an approximate sagittal projected obstacle for a steady 2D ideal-flow computation. The side silhouette is NOT a physical cross-section and must never feed frontal-area/CdA calculations. The two views are not simultaneous, stereo or synchronized, and do not identify a unique 3D geometry. Flow is numerical, not observed by the webcam. Baseline comparisons screen positions but cannot demonstrate actual drag reduction.

| Setting | FRONT | SIDE |
|---|---|---|
| Camera axis | Along bicycle longitudinal axis | Perpendicular to bicycle longitudinal axis |
| Acquisition | Fixed tripod; centred; nominal zero yaw | Fixed tripod; level; perpendicular; full side silhouette |
| Calibration | New scale, empty trainer background, ROI | New scale, empty trainer background, ROI and facing direction |
| Outputs | A_projected_m2, conditional CdA and power | Mask, dimensionless flow, streamline coordinates, solver residual |
| Must not output | Measured Cd from RGB | Frontal area, drag or real wake from side mask |

Use tape marks for the bike and both tripod locations; measure mounting height/distance; use longest practical focal distance, fixed focus/exposure, uniform lighting and sufficient full-body margins. Mark which direction the bike faces; normalize side image so bicycle nose is on left and incoming flow goes left to right. Record mirror/rotation transform, calibration reference and inverse mapping. Reset background after moving camera (trainer only, not bike). Capture scale bar in representative plane; remove before trials. Reject clipping, reference left in image, unknown facing direction, shadows and trainer artefacts. Perspective bias remains; no false claims of orthographic geometry. Preserve visible wheel openings when justified; do not make a bicycle wheel automatically solid. Any mask modifications (dilation, gap closure, exclusion) must be versioned. Disconnected enclosed 2D fluid pockets have no exterior throughflow, and are excluded from the solver; do not alter the FRONT mask.

## 2. Experiment pairing

Allocate `experiment_id`, `position_id`, `configuration_revision`, `replicate_id` before acquisition. A front and side trial share configuration and replicate identifiers, but each has independent `setup_id`, `calibration_id`, `trial_id`, `view_mode`, and capture timestamps. Freeze equipment (helmet, clothing, bottles, wheel setup, aerobar/saddle measurements), power and cadence targets. Record actual power/cadence if available, comfort/RPE and manual posture cues. Use 30–60 s trials and at least three independent resets per condition per view, alternate A/B/A where practical, and include baseline repeats after remount. A paired experiment is only a matched condition, not matched frames. Record pairing quality (`matched_condition`, `unverified`, `mismatch`); reject mismatched setup/position revisions and record elapsed time. No automatic claim of matched posture without evidence. Use fixed crank phase for static geometry comparisons, or label representative dynamic snapshots with crank phase if available. Do not solve a temporal average mask as though it is real geometry. Trial-level frontal metrics retain independent statistical uncertainty.

State machine: `NO_CAMERA -> VIEW_SELECTED -> BACKGROUND_READY -> CALIBRATED -> READY -> RECORDING -> REVIEW`. On switch, stop recording or explicitly discard incomplete trial, save/export prior trial, increment view generation, invalidate live metric and flow results, reset background/ROI/scale, abort old requests and require new background and calibration. Camera disconnect, changed resolution/crop, mirroring or movement returns to invalid state. No stale asynchronous response can cross generation boundaries. FRONT and SIDE settings are separate; restored configuration requires confirming physical alignment and recalibration. Export data before browser reload in existing ephemeral runtime.

## 3. Mathematical specification

In the x-y plane, x is streamwise positive downstream, y is positive upwards; image rows increase down. Use steady, incompressible, inviscid, irrotational zero-circulation flow. The exterior domain excludes the obstacle mask and disconnected pockets. For potential phi, velocity u = grad(phi), divergence(u)=0, Laplace(phi)=0. Units: coordinates m, potential m²/s, velocity m/s. Solid-face Neumann boundary: grad(phi) dot n = 0. Outer boundary: prescribe phi = U_inf*x at distant outer ring cell centres (finite-domain approximation); verify sensitivity by enlarging domain. For analytic verification, prescribe exact cylinder boundary potential instead. Initial model is unbounded-like, without a moving ground or floor wall; pad below wheels and explicitly label this approximation. No crosswind/yaw in v1.1; no viscous or unsteady physics. Use fixed snapshots of moving geometry (quasi-steady assumption); no boundary velocity from pedalling. Relative inlet speed is user-selected and not a measurement from trainer speed. At 40 km/h U=11.111 m/s, dynamic pressure 75.62 Pa at rho=1.225 kg/m³; Re ~7.5e5 for L=1 m, so neglecting viscosity and turbulence is material for actual cycling drag.

Grid: square cells, x/y metric spacing h from calibrated image; preserve aspect ratio and add padding (start with one silhouette length upstream/downstream and height above/below, test larger domain). 256x128 is a target, not a requirement; choose isotropic grid to contain full geometry and padding, no cropping to meet target. Conservative occupancy or thresholded area resize must be tested for thin tubes and gaps; report changed solid area and topology. Reject clipped masks before padding. Expose transformation from grid centres back to original side image including padding, scale and orientation; use NaN or null for solids, never numeric zero as missing. Connected-component exterior flood fill avoids singular trapped fluid regions. Use finite-volume-like five-point stencil: sum over fluid-neighbour faces (phi_N - phi_P)=0 for square equal cells. Solid faces contribute zero; known outer ring contributes to RHS. Sparse matrix symmetric positive definite on connected unknowns; direct sparse solver initially, benchmark preconditioned CG later. Check finite values, relative linear residual <=1e-8, max normalized interior flux imbalance <=1e-8; do not equate residual to geometry accuracy. Centre velocities are averages of face differences and are for interpolation only; flux conservation verified on faces. Keep the solution dimensionless at unit inlet for caching; multiply velocity by desired U; physical streamline shape is independent of U for fixed geometry in this model.

For streamlines integrate dX/ds = u(X)/|u(X)| using RK4, arclength steps <=0.5 grid cell, bilinear interpolation only over valid fluid stencils; stop outside domain, near stagnation, before solid crossing or after maximum steps. Use inlet seeds distributed across padded domain, record seed settings, and clip display to video viewport only after integration. The starter `aerodynamics/flow2d/solver.py` implements this offline; near-solid interpolation conservatively terminates lines rather than bridging obstacles. No fake downstream vortices; optional animated particles follow the solved field and are labelled visualization (not real smoke). Velocity colour is |u|/U or m/s with explicit scale; do not show pressure, turbulence, wake or Cd predictions in MVP. Dynamic pressure 0.5*rho*U² is an inlet scalar only. Do not rank positions by streamline aesthetics or maximum velocity.

## 4. Integration contract (planned, not implemented)

### AV-F02 implemented subset — geometry only

The legacy local `POST /side/map` accepts one frozen SIDE PNG/JPEG plus metric scale, facing, grid/padding settings and source/setup/calibration/generation/background identifiers (see README). It reuses trainer-background segmentation, rejects frame/ROI clipping, empty masks, unknown facing and invalid dimensions, then calls the pure typed `map_side_mask` function. It returns lossless mapped solid-mask PNG, matched source overlay, requested/actual spacing, hashes, raster diagnostics and inverse-transform parameters. No solver, job queue, session migration or persistent image storage is introduced. One mapping may run at a time (429 otherwise); replaced background identity invalidates the response. Browser generation/source checks prevent rendering obsolete responses.

Transform convention: source coordinates `(x,y)` are original image **pixel centres**, increasing right/down, before normalization. RIGHT facing applies `x_oriented = image_width - 1 - x`; LEFT leaves x unchanged; rotation is explicitly zero (level acquisition required). `oriented_crop_xy=(x0,y0)` is the tight solid-bounds origin used for placement, **not** its area. Let `k=pixels_per_cell`, `u=upstream padding cells`, `t=transverse padding cells`:

`col = (x_oriented - x0 + 0.5)/k + u - 0.5`

`row = (y - y0 + 0.5)/k + t - 0.5`

Inverse: `x_oriented = (col + 0.5 - u)*k + x0 - 0.5`, `y = (row + 0.5 - t)*k + y0 - 0.5`; apply the same mirror to recover source x. Padded grid centres outside the image map outside its viewport; do not clamp or stretch them. Mapping physical coordinates use `x=(col+0.5)*h_m`, `y=-(row+0.5)*h_m`, with origin at the upper-left domain boundary; the offline solver centres its x origin, differing only by a constant translation.

Every source solid pixel occupies its containing block, retaining thin solid parts without filling resolved holes. Whole-pixel blocks make the effective square spacing an explicitly reported upward rounding of the requested spacing. Independent metric paddings round upward; geometry must remain off the outer ring and no cropping is used to meet budget. Solid components use 8-connectivity and fluid holes use 4-connectivity. Diagnostics report source/grid solid areas, signed area difference/fraction, components and enclosed holes; topology loss/merging raises a visible refinement warning, not a physical result. No claim of preserving *subcell* holes is made. Segmentation closing/component thresholds remain separately recorded settings. Physical trainer exclusion, calibration and alignment are unvalidated; AV-003/005 and physical release gates are not passed by synthetic mapping tests.

Retain current frontend and HTTP API until parity; session API migration is separate AV-004. Add `view_mode` and generation identity; shared segmentation returns a binary mask and metadata, not a JPEG overlay as solver input. Keep `engine.py` front-area path unchanged. Add side-only flow jobs, one worker and at most one latest pending snapshot per session. Never block frame acquisition with a sparse solve. Debounce geometry updates: start at <=1 Hz on stable representative masks, benchmark 1–5 Hz target; 30 FPS display interpolation independent of solve. Cache normalized field by hash(mask, h, grid, boundary, orientation, solver_version), not speed. On invalid geometry or view change, cancel/drop stale output. A failed solve produces status, not fabricated lines. Age indicator and frame/pose mismatch flag; hide overlay if generation differs, or stale age beyond configurable 2 s starting threshold. For dynamic pedalling, show last valid frozen source image with its lines, or overlay live only if geometry drift below a measured threshold. No temporal flow simulation implied. Start with explicit Freeze & Solve, then add periodic update after measured latency.

Proposed local API: POST `/api/v1/sessions/{id}/flow-jobs` accepts a validated SIDE frame ID, view generation, calibration ID, grid spacing/resolution, positive inlet speed, line seed count and boundary version; do not accept arbitrary filesystem paths. Return 202 + job ID. GET `/api/v1/flow-jobs/{id}` returns status, diagnostics, streamlines and metadata; DELETE cancels or invalidates. API names subject to AV-004 review. Limit image/request size, grid <=262144 cells (start smaller), queue length, max lines (start <=64), trace length, worker timeout and response size. Return 4xx for front mode/mismatch/clipped mask/invalid inputs; preserve last verified result only in explicit review mode. Front API unchanged until migration.

Example successful metadata (illustrative, not measured):

```json
{
  "schema_version": "1.1", "view_mode": "SIDE",
  "experiment_id": "exp-001", "position_id": "B0",
  "trial_id": "side-001", "setup_id": "setup-side-01",
  "calibration_id": "cal-side-01", "generation": 2,
  "source_frame_id": 41, "status": "valid",
  "model": "potential_flow_2d_zero_circulation",
  "provenance": "SIMULATED_IDEAL_2D",
  "solver_version": "reference-1", "U_inf_mps": 11.111,
  "grid_spacing_m": 0.015, "grid_shape_yx": [128, 256],
  "relative_residual": 1e-10, "max_cell_flux_imbalance": 1e-10,
  "A_projected_m2": null, "CdA_model_m2": null,
  "limitations": ["side_projection", "inviscid", "no_ground", "no_yaw"]
}
```

Full result also includes source/solve monotonic and UTC timestamps, mask hash, actual grid extent, image-to-grid transform, seed coordinates, streamline polyline arrays `[x_grid,y_grid_down]`, and optional finite velocity field (bounded compressed array). Export `manifest.json`, front trial/frame CSV, side flow metadata JSON and line coordinates JSON; optional NPZ for numerical arrays with no pickle; no raw frames by default. Write files only with explicit user export or consent. Store comparison screenshots only with consent. Pairing metadata stays available on switching views; MVP may use browser-held state and explicit downloads, later SQLite in opt-in local volume.

## 5. UI requirements

Two top-level tabs FRONT / SIDE. Header displays orientation, camera state, calibration identity, position and replicate, and whether values are measured (vision estimate), assumed-model, simulated or independently measured. FRONT retains existing mask overlay, temporal area, CdA/power conditional on assumed Cd, trials and CSV. SIDE presents lateral frame + mask and a separate overlay of computed streamlines with direction, speed legend, solve time, residual and model warning. Controls: freeze/solve, U (20–60 km/h starting range), seeds (6–36), grid resolution, overlay opacity, pause animation. No yaw control until 3D work. Side area/CdA widgets hidden; linked FRONT result can appear in separate labelled historical panel with trial ID, capture date and pairing quality. Compare baseline and candidate side snapshots under same grid extent, scale, inlet and mask rules; show front area differences only for comparable FRONT trials. Include accessibility, camera-denied and unavailable states. All processing local; no network uploads, no additional webcam required.

## 6. Verification and release gates

| Test | Acceptance target | Status |
|---|---|---|
| Uniform flow | u=U, v=0, flux residual near machine precision | Reference test passes |
| Cylinder exact BC | Vector RMS/U <=5% in defined annulus outside 4 cells from mask; analytic solution below | Reference test passes |
| Grid convergence | Fixed domain, h/2h/4h; report error and geometry changes, establish trend | Pending |
| Farfield convergence | Enlarge padded domain, assess change in near-body velocity | Pending |
| Solid boundaries | Zero discrete normal face flux; no line crosses solid; test narrow gaps and reversed orientation | Partial reference coverage; extend |
| Speed scaling | Field proportional to U, streamline coordinates invariant | Reference test passes |
| Disconnected fluid | Enclosed pockets excluded; no singular matrix | Reference test passes |
| Invalid inputs | Reject clipped/invalid grid and nonfinite velocity | Reference test passes |
| Browser + API | Mode switch clears previous setup, no FRONT flow or SIDE CdA; stale/cancelled job cannot render | Pending |
| Physical acquisition | Known planar targets and paired trials, inspect side masks and alignment | Pending |
| Performance | Measure CPU/RAM, p50/p95 solve and end-to-end delay; display 30 FPS target, solve 1–5 Hz aspirational | Pending |

Cylinder radius a, centred at origin, U along x: phi=Ux(1+a²/r²); u=U[1+a²(y²−x²)/r⁴]; v=−2Ua²xy/r⁴; r²=x²+y². Exact-boundary test isolates discretization; uniform outer boundary test separately measures truncation effects. Reference uses 201x201 grid, h=0.04 m, radius=0.5 m, U=10 m/s; RMS normalized by U over a+4h < r < 2 m. The reference result is a software verification, not cyclist accuracy. Benchmark physical imagery only after calibration and quality gates. Release Flow2D MVP only after AV-F01 through F06 gates; no requirement for field CdA, but all drag claims remain prohibited without independent validation.

## 7. Reference implementation and future scope

Run `python -m unittest discover -s tests -v`. Offline import: `from aerodynamics.flow2d import solve, trace`. `solve(solid_bool, h_m, speed_mps)` expects a padded, oriented Boolean grid; `trace(field, (x_grid,y_grid_down))` returns an Nx2 polyline. Not connected to existing `/process` or UI. Integrating geometry, session lifecycle, browser rendering and exports is the next agent task after AV-001. Dependency SciPy added to the existing CPU Dockerfile; no new service. Later phases may add 2D viscous LBM with documented numerical Reynolds-number limitations, multi-camera 3D, OpenFOAM, surrogate models and optimization. They must not block v1.1 and are not implemented here.

References: Oregon State University, *Intermediate Fluid Mechanics: Potential Flows*, https://open.oregonstate.education/intermediate-fluid-mechanics/chapter/potential-flows/ ; NIST FiPy, *Finite Volume Method*, https://pages.nist.gov/fipy/en/stable/numerical/discret.html .

## v1.2 amendment
The potential solver and AV-F gates above remain unchanged. The hybrid extensions are now specified (not yet implemented as live features) in `VISCOUS_FLOW_SPECIFICATION.md` and ADR 0002: ideal Cp, prescribed laminar boundary layer, D2Q9 LBM, optional NS2D and tuft tracking, independent field CdA. The earlier prohibition on pressure maps applies to the v1.1 initial ideal-streamline release; the new ideal-pressure view is AV-V01 with separate labels and verification. No 2D model yields actual cyclist CdA. No mandatory extra camera, GPU or OpenFOAM.
