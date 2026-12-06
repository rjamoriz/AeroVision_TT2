# Implementation backlog — dependency-ordered

Status as delivered: existing CPU prototype and Docker/Dev Container configuration are Docker-built and runtime-smoked; physical webcam, calibration and athlete validation remain unverified. Targets below are proposed engineering acceptance criteria, not results.

| ID | Deliverable | Acceptance / evidence | Depends |
|---|---|---|---|
| AV-001 | Docker + VS Code bootstrap | Docker image builds; health endpoint 200; browser camera permission; synthetic tests pass in dev image; runtime non-root and host port loopback | None |
| AV-002 | Extract typed domain engine | Preserve legacy results; SI units, finite inputs, invalid-state tests; coverage of union, holes, clipping, speed and density | 001 |
| AV-003 | Calibrate intrinsics and scale | Checkerboard varied poses, held-out reprojection and planar-area checks; calibration manifest, invalidation on capture changes | 002 |
| AV-004 | Session-oriented FastAPI API | Versioned schemas, session isolation, host/origin validation, bounded image decoding and one-frame queue; negative/API integration tests | 002 |
| AV-005 | Capture and mask quality | Front camera 1080p preferred; timestamps, mask overlays, ROI, accepted-frame fraction; labelled image benchmark and error cases | 003,004 |
| AV-006 | Trial analytics and persistence | SQLite metadata, local data directory, CSV and JSON manifests, baseline A/B/A trial comparisons; time-weighted area and block-level uncertainty | 005 |
| AV-007 | Physical validation | Known shapes at multiple depths; 3+ remounted trials; report bias, CV and minimum detectable change; no absolute accuracy claims without reference | 006 |
| AV-008 | Neural segmentation | Compare background subtraction to semantic/prompted model with separate validation set; preserve narrow bicycle parts and exclude trainer; benchmark CPU and optional GPU | 007 |
| AV-009 | Side-view pose | Sequential timestamps initially, confidence, 2D torso/hip/head definitions and occlusion flags; validate against manual annotations | 006 |
| AV-010 | Field CdA | FIT ingestion, wind/grade/rolling-resistance model, controlled repeated runs, independent CdA and uncertainty; compare matched configuration | 007 |
| AV-011 | Multi-view reconstruction | Calibrated synchronized cameras, metric scale, held-out views, orthographic silhouette and 3D error analysis | 008,009 |
| AV-012 | CFD worker | Validated geometry, mesh convergence, documented boundary conditions, yaw sweep; compare to independent drag measurements | 010,011 |
| AV-013 | Constrained optimization | Feasible configurations, surrogate uncertainty, Pareto analysis, prospective confirmation runs; no claimed improvement without validation | 010,012 |

## First agent task
Implement AV-001 verification only. Inspect the prototype and Docker configuration. Run the synthetic tests, build `docker compose build`, start `docker compose up -d`, check `/healthz`, check the host browser camera and run one sample trial. Record exact command outputs and failures in `docs/VALIDATION_LOG.md`. If Docker is unavailable, state that explicitly; do not claim a container run. Do not redesign the frontend or install GPU dependencies yet.

## Proposed acceptance thresholds for later gates
- Synthetic masks: exact expected count on clean rectangles, unions and holes; invalid inputs rejected.
- Planar held-out targets at calibration depth: absolute relative area error <= 2% under controlled lighting; reprojection RMS target <= 0.5 px, not a substitute for area validation.
- Repeatability: within-setup baseline trial-mean CV <= 2% as initial goal, with at least 3 independently reset trials; estimate uncertainty before deciding if this is sufficient.
- Segmentation benchmark: target IoU >= 0.95 and signed area bias within +/-2% on a diverse labelled held-out set, separately reporting bicycle thin structures; these are goals, not guaranteed model performance.
- Acquisition: 10 accepted frames/s target at 1080p for later pipeline; report actual rate, latency p50/p95, dropped frames, timing jitter, and crank-cycle coverage. Legacy prototype is slower.
- No validated improvement if the confidence interval includes zero or if change is below the empirically determined minimum detectable change. Report absolute calibration bias separately from relative precision.

## v1.1 mandatory Flow2D workstream (priority override)

AV-001 remains the first host verification task. AV-002 through AV-007 can be implemented in small increments alongside AV-F01–F06 according to dependencies below. AV-008–AV-013 are deferred until MVP gates; AV-009 starts sequentially with one camera, synchronization only later. The reference solver is delivered; integration is not. Detailed acceptance criteria: `FLOW2D_SPECIFICATION.md`.

| ID | Deliverable | Acceptance / evidence | Depends |
|---|---|---|---|
| AV-F01 | Explicit FRONT/SIDE mode and independent setup lifecycle | Legacy FRONT regression passes; switching clears background/scale/ROI, rejects stale generation and requires fresh calibration; SIDE metrics cannot masquerade as FRONT | AV-001,002 |
| AV-F02 | Side mask and grid mapping | Correct facing, metric isotropic grid, padding, inverse overlay transform, trainer exclusion, clipping rejection and thin-part tests | F01,003,005 |
| AV-F03 | Numerical reference verification | Existing solver tests retained; 3 grid levels, farfield sensitivity, zero solid flux, collision and invalid geometry tests; report CPU/memory | F02 |
| AV-F04 | Freeze & Solve, async job and Canvas overlay | Side-only endpoint, bounded queue, cancellation/age, actual numeric traces; no stale overlay or fabricated wake; smoke tests | F03,004 |
| AV-F05 | Paired experiments and export | Separate setup/trial IDs; same configuration/replicate; pairing quality; side manifest + streamline coordinates; historical front reference labelled; no raw frames by default | F04,006 |
| AV-F06 | MVP release | Docker/browser end-to-end, known target and paired repeated trial protocol, front accuracy/repeatability report, solve/render benchmarks and explicit limitations | F05,007 |

AV-F02 software subset now exists: pure SIDE mapping, stateless legacy `/side/map`, and frozen-source/grid preview with synthetic geometry/API/browser lifecycle tests. This is not completion of AV-003/005 calibration and physical mask-quality dependencies. Real trainer exclusion, lens/scale accuracy, remounting and physical repeatability remain pending. AV-F03 numerical convergence and AV-F04 solve/async integration are not implemented by this slice.

Future only: 2D viscous LBM, optional multi-camera 3D, OpenFOAM CFD, PhysicsNeMo surrogate, real drag validation and constrained optimization. No dependency on these for the single-camera MVP. Field drag validation remains required for any actual aerodynamic-gain claim.

## v1.2 hybrid aerodynamic workstream (priority override)

Retain AV-F01–F06 as the initial gate. Offline reference diagnostics delivered for AV-V01/02/04 scaling only; no live integration or viscous solver yet. See `VISCOUS_FLOW_SPECIFICATION.md` for exact equations, contracts and benchmark requirements. AV-V10 is the implementation detail of AV-010, not duplicate work; independent field validation may proceed after AV-007 in parallel with viscous research. AV-V09 and AV-V11 are optional branches, not prerequisites for MVP or field CdA. No 3D, GPU or CFD infrastructure until justified. Stop at failed gates.

| ID | Deliverable | Acceptance / evidence | Depends |
|---|---|---|---|
| AV-V01 | Ideal Cp and pressure UI | Existing offline diagnostics tests; cylinder analytic Cp sampling convergence, invalid-cell handling, ideal-pressure provenance | F06 |
| AV-V02 | Boundary-layer contour + Thwaites | Ordered surface branches, off-wall Ue sampling, flat plate and adverse-gradient convergence, reject ambiguous topology, stop at first risk | V01 |
| AV-V03 | Separation-risk mapping | Gradient sensitivity, explicit laminar-only labels, unavailable after separation, no drag inference | V02 |
| AV-V04 | D2Q9 CPU LBM reference | Equilibrium moments, no-slip, explicit open boundaries, reduced-Re scaling, cancellation, no false race Re | F06 |
| AV-V05 | LBM numerical verification | Poiseuille, cavity and exact published cylinder cases; three grids, domain/time/force convergence | V04 |
| AV-V06 | LBM silhouette integration | Frozen SIDE snapshot, mask transforms, matching setup/hash, bounded asynchronous jobs, source-generation invalidation | V05 |
| AV-V07 | Wake, vorticity and pathline UI | Mask-aware derivatives, defined wake stations, distinction streamline/pathline, model and Re labels, stale suppression | V06 |
| AV-V08 | 2D drag and wake momentum | Link force balance, fixed Lref, N/m and dimensionless coefficients, no CdA conversion; pressure-recovery tests; uncertainty | V07 |
| AV-V09 | Optional tuft tracking | Secure setup; labelled angles and motion correction; real airflow metadata; qualitative observations only | F06 |
| AV-V10 | Garmin FIT/CSV independent CdA | Energy closure, synthetic recovery, identifiability/uncertainty, matched repeated field trials; implements AV-010 | 007,006 |
| AV-V11 | Optional 2D Navier–Stokes branch | Cavity/channel, manufactured solution, open cylinder, same BC/Re cross-check, pressure recovery and force balance | F06 |
| AV-V12 | Hybrid evidence dashboard/release | Compare matched front/side and field runs, separate provenance, physical repeatability and synthetic benchmarks; no unverified actual gain; optional branches shown only when valid | V03,V08,F06; V10 required for actual drag claims |

Only after CPU numerical verification consider Numba profiling or a separate optional GPU profile. If viscous simulation is not reliable, leave it unavailable rather than replacing it with decorative streamlines. Independent field evidence is sufficient to assess actual drag improvement without requiring LBM or 3D CFD.

## v2.0 digital-twin and CFD roadmap

The single-camera MVP and AV-F01–F06 gate remain mandatory. No v2.0 task may silently replace simulated evidence with measured evidence or require an extra camera, GPU, OpenFOAM or neural-network training for the initial MVP.

| ID | Deliverable | Acceptance / evidence | Depends |
|---|---|---|---|
| AV-014 | Interactive virtual-wind-tunnel interface | Reference/candidate state, 38–40 km/h controls, freeze/solve, current source frame and explicit provenance; no decorative or stale airflow | F06 |
| AV-015 | Two-dimensional potential-flow visualization | Live frozen-SIDE integration, mask hash, metric grid, 2D streamlines, ideal pressure and invalid geometry handling | F02–F04 |
| AV-016 | Lattice Boltzmann flow simulation | D2Q9 CPU reference, benchmarked collision model, reduced-Re scaling, cancellation, no false physical Reynolds match | V04–V08 |
| AV-017 | Optional synchronized multicamera acquisition | Clock synchronization, calibration, crank-phase matching, missing-frame and stale-frame rejection, camera/disconnect invalidation | 003,006,007 |
| AV-018 | Personalized deformable 3D cyclist geometry | Calibrated visual hull or later 3D reconstruction, held-out view error, mask completeness, dynamic pose/crank phase | 017 |
| AV-019 | Parametric OpenFOAM simulation database | Mesh convergence, boundary conditions, yaw sweeps, 3D force balance, independently documented reference cases | 010,018 |
| AV-020 | PhysicsNeMo or neural aerodynamic surrogate | Benchmark against CFD, held-out geometries, 5 Hz target only after accuracy proof, uncertainty and OOD detection | 019 |
| AV-021 | Real-time 3D streamline integration | Only validated 3D field source, interpolation bounds, 20–30 FPS rendering and source timestamps; no 2D streamline relabeling | 018,020 |
| AV-022 | Pressure, velocity and vorticity visualization | Distinct units and source type, mask-aware derivatives, invalid boundary handling and no turbulence inference | 015,016,019 |
| AV-023 | Aerodynamic surrogate validation | CFD and independent experimental held-out sets, surrogate error, confidence intervals, failure analysis and no training leakage | 010,019,020 |
| AV-024 | Aerodynamic position recommendations | Multiobjective constraints, sustainable power, comfort and visibility; prospectively confirmed candidate positions; no unsafe or unvalidated recommendations | 007,010,023 |

### Duplicate and renamed task clarification

AV-014 is the virtual-wind-tunnel interface. AV-015 covers 2D potential-flow visualization. The previously proposed “real-time 2D airflow display” belongs inside AV-015 and must not be represented as a separate v2.0 implementation gate. AV-017 synchronized multicamera work is optional and follows, rather than supersedes, sequential FRONT/SIDE operation.

### Forward-looking acceptance targets

- Initial 2D visual display: 20–30 FPS after solver output, with solve latency, queue delay and frame-drop metrics reported separately.
- AI field update: 5 Hz is a target only after a validated implementation and hardware benchmark; no GPU or cloud dependency is required for MVP.
- Surrogate held-out CdA error: target at most 5% versus the validated CFD reference, with out-of-distribution detection and uncertainty.
- Velocity normalized RMSE: target at most 10% for a documented benchmark; define grid, time window, region and boundary conditions.
- CFD: systematic mesh refinement, boundary-condition sensitivity and independent force validation.
- Experimental: repeated field or wind-tunnel CdA estimates before an actual improvement claim.

These targets are proposed research thresholds, not delivered measurements or claimed app performance.

## Webcam inference ladder

The backlog must implement the following inference levels in dependency order. Higher levels must never overwrite or silently promote lower-level evidence.

| Level | Webcam-derived input | Permitted output | Forbidden conclusion |
|---|---|---|---|
| L0 Quality | Mask, timestamps, clipping, calibration and setup generation | Accepted/rejected frame and trial quality | No numeric result for rejected data |
| L1 Metrology | Valid FRONT mask and reference scale | Projected area and repeatability | No CdA or physical drag |
| L2 Conditional model | L1 area plus assumed Cd and still-air speed | Conditional CdA model and power | No measured athlete gain |
| L3 Sequential geometry | Frozen SIDE mask and paired pose landmarks | 2D ideal flow, ideal Cp and laminar-risk screening | No real wake, 3D drag or measured separation |
| L4 Viscous 2D | Benchmarked LBM or 2D Navier-Stokes with fixed Re/BC | Reduced-Re velocity, vorticity and 2D force per span | No conversion to cyclist CdA |
| L5 Independent physical | Field FIT/power or wind-tunnel data | Measured or fitted CdA and uncertainty | No claim without matched configuration and replication |
| L6 3D prediction | Valid 3D geometry, CFD or validated surrogate | 3D pressure/velocity/force by yaw/configuration | No recommendation until independent and OOD validation |
| L7 Position optimization | L1–L6 evidence plus comfort, visibility and power constraints | Ranked feasible candidates with uncertainty | No unsafe or unvalidated automatic posture change |

The immediate MVP should implement L0–L3 for calibrated frozen snapshots. L4–L5 follow after numerical and metrology gates. L6–L7 are research extensions and must retain explicit evidence provenance.
