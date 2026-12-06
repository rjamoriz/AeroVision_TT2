# AeroVision TT — instructions for coding agents

## Mission and authority
Build a local-first, reproducible scientific measurement platform for the combined rider/bicycle projected area, subsequently validated CdA and sustainable position optimization. Read `docs/TECHNICAL_PAPER.md` for scientific definitions and architecture, `docs/IMPLEMENTATION_BACKLOG.md` for work order, and `README.md` for the working legacy prototype. This file is the engineering guardrail, not a claim that planned modules exist.

## Non-negotiable scientific rules
- SI units at engine and API boundaries; explicitly suffix units. Speed conversion exactly km/h divided by 3.6. `A_projected_m2`, `Cd_assumed`, `CdA_model_m2`, `CdA_measured_m2`, `Cd_derived` are separate concepts. Never label an assumed-Cd result as measured. No coefficient from RGB alone.
- Mask the visible union of bicycle and rider, exclude trainer and environment, retain real holes, detect image/ROI clipping. Never use bounding box area as area. Capture an empty scene with trainer only, not bike alone.
- Use fixed geometry and calibration identity; any change in camera, resolution, crop, lens, scale, background, segmentation or yaw creates a new comparison group. Never mix incomparable trials silently. Planar scale is approximate; report perspective limitations.
- Use timestamps, accepted frame fraction and trial-level replication. Do not treat consecutive frames as independent experiments. Reject invalid or stale data explicitly, not as zero. Store settings and version with every result.
- Keep sustainable power, visibility, comfort and biomechanical feasibility as constraints. Do not recommend extreme poses merely because their area is lower.

## Engineering rules
- CPU-first baseline. Host browser uses `getUserMedia` on localhost; do not require camera devices, privileged containers or Docker socket mounts. Do not expose the app publicly. Do not persist images without explicit consent. No external API or cloud uploads by default.
- Preserve the existing app and unit tests until parity is established. Use small reviewed changes, descriptive names, typed interfaces for new modules, deterministic tests and versioned API/data contracts. Lock dependencies and record image digests before a reproducible release. Never commit secrets, athlete images or raw recordings.
- Runtime and Dev Container must remain distinct. Runtime is non-root and read-only; only explicit data volumes in future. GPU optional, isolated profile, verify hardware compatibility before adding dependencies.
- Validate request dimensions, content type, size, session/calibration identity, finite numbers and monotonic timestamps. Limit concurrency and queues; drop obsolete frames, not the current UI. Use local origin and host allowlists, session isolation and bounded decoding in API migration.
- No fabricated tests, benchmark results, citations or field measurements. Distinguish implemented, planned, and verified. Keep `README.md` and acceptance evidence current.

## Workflow per task
1. Inspect relevant code and current tests. Identify assumptions and acceptance criteria.
2. Implement only the selected backlog item; retain backward compatibility or document migration.
3. Run `python -m unittest discover -s tests -v` and new targeted tests; run Docker build/smoke tests when engine is available.
4. Review diffs for correctness, privacy, security, reproducibility and scientific validity. Report commands, actual results, skipped checks and unresolved risks. Update docs/ADR if architecture changes.
5. Never move to the next scientific phase solely on synthetic test success. Physical calibration and repeatability gates require actual observations.

## v1.1 mandatory MVP amendment (supersedes earlier multicamera sequencing)
- Exactly ONE webcam used sequentially in FRONT and SIDE. Read `docs/FLOW2D_SPECIFICATION.md` and `docs/adr/0001-single-camera-flow2d.md` before implementing. View identity and calibration are mandatory; remount resets acquisition state and invalidates outstanding results. Pair trials by configuration and replicate, not timestamps alone; never claim synchronized data.
- FRONT only: frontal area and conditional CdA/power. SIDE only: numerical potential-flow streamlines on a projected 2D obstacle; no side-derived frontal area, drag, wake, separation, or real flow measurements. No decorative lines presented as simulation. No extra camera/GPU/OpenFOAM/ML dependency for MVP.
- Offline solver and RK4 tracer already supplied; preserve tests. Start with manual frozen side snapshot and numerical solve, then asynchronous integration and optional periodic updates after profiling. Follow AV-F01–F06 before advanced research. Explicitly label current browser as FRONT-only until mode integration passes.

## v1.2 hybrid analysis amendment (current)
Read `docs/VISCOUS_FLOW_SPECIFICATION.md`, `docs/adr/0002-hybrid-2d-evidence.md` and the v1.2 backlog. Retain the single physical camera and AV-F01–F06 priority. The supplied offline `ideal_cp`, `thwaites` and `lattice_feasibility` functions are reference tools; the live API, contour extraction, LBM and NS solvers, tuft tracking and field import are NOT implemented. Preserve tests and begin with AV-001. After front/potential gates, implement AV-V01–V08 in dependency order; V10 may run after physical metrology in parallel; V09/V11 optional; V12 integrates validated modules. Never silently replace physical viscosity with reduced-Re viscosity, or conflate 2D drag per unit span with cyclist CdA. Distinguish ideal Cp, laminar risk, simulated 2D wake, observed tuft orientation and independently estimated field CdA. Vorticity is not turbulence. Record numerical and physical Re, units, boundary conditions, mask hash, source snapshot and convergence. No simulated improvement claim without independent evidence. Keep CPU and Docker baseline, no new mandatory services or GPU packages. The current browser is still FRONT-only; do not imply a functioning side or viscous UI. No automatic raw image or route upload.

## v2.0 target architecture

AV-014–AV-024 are future digital-twin work packages. Preserve the sequential one-webcam MVP and all AV-F/v1.2 gates; do not make synchronized cameras, OpenFOAM, GPU, LBM, neural operators or 3D reconstruction mandatory dependencies.

The target system may add:
- FRONT projected area and lateral sagittal pose from the same sequential webcam.
- Frozen 2D potential flow, ideal pressure, boundary-layer screening, reduced-Re LBM and matched independent 2D Navier-Stokes comparison.
- Optional calibrated synchronized multicamera geometry only after the sequential workflow is validated.
- Parametric 3D CFD, CFD-trained surrogate models and real-time 3D field visualization.
- Multiobjective position recommendations constrained by measured power, comfort, visibility, safety and independent CdA evidence.

Every output must carry one of the explicit labels: ILLUSTRATIVE, IDEAL, SIMULATED_2D, PREDICTED_SURROGATE, or INDEPENDENTLY_VALIDATED. 2D forces and surrogate predictions are not CdA. 38–40 km/h is a simulation or test condition, not a measurement of the rider. Do not present 20–30 FPS UI rendering, 5 Hz surrogate updates, surrogate error targets or CFD mesh convergence as achieved results until actual validation is recorded.

Webcam inference is limited to a defined ladder: direct geometry and quality, conditional CdA/power, 2D numerical screening, independently fitted CdA, then optional 3D/CFD/surrogate evidence and constrained optimization. Direct frontal masks do not identify pressure or wake. Side masks do not identify frontal area or 3D drag. A 2D force or surrogate result cannot be promoted to cyclist CdA without independent evidence.
