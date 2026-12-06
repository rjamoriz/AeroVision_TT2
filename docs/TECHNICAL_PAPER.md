---
title: "Computer Vision and AI-Based Aerodynamic Optimization of Time-Trial Cyclists"
subtitle: "Single-webcam metrology, potential flow, boundary-layer analysis and viscous 2D simulation"
author: "AeroVision TT Research Project"
date: "5 December 2026 | Working paper and engineering specification v1.2 / v2.0 roadmap"
lang: en-GB
geometry: margin=24mm
fontsize: 11pt
colorlinks: true
linkcolor: NavyBlue
urlcolor: NavyBlue
numbersections: true
toc: true
toc-depth: 2
---

# Abstract

The aerodynamic performance of a time-trial cyclist depends on the coupled rider–bicycle geometry, relative airflow, equipment and the rider's ability to sustain power in a given posture. This paper proposes a local-first experimental platform, AeroVision TT, that measures the projected frontal silhouette of the complete system using a calibrated monocular camera, quantifies uncertainty and temporal stability, and uses the resulting data to select candidate postures for independently validated aerodynamic testing. The v1.1 MVP uses the same camera sequentially in frontal and lateral positions: the frontal view estimates area, and the lateral view defines a simplified two-dimensional obstacle for numerical potential-flow streamlines. A single RGB image is not sufficient to identify the aerodynamic drag coefficient; hence the platform explicitly separates projected area, assumed-coefficient drag-area estimates, and independently measured drag area. A staged architecture combines browser-based webcam acquisition, Python/OpenCV processing, a containerized numerical engine, and reproducible experiment manifests. Future extensions include pose estimation, multiview reconstruction, computational fluid dynamics (CFD), field power-based drag estimation, and constrained optimization. The initial prototype implements fixed-background segmentation and planar metric scaling, with synthetic numerical verification. Absolute frontal-area accuracy, physical-camera operation, and aerodynamic improvement are not yet established. The v1.2 extension adds ideal pressure diagnostics, laminar boundary-layer screening, reduced-Reynolds-number D2Q9 LBM, an independent 2D Navier–Stokes branch, wake diagnostics, optional tuft experiments and a detailed independent field CdA protocol. This document serves both as a research protocol and as an implementation specification for AI-assisted development within Microsoft Visual Studio Code.

**Keywords:** cycling aerodynamics; time trial; projected frontal area; drag area; computer vision; camera calibration; OpenCV; Docker; CFD; biomechanical optimization.

**Status and scope.** This is a working technical paper, not a peer-reviewed experimental result. All performance examples and acceptance thresholds are illustrative or proposed unless explicitly labelled as verified. The repository retains the CPU frontal prototype and Docker configuration and includes an offline numerical Flow2D reference solver. AV-F01 provides an implemented browser FRONT/SIDE lifecycle; AV-F02 adds frozen lateral mask/grid mapping and a local geometry-only endpoint. Potential-flow API integration and physical validation remain to be implemented. Version 1.2 additionally delivers offline ideal-pressure, Thwaites and lattice feasibility diagnostics; full viscous solvers, tuft tracking and field import are specified, not implemented.

# AeroVision TT v2.0 target roadmap

The v2.0 objective is a real-time, local-first aerodynamic digital twin of the combined rider and bicycle. It combines validated computer vision, an extendable numerical-flow stack, 3D geometry, CFD or surrogate evidence, independent CdA validation and constrained posture optimization. This is a research target, not a description of currently available software.

The mandatory MVP remains one conventional webcam sequentially in FRONT and SIDE positions. FRONT is used for projected frontal area and for biomechanical measures such as shoulder width, elbow separation and head exposure. SIDE is used for torso inclination, helmet alignment, hip angle and back curvature. Sequential timestamps and independent calibrations are not synchronized stereo measurements.

Two cameras or calibrated 3D reconstruction may become optional later acquisition methods for a deformable visual hull or CFD-ready geometry. They must not replace the one-camera MVP or be presented as synchronized without crank-phase calibration and held-out geometric validation.

## Camera roles and future outputs

| Camera role | Implemented or target output | Scientific boundary |
|:--|:--|:--|
| FRONT | Rider+bicycle projected area, shoulder and elbow geometry, head exposure, time-series repeatability | No unique CdA, pressure field or wake |
| SIDE | Sagittal pose, helmet alignment, back curvature and frozen 2D obstacle | No frontal area, 3D shape or real separation |
| Optional later views | Calibrated visual hull, metric surface reconstruction and orthographic yaw projections | Requires intrinsics/extrinsics, synchronization and geometric validation |

## Digital-twin capability layers

1. **Data capture and metrology:** real-time segmentation, intrinsic and extrinsic calibration, quality gates, timestamps, trial identity and mask provenance.
2. **Physical metrology:** independent field or wind-tunnel CdA, validated rolling resistance, atmospheric conditions and posture constraints.
3. **Numerical screening:** CPU potential flow, ideal pressure coefficient, laminar boundary-layer risk and reduced-Reynolds LBM or Navier-Stokes comparison.
4. **3D CFD:** parametric mesh database, converged Reynolds-number-aware simulation, documented boundary conditions and independent validation.
5. **Surrogate modeling:** PhysicsNeMo or another benchmarked neural operator trained on validated CFD datasets, with uncertainty and out-of-distribution detection.
6. **Optimization:** multiobjective screening of projected area, predicted drag evidence, comfort, visibility, sustainable power and biomechanical feasibility.

Pose changes must be constrained and evaluated prospectively. A change such as lowering the head, narrowing the elbows or moving the hydration system may also affect vision, comfort or measured CdA. Never recommend extreme posture solely because a simulated area or wake metric decreases.

## Webcam-derived inference contract

Webcam recordings do not directly identify CdA. The application can use their outputs only at the evidence level stated below.

| Webcam source | Currently defensible inference | Required extension for stronger inference |
|:--|:--|:--|
| FRONT binary mask | Projected rider+bicycle area, temporal stability, clipped-mask rejection and relative position differences | Intrinsic calibration, known-area validation and repeatability study |
| FRONT + assumed Cd | Conditional CdA model and still-air aerodynamic power | Never presented as measured CdA or a real athlete gain |
| SIDE binary mask | Frozen 2D obstacle, ideal streamlines, ideal Cp and laminar separation-risk screening | Solver grid, numerical verification and boundary-converged domain |
| SIDE pose landmarks | Torso and hip angles, helmet alignment, back curvature and lateral configuration cues | Manual or multi-session landmark validation and confidence gates |
| FRONT/SIDE paired repeats | Matched position-level area and screening observations | Independent CdA, matched equipment/power/cadence and block-level uncertainty |
| Optional fan or tuft clips | Projected tuft direction, reversal fraction and oscillation observations | Anemometry, safe airflow setup and annotated validation |
| Optional 3D calibrated geometry | 3D CFD reference shape and orthographic yaw projections | Extrinsic calibration, synchronized or phase-matched acquisition and geometric validation |
| CFD or surrogate field | Pressure, 3D velocity, vorticity and candidate force estimates | Mesh/solver convergence, held-out surrogate validation and independent experiment |

The most immediate optimization use of webcam data is not to estimate CdA directly. It is to:

1. Measure repeatable projected-area changes between matched configurations.
2. Preserve the same posture and crank-phase context across independent repeats.
3. Generate a frozen SIDE mask for the CPU ideal-flow and later LBM/NS screening stack.
4. Compare candidate geometry for adverse gradient, 2D wake or pressure-risk indicators without converting them into cyclist CdA.
5. Select only safe and comfortable candidates for independent field or wind-tunnel CdA validation.
6. Update an uncertain Pareto model only after candidate results are verified; never optimize solely toward lower pixels, lower ideal velocity or lower 2D force.

Suggested position variables that can be inferred or constrained from sequential webcam data include head height, helmet direction, elbow separation, shoulder narrowing, hand/arm spacing, torso inclination and hydration-system projection. Hip angle and back curvature require validated side pose landmarks, not a single silhouette-derived estimate.

## Navier-Stokes and Lattice Boltzmann targets

The incompressible Navier-Stokes equations remain the reference viscous formulation:

$$
\partial_t \mathbf u + (\mathbf u\cdot\nabla)\mathbf u
=-\frac{1}{\rho}\nabla p+\nu\nabla^2\mathbf u,
\qquad
\nabla\cdot\mathbf u=0.
$$

D2Q9 LBM is an intermediate two-dimensional viscous research branch. It may provide reduced-Re unsteady velocity, vorticity and wake indicators for frozen silhouettes. It cannot be labelled race-speed CFD merely because the physical airspeed input is 38–40 km/h. Numerical Reynolds number, physical Reynolds number, lattice Mach number, boundary conditions, force conventions and convergence must be reported separately.

The optional Navier-Stokes branch must use matching geometry, physical or numerical Reynolds number, boundary conditions and averaging windows before cross-comparison with LBM. Both branches produce 2D force per unit span, not cyclist CdA.

## Virtual wind-tunnel interface

The v2.0 interface may display separate views for streamlines, ideal pressure, viscous velocity, vorticity, wake probes and CFD reference fields. It may support a reference/candidate position, 38–40 km/h displayed input, yaw only after validated 3D CFD or experimental evidence, and freeze/solve controls.

Live updates may animate numerical visualization, but the interface must not imply real-time physical airflow without a current solved field and a valid source mask. Synthetic, ideal, simulated, predicted and experimentally validated values require distinct labels and legends.

## Initial v2.0 engineering targets

These targets are proposed and not achieved unless independently recorded:

| Capability | Proposed target |
|:--|:--|
| Simplified airflow visualization | 20–30 FPS after numerical solve, with solve/render rates reported separately |
| AI aerodynamic field updates | At least 5 Hz only after measured surrogate latency and accuracy gates |
| Surrogate CdA error versus reference CFD | 5% or better on a held-out and out-of-distribution-aware test set |
| Velocity-field normalized RMSE | 10% or better for a specified benchmark and same geometry/BC |
| Out-of-distribution geometry detection | Required before surrogate inference or recommendation |
| CFD mesh convergence | Required on three systematic refinements |
| Independent experimental CdA | Required for any real drag improvement claim |

These thresholds do not establish actual athlete performance. Surrogate quality must be validated against independent CFD and physical data rather than its own training set.

# Research motivation and objectives

Aerodynamic drag is often the largest resistance term in fast cycling on level terrain. A reduction in drag area can therefore improve speed at the same mechanical power, or reduce required power at a fixed speed. The time-trial posture reduces exposed body area, but the flow around the helmet, shoulders, forearms, torso, legs and bicycle also depends on their spatial arrangement. Wind-tunnel, field and CFD research has established the importance of both position and equipment [1–4]. For long-distance triathlon, aerodynamic gains must be considered alongside sustainable power, vision, steering, thermal comfort and the subsequent marathon.

The reference application is a Specialized Transition time-trial bicycle on an indoor trainer, with a forward-facing camera at nominal zero yaw. The framework should be independent of bicycle brand, athlete, camera vendor and operating system. The first experimental objective is not the minimum possible area: it is a reproducible measurement of how posture changes affect the full rider–bicycle silhouette during pedalling.

The research questions are: (i) what is the repeatability and absolute accuracy of a low-cost monocular measurement? (ii) what part of the observed area change is due to perspective, segmentation and crank phase? (iii) which posture variables reliably reduce projected area? (iv) does a reduction transfer to independently measured drag area at relevant yaw angles? (v) can a lower-drag posture preserve sustainable power and comfort? The associated hypotheses are that controlled acquisition enables repeatable relative area comparisons, that area reduction is an informative but imperfect proxy for CdA, and that constrained optimization can identify a superior feasible posture. These hypotheses require prospective experimental evidence.

| Quantity | Symbol | Unit | Source |
|:--|:--|:--|:--|
| Projected area | $A$ | m² | Calibrated vision |
| Drag coefficient | $C_d$ | 1 | Assumed or derived |
| Effective drag area | $C_d A$ | m² | Model or independent test |
| Drag force | $F_d$ | N | Fluid-force model |
| Aerodynamic power | $P_a$ | W | Mechanical model |
| Frontal-area stability | $\sigma_A$ | m² | Time series |
| Elbow separation | $d_e$ | m | Calibrated image / 3D |
| Torso and hip angle | $\theta_t,\theta_h$ | deg | Side-view or 3D |

# Aerodynamic governing equations

## Definitions and identifiability

Let $A$ be the orthographic area projected onto the plane normal to the specified flow direction. Let $C_d$ refer to the same reference area, geometry, Reynolds number and flow condition. For steady uniform relative airflow of magnitude $U$,

$$ F_d = \frac{1}{2}\rho U^2 C_d A, \qquad C_d A = \frac{2F_d}{\rho U^2}. $$

At zero yaw and in still air, $U=v$, where $v$ is ground speed. Aerodynamic mechanical power is then

$$ P_a = F_d v = \frac{1}{2}\rho C_d A v^3. $$

The cubic expression is not generally valid in wind. Define the relative flow vector as $\mathbf{u}=\mathbf{v}-\mathbf{w}$ for ground velocity $\mathbf{v}$ and wind velocity $\mathbf{w}$ in a common frame. With positive longitudinal resistance $F_x$, the mechanical contribution is $P_a=F_x v$. If a longitudinal force coefficient is used, $F_x=\frac12\rho U^2(C_x A)_\beta$, with yaw $\beta=\operatorname{atan2}(u_y,u_x)$. Side force and its projection must be included if using a wind-axis drag coefficient rather than a bicycle-axis coefficient. Report the coefficient convention explicitly. The initial dashboard supports only still-air power estimates.

For independently measured drag area $G=C_dA$ in a matched configuration, an effective coefficient can be derived as $C_d=G/A$. For camera-only data, use $\widehat G=A_{est} C_{d,assumed}$, label it conditional, and never describe it as a measurement. At fixed assumed $C_d$ the relative change in $\widehat G$ equals the relative change in area; real $C_d$ may increase or decrease with posture. Two silhouettes can have equal area but different pressure distributions and wakes. Thus no universal map from RGB frontal area to Cd is physically identifiable [1,2].

## Mechanical power and race relevance

For a simplified bicycle-axis power balance, neglecting lateral work and using an equivalent inertial mass $m_{eff}$, drivetrain efficiency $\eta$, system mass $m$, road slope $\gamma$, and rolling coefficient $C_{rr}$:

$$ \eta P_{crank}=P_a+mgC_{rr}\cos\gamma\,v+mg\sin\gamma\,v+m_{eff}v\dot v. $$

This model omits bearing, drivetrain variability and other losses beyond the stated efficiency term. In steady level still-air conditions, solve the monotonic cubic for speed at fixed crank power. Inputs require matched units and physical ranges; never extrapolate a flat-course model to a hilly or windy race as a time prediction. Air density can be measured or estimated from pressure, temperature and humidity; the dry-air approximation is $\rho=p/(R_dT)$ with $R_d\approx287.05$ J/(kg K). Report atmospheric assumptions and sensor uncertainty.

A reduction from $A=0.400$ to $0.360$ m² at an assumed $C_d=0.65$ implies model drag areas of 0.260 and 0.234 m². At 40 km/h and $\rho=1.225$ kg/m³, aerodynamic power changes from 218.45 to 196.60 W. The 21.84 W difference is conditional, not a measured athlete gain.

| Speed (km/h) | Baseline W | Candidate W | Saving W |
|--:|--:|--:|--:|
| 35 | 146.34 | 131.71 | 14.63 |
| 38 | 187.29 | 168.56 | 18.73 |
| 40 | 218.45 | 196.60 | 21.84 |
| 45 | 311.04 | 279.93 | 31.10 |

## Sensitivity and uncertainty

For $G=C_d A$, first-order propagation is

$$ u_G^2=C_d^2u_A^2+A^2u_{C_d}^2+2AC_d\,\mathrm{Cov}(A,C_d). $$

For independent density, drag area and speed, $(u_{P_a}/P_a)^2\approx(u_\rho/\rho)^2+(u_G/G)^2+9(u_v/v)^2$. Correlations add covariance terms. The uncertainty of an assumed coefficient is not made small by a precise area measurement. For independently measured $G$ and area, use the quotient sensitivity for $C_d=G/A$ and retain covariance if derived from common data. Record standard uncertainty and coverage assumptions; a confidence interval from repeated frames alone cannot describe absolute systematic bias.

# Computer vision and metrology

## Projected silhouette and camera geometry

Define $M(x,y)\in\{0,1\}$ as the visible union of the rider and bicycle masks. Occlusion is counted once, and holes that are physically open to the background remain unfilled. The trainer and environment are excluded. For image width $W$ and height $H$,

$$ N_p=\sum_{y=1}^{H}\sum_{x=1}^{W}M(x,y),\quad M=M_{rider}\lor M_{bike}. $$

A pinhole camera maps a scene point to pixel coordinates via $\lambda \tilde{\mathbf p}=K[R\mid t]\tilde{\mathbf X}$, where $K$ contains intrinsics, $R,t$ encode extrinsics and $\lambda$ is depth in camera coordinates. Intrinsic lens distortion must be corrected before applying a metric model. In the first prototype, a rigid reference of length $L$ metres spanning $d$ pixels sets $s=L/d$ m/px. For square pixels and a frontoparallel calibration plane,

$$ A_{est}=N_p s^2. $$

For instance, 360,000 foreground pixels at 0.001 m/px correspond to 0.360 m². Count foreground pixels, not bounding box area. An isotropic scale is invalid if significant anisotropy or unrectified obliquity remains. A planar homography can map image pixels to a reference plane; it cannot correct the varying depth of a cyclist.

## Perspective and depth-induced bias

For a locally frontoparallel patch at distance $D+\Delta z$ with a calibration plane at $D$, the planar-scale area estimate satisfies approximately

$$ \frac{A_{est}}{A_{true}}=\left(\frac{D}{D+\Delta z}\right)^2. $$

At $D=5$ m, patches 0.25 m farther or closer than the reference have local errors of approximately -9.3% and +10.8%, respectively. This patch expression ignores orientation, occlusion and changing visibility; it is not a global correction factor. Perspective can also cause apparent overlap between structures that would not overlap under orthographic projection. Photographic cyclist area measurements are known to be sensitive to camera/reference geometry [3]. Increasing working distance and using optical focal length to preserve framing reduces perspective sensitivity; digital zoom does not restore lost information. Absolute orthographic area requires a validated depth or multiview model, or a suitably validated far-field measurement geometry.

The calibration workflow is: lock camera resolution and camera geometry; acquire diverse checkerboard views spanning the field of view; estimate focal lengths, principal point and distortion coefficients; validate on independent frames; undistort consistently; then acquire a reference target in the representative measurement plane. A checkerboard fit alone does not demonstrate area accuracy. Store calibration ID, camera ID, resolution, crop, intrinsics, distortion, reference length, pixel endpoints, distance, date and held-out validation results. Invalidate calibration after a camera, resolution, crop or focus change that alters geometry. OpenCV's calibration tools implement the required estimation primitives [7].

## Segmentation pipeline

The MVP captures an empty reference scene with the trainer but without bicycle or athlete. Form a per-channel median from multiple background images. For current frame $I$ and background $B$, compute $D(x,y)=\max_c|I_c-B_c|$ and threshold $D\ge\tau$. Remove small connected components, optionally apply a small closing kernel, and enforce a manually selected region of interest. Closing is disabled by default to preserve real gaps; even component removal may erase narrow bicycle parts. Check masks visually for shadows, reflections, thin wheels, cables, spokes, and trainer artefacts. Reject clipped masks and empty or implausible observations. Static background capture including the bike would systematically omit static bicycle parts and is invalid for total area.

Later models may combine person/bicycle instance segmentation or prompted segmentation with deterministic background subtraction. Benchmark the complete union against manually labelled masks: intersection-over-union $IoU=|M\cap M^*|/|M\cup M^*|$, signed area bias, absolute area error, thin-part recall and failure rate. Use train/validation/test splits by session or athlete rather than adjacent video frames to prevent leakage. A high IoU does not guarantee sufficiently low area bias. Model weights, inference resolution, pre-processing, license and version are part of the experiment provenance. Neural segmentation should be introduced only when it improves a documented failure mode.

## Temporal sampling and uncertainty

Collect actual capture timestamps, not nominal camera FPS. The time-weighted average of valid observations may be estimated over continuous valid intervals by trapezoidal integration, with no interpolation across gaps beyond a declared maximum. Report covered duration, valid fraction, time-weighted standard deviation, quantiles and crank-cycle coverage. Reject runs with excessive missing time. The legacy prototype averages accepted frame values equally; irregular timing and 3–5 Hz nominal processing can alias cadence. A later target is at least 10 accepted frames/s at 1080p, measured on the host. Higher rates may be needed to resolve crank-phase effects; synchronize crank phase where feasible or randomize start phase across repeated runs.

For planar scale uncertainty, if $A=N_p(L/d)^2$ and the inputs were independent,

$$ \left(\frac{u_A}{A}\right)^2\approx\left(\frac{u_N}{N_p}\right)^2+4\left(\frac{u_L}{L}\right)^2+4\left(\frac{u_d}{d}\right)^2. $$

Add covariance and independent calibration, distortion, perspective and masking contributions as appropriate. Pixel-count uncertainty is not simply Poisson noise: boundary classification is structured and temporally correlated. Estimate it using manual labelling, sensitivity to thresholds, known-area artefacts and repeated sessions. Report systematic bias separately from repeatability. For baseline/candidate paired trials use differences of trial means, not individual frames as replicates. A paired confidence interval or block bootstrap is appropriate after checking sample size and dependence. Estimate minimal detectable change from a repeatability study; for two single independent measurements with common within-condition SD $s_w$, an approximate 95% difference threshold is $1.96\sqrt2 s_w$. Multiple paired repetitions have a different uncertainty and must be analysed accordingly.

# Experimental laboratory and study protocol

A forward-facing 1080p or 4K webcam, fixed tripod, uniform matte backdrop, stable diffuse lighting, indoor trainer and rigid known-length reference are sufficient for the first stage. Choose the longest feasible working distance, initially 4–6 m if space permits. Align the optical axis with the longitudinal bicycle axis, centre the relevant height, keep camera pitch/roll controlled and frame the full silhouette with margin. Use fixed exposure, focus and white balance if supported. Avoid ultra-wide lenses, moving shadows, mirrors and people. Ensure trainer stability and safe mounting. Remount the same camera perpendicular to the bicycle for SIDE trials, with an independent empty background, calibration and setup identity. A second camera is explicitly outside the MVP.

For each setup, record empty trainer scene, calibration reference and acquisition settings before mounting the bicycle in its fixed location. If trainer geometry shifts, reacquire. Inspect the mask with bike and rider present. Measure known planar targets at the centre, edges and multiple depths before evaluating an athlete. Record static and pedalling cases independently. Compare no-bike and bike-only frames to identify trainer and narrow-structure failure modes, but do not subtract a bike-only background for the full system.

Use a stable warm-up, then record 30–60 s per posture at matched power and cadence, three or more independently reset replicates. Randomize or alternate baseline and candidate trials (A/B/A or balanced blocks), and repeat the baseline after hardware or fit adjustments. Avoid order effects, fatigue, and changes to kit, helmet, hydration or lighting. Record power, cadence, RPE, comfort, head visibility and setup geometry. For promising candidates, progress to longer controlled steady-power blocks, then field validation. Stop a position trial if it impairs vision, steering, breathing, or causes pain; minimizing area is not a reason to adopt an unsafe posture.

| Trial family | Controlled change | Key outcome |
|:--|:--|:--|
| B0 | Current position | Baseline area / stability |
| H1–H2 | Head height / retraction | Area, vision |
| E1 | Elbow separation | Area, control |
| S1 | Shoulder narrowing | Area, comfort |
| A1–A2 | Hand height / extensions | Area, hip angle |
| T1 | Torso inclination | Area, sustainable power |
| K1 | Helmet orientation | Area, visibility |
| Q1 | Hydration placement | System silhouette |
| C1 | Feasible combined changes | Prospective validation |

# Software architecture and infrastructure

## Architecture principles

Use a modular monolith for the first release rather than premature microservices. Browser capture, image transport, calibration, segmentation, physics and analytics should be separated by typed interfaces within one service. Docker establishes runtime reproducibility and keeps OpenCV dependencies isolated. Keep CPU as the baseline; GPU inference, notebooks and CFD jobs are separate future profiles or workers. There is no need for Kubernetes, Kafka, Redis or a cloud database for one athlete and one local camera. Add infrastructure only where measured workload or requirements justify it.

```{.text}
HOST (Windows / WSL2 / Linux / macOS)
  Webcam -> Browser getUserMedia -> JPEG frames
  VS Code + AI agents -> repository / Dev Container
                      | localhost:8765
DOCKER                v
  Web UI + HTTP API (prototype -> FastAPI)
      -> calibration -> segmentation -> quality gates
      -> FRONT metrics / physics -> trial analytics -> dashboard
      -> SIDE obstacle -> Flow2D worker -> streamlines -> dashboard
      -> CSV export (now), SQLite / Parquet (later)
  Optional future services:
      inference GPU | Jupyter analysis | OpenFOAM batch jobs
```

The browser requests user camera permission via `getUserMedia()` and submits captured images to a same-origin local API. Localhost is treated as a trustworthy context by supported browsers [8]. No camera passthrough, privileged container or USB device mapping is required. The current backend is Python's lightweight threaded HTTP server, not a production server; the future API should be FastAPI with bounded requests, validated schemas, per-session state and explicit cancellation or backpressure. WebSocket binary transport may replace JSON base64 frames after profiling, with latest-frame policy and bounded queues. Do not accumulate unbounded video work if processing falls behind. Image capture and result timestamps distinguish latency from measurement time.

## Implemented and proposed modules

| Module | Responsibility | Status |
|:--|:--|:--|
| `index.html` | Browser capture, calibration, overlay, trial CSV | Existing |
| `app.py` | Local HTTP, image decode, background, processing | Existing + health |
| `engine.py` | Binary mask, scale and physics utilities | Existing |
| `aerodynamics/flow2d/` | CPU sparse potential solver and RK4 traces | Offline reference |
| SIDE capture / flow API | View state, paired trials, overlays | Frozen SIDE mask/grid implemented; solve/pairing planned |
| `tests/` | Synthetic numerical tests | Existing |
| `Dockerfile` / Compose | CPU container and localhost port | Configured |
| `.devcontainer/` | VS Code reproducible development | Configured |
| `calibration/` | Intrinsics, rectification and provenance | Planned |
| `vision/` | Mask backends, quality and timestamps | Planned |
| `domain/` | Typed models, uncertainty and physics | Planned |
| `experiments/` | Trial recording and statistics | Planned |
| `persistence/` | SQLite metadata, files and migrations | Planned |
| `biomechanics/` | Side pose and synchronized signals | Planned |
| `research/` | FIT, CFD and optimization | Planned |

Python 3.11, NumPy and OpenCV headless form the bootstrap. FastAPI, Pydantic, SciPy, pytest and Jupyter are recommended when justified by the backlog. A lightweight HTML/JS UI already works without a Node build; React/TypeScript can be introduced after API stability if it improves maintainability. PyTorch, MediaPipe or alternative model runtimes require compatibility benchmarking, explicit versions and license review. Windows Docker Desktop with WSL2 is a reasonable CUDA path for a supported NVIDIA GPU [9,10]; CPU mode must remain operational even if GPU acceleration fails.

## Runtime, Dev Container and deployment

The supplied Dockerfile defines a Python slim base, a non-root user and a separate development target with Git and tests. The runtime exposes port 8765 inside the container; Compose binds that port only to 127.0.0.1 on the host. The server binds to 0.0.0.0 *inside* the container, while native execution still defaults to loopback. A health check calls `/healthz`. The runtime uses a read-only root filesystem, a small temporary filesystem, dropped Linux capabilities and no-new-privileges. These controls do not replace application security or session isolation; keep the MVP local and single-user.

Start the runtime from the repository root:

```bash
docker compose build
docker compose up -d
docker compose ps
curl http://localhost:8765/healthz
```

Use the host browser at `http://localhost:8765`; grant camera permission and follow the calibration protocol. On Windows PowerShell, `Invoke-RestMethod http://localhost:8765/healthz` is an alternative to curl. Stop with `docker compose down`; export trial data first because the current state is ephemeral. No direct internet exposure is supported. If future remote access is needed, add TLS, authentication, authorization, origin checking, audit and data retention controls before exposure.

For agent-assisted development, install the VS Code Dev Containers extension, open the repository, and select *Dev Containers: Reopen in Container*. The supplied configuration builds the development target and runs unit tests after creation. Launch `python app.py --host 0.0.0.0` from the integrated terminal and access the forwarded port from the host browser. Do not run both runtime Compose and the development server on the same host port. No host Docker socket is mounted. VS Code Dev Containers provide a reproducible toolchain without forcing the browser or camera inside the container [11].

Docker has not been built in the current delivery environment, because no Docker executable/daemon is available. The dependency ranges are bootstrap ranges rather than a lockfile; record resolved versions, supported architectures, base image digest and vulnerability scan before declaring a reproducible release. Optional GPU containers require compatible driver/CUDA/PyTorch versions and a separate verified smoke test. Do not assume a GPU is needed for classical segmentation. Verify memory and latency rather than claiming real-time throughput.

## API contract and state management

The legacy API includes GET `/`, GET `/healthz`, POST `/background` and POST `/process`. Background state is in memory and shared within a process; this is acceptable only for a single local user. In the migration, introduce `/api/v1` resources. Proposed endpoints (not implemented):

| Method and route | Contract |
|:--|:--|
| POST `/sessions` | Create isolated setup session |
| POST `/sessions/{id}/calibrations` | Validate calibration and identity |
| POST `/sessions/{id}/background` | Store in-session reference |
| POST `/sessions/{id}/frames` | Process bounded frame + timestamp |
| POST `/sessions/{id}/trials` | Start trial with configuration |
| POST `/trials/{id}/stop` | Finalize accepted observations |
| GET `/trials/{id}/summary` | Return metrics and uncertainty |
| GET `/trials/{id}/export` | Export CSV + manifest |

A response must distinguish rejected data from numeric zero, include frame and calibration identifiers, timestamps and quality flags. Use SI units at engine boundaries and explicitly named units at API boundaries. A sample schema is shown below; values are synthetic.

```json
{
  "schema_version": "1.0",
  "frame_id": 42,
  "capture_time_s": 12.5,
  "calibration_id": "cal-001",
  "status": "valid",
  "foreground_pixels": 360000,
  "A_projected_m2": 0.36,
  "Cd_assumed": 0.65,
  "CdA_model_m2": 0.234,
  "CdA_measured_m2": null,
  "Cd_derived": null,
  "quality_flags": ["planar_scale_approximation"]
}
```

The server should validate finite inputs, image sizes, decoded dimensions before expensive processing where practical, valid MIME type, calibration validity, timestamps, request origin and host, and trial state. Set timeouts and concurrency limits. A calibration or segmentation-setting change must close or invalidate the current comparison group. Later background and calibration state must be isolated per session. The front end should show invalid/uncalibrated states, not stale values as live measurements.

## Persistence and reproducible experiments

Initially export CSV files before closing the session. Later use SQLite for experiment metadata and Parquet or CSV for numerical frames; local storage volumes should be opt-in and writable only where required. A manifest records session UUID, trial UUID, calibration UUID, code commit, container image digest, algorithm and parameters, timestamps, camera settings, posture and equipment, cadence/power, temperature/pressure, assumed coefficient, quality flags and data retention policy. Record derived metrics with model version, units and provenance. Raw frames or video must not be stored by default; if explicitly enabled, protect local storage, avoid committing images to Git and define a deletion workflow. Future research notebooks should consume immutable exported datasets and reproduce figures without needing the live camera.

# Single-webcam Flow2D virtual wind tunnel (v1.1)

## Sequential experimental design

The mandatory MVP uses exactly one RGB webcam, mounted sequentially in FRONT (optical axis along the bicycle) and SIDE (optical axis perpendicular to the bicycle) configurations. FRONT is used for zero-yaw projected area, assumed-Cd drag area and still-air power. SIDE supplies a silhouette obstacle for an approximate 2D longitudinal ideal-flow simulation. These are separate experiments, not synchronized stereo measurements. The side projection is not a true fluid cross-section. It does not identify a unique three-dimensional shape or the true velocity field. No longitudinal airflow prediction is inferred from a frontal silhouette, and no side pixel area is interpreted as frontal area.

Use two marked tripod positions, stable lighting, representative metric reference, and independent empty-trainer backgrounds and calibration. Record orientation and normalize side geometry so the bicycle faces left and the freestream goes left to right. Preserve mask holes, exclude trainer and floor artifacts, and reject clipping before grid padding. The side image may retain perspective bias; no orthographic accuracy is claimed. After any view change, stop/discard unfinished recordings, retain exported results, invalidate old background, calibration, ROI, live metrics and flow jobs, and increment generation. A fresh setup is required before accepting frames. The original front workflow remains usable.

Each position receives an experiment, position and configuration revision identifier. Both views share configuration and replicate identifiers, but each has a different setup, trial and calibration identifier. Acquire at least three independently reset trials of 30–60 s per condition per view, at matched power, cadence, equipment and posture instructions. Alternate reference and candidate conditions; repeat the reference after remount. Record actual timestamps, cadence and power when available, posture cues, crank phase (if available) and matching quality. These are condition-paired results, not frame pairs. A mismatch or unverified posture is explicitly flagged. Static or representative frozen side snapshots are used for each solve; time-averaged silhouettes do not represent physical geometries.

## Governing equations and boundary conditions

At low Mach number, incompressible flow is appropriate. For the intentionally inviscid, steady, irrotational, zero-circulation reference problem, define velocity potential $\phi$ such that

$$\mathbf{u}=\nabla\phi,\qquad \nabla\cdot\mathbf{u}=0,\qquad \nabla^2\phi=0.$$

The plane uses streamwise $x$ and upward $y$ (image row coordinates increase downward). Potential has units m²/s; velocity is m/s. At the stationary ideal obstacle surface $\partial\Omega_s$, enforce

$$\frac{\partial\phi}{\partial n}=\nabla\phi\cdot\mathbf{n}=0.$$

At the outer ring of a padded Cartesian domain, impose $\phi=U_\infty x$ at cell centres. This is a finite-domain approximation to uniform far-field flow, not an assertion that the boundary velocity is exactly uniform. Expand the domain and compare near-obstacle fields. The initial solution has no ground wall, wheel rotation or moving surface boundary; use padding below the wheels and explicitly label this approximation. Inlet speed is a user-selected simulation condition; trainer virtual speed does not measure air velocity. Yaw is out of scope. For $U_\infty=40/3.6$ m/s, $\rho=1.225$ kg/m³, dynamic pressure $q=\rho U_\infty^2/2\approx75.62$ Pa. At characteristic length 1 m and kinematic viscosity $1.5\times10^{-5}$ m²/s, $Re\approx7.4\times10^5$. Viscosity, separation and turbulence are therefore significant in real cyclist drag even though they are excluded here. Ideal potential flow around a closed body has no net drag under the classical steady unbounded assumptions (d'Alembert paradox); the computed lines cannot be used to calculate real Cd or rank actual drag [12].

## Discretization and streamline integration

Map the calibrated side mask onto square metric cells of spacing $h$, preserving aspect ratio, with explicit coordinate transform and padding. Start near 256 by 128 cells if the aspect ratio and extent allow; do not distort or crop geometry to hit this size. Test sensitivity to resolution, mask thresholds and loss of thin structures. Exterior connectivity excludes trapped 2D fluid pockets. For each interior fluid cell $P$, the finite-volume-like discrete Laplace equation is [13]

$$\sum_{N\in\mathcal{N}_f(P)}(\phi_N-\phi_P)=0.$$

Solid faces contribute zero flux; prescribed outer-ring potentials enter the right-hand side. Solve the resulting sparse linear system with SciPy initially; measure residual, discrete flux imbalance, convergence, time and memory. Reconstruct velocities by oriented face differences and averaging adjacent faces. Centre interpolation is for visualization; conservation is checked on faces. The offline implementation uses a sparse direct solver and omits disconnected fluid pockets. Unit freestream solutions can be cached and scaled linearly with speed for the same geometry. For a fixed geometry, streamline shapes are independent of positive inlet speed.

A streamline is tangent to the computed field; use arclength parameter $s$ and normalized velocity:

$$\frac{d\mathbf{X}}{ds}=\frac{\mathbf{u}(\mathbf{X})}{|\mathbf{u}(\mathbf{X})|}.$$

Integrate with fourth-order Runge--Kutta and steps no larger than half a cell, bilinear interpolation over fluid-only stencils, and termination at invalid domains, stagnation, obstacles or iteration limits. The reference implementation conservatively stops near solids rather than interpolating across them. Display arrows or animated particles following the numerical field, not decorative paths. Do not depict a turbulent wake, flow separation, pressure map or drag prediction in the MVP. A velocity legend may show normalized speed or m/s; dynamic pressure is an inlet scalar only.

## Numerical verification

For a circular cylinder radius $a$ with uniform flow along $x$, $r^2=x^2+y^2$ and $U=U_\infty$, the analytic solution [12] is

$$\phi=Ux(1+a^2/r^2),$$
$$u=U[1+a^2(y^2-x^2)/r^4],\qquad v=-2Ua^2xy/r^4.$$

Prescribe the exact analytic potential at the outer ring to isolate discretization error. Separately test uniform far-field truncation and grid convergence. The supplied offline reference test used a 201 by 201 grid, spacing 0.04 m, radius 0.5 m, and $U=10$ m/s. Normalized vector RMS error over $a+4h<r<2$ m was 0.007062 (0.7062% of freestream); it is an exterior-region numerical result, not a near-wall or cyclist accuracy claim. The five new reference tests and six legacy tests passed on the development host. Further convergence, physical mask validation and browser integration remain pending.

| Verification gate | Proposed acceptance target |
|:--|:--|
| Uniform field | $u=U$, $v=0$ to numerical precision |
| Cylinder exterior | Normalized vector RMS error at most 5% in stated annulus |
| Sparse solution | Relative residual and normalized cell flux imbalance at most $10^{-8}$ |
| Geometry and trace | No solid penetration; preserve valid exterior gaps |
| Resolution and extent | Document three resolutions and domain-size sensitivity |
| Mode and metadata | No FRONT flow or SIDE frontal CdA; no stale results |
| Runtime | Benchmark 1--5 solves/s aspirational; rendering 30 FPS target |

## Architecture, dashboard and implementation order

Keep a single local CPU runtime container and the browser-based webcam transport. The solver is independent of capture, segmentation and UI. Add a side-only asynchronous flow job using a bounded latest-snapshot queue; start with explicit Freeze and Solve, then add periodic updates after profiling. Store mask hash, view generation, source frame ID, setup and calibration, code version, grid spacing, transform, inlet velocity, boundary model, solver residual and source/solve timestamps. Discard stale generations; show the source snapshot beside the flow or hide the overlay if geometry drift makes it misleading. Export side-line JSON and flow diagnostics alongside front CSV and a manifest. Raw images remain opt-in. The front metrics panel must not display live side-derived area/CdA; linked historical FRONT values need explicit trial ID and pairing status. All quantities are provenance-labelled.

The user interface provides FRONT and SIDE modes, adjustable simulation airspeed, line count, grid resolution, overlay and freeze controls; no yaw control. The existing frontend and legacy API are retained pending integration. The detailed implementation contract, state machine, proposed API, export schema and test plan are in `docs/FLOW2D_SPECIFICATION.md`. The reference package is in `aerodynamics/flow2d/`; SciPy is added to the existing CPU container. AV-F01 through AV-F06 are the new required MVP work packages. The v1.2 hybrid methods below extend the project after the first MVP gate; additional cameras, 3D geometry, OpenFOAM, AI surrogate fields and quantum optimization remain later research extensions, not dependencies. Numerical ideal-flow output may help explain geometric changes but cannot establish improved CdA; independent field/wind-tunnel testing remains necessary.

# Hybrid potential-flow and viscous aerodynamic analysis (v1.2)


**Authority:** supplements the technical paper and Flow2D specification; supersedes their deferral of viscous research. AV-F01–F06 remain the first release gate. All v1.2 extensions are planned except explicitly listed offline reference functions. Exactly one RGB webcam, sequential FRONT/SIDE; local CPU Docker by default. No 3D CFD, GPU, extra camera or cloud dependency is required. The actual rider/bike wake is three-dimensional: a side projection extruded to infinite span is not a physical cross-section. No simulated 2D metric can be converted directly into real CdA or used alone to claim actual drag reduction.

## Capability and evidence contract

| Mode | Output | Provenance |
|---|---|---|
| FRONT | Area, temporal stability, assumed-Cd power | Vision estimate / conditional model |
| SIDE: potential | Ideal streamlines, velocity, Bernoulli Cp | Ideal numerical model |
| SIDE: boundary layer | Adverse gradient, laminar separation risk | Limited attached-layer approximation |
| SIDE: LBM | Unsteady velocity, recirculation, vorticity, 2D force | Viscous 2D numerical model |
| SIDE: Navier–Stokes | Independent numerical comparison | Viscous 2D numerical model |
| SIDE: tufts | Observed projected tuft motion under real fan airflow | Qualitative experimental proxy |
| FIELD | CdA fit and uncertainty from independent rides | Independent field estimate |

Potential flow is not evidence of separation. Vorticity is not itself turbulence; periodic shedding may be laminar. 2D turbulence lacks 3D vortex stretching and cannot be interpreted as the cyclist's actual turbulence. Tufts do not measure pressure, drag, or velocity magnitude. Indoor trainer speed is not airspeed. Missing, invalid, rejected, nonconverged and out-of-scope results must never appear as zero or successful metrics. A lower 2D force is a candidate-screening hypothesis only.

## Geometry and experiment lifecycle

Reuse v1.1 mode switch, metric calibration, background with trainer only, orientation normalization (front wheel left, inlet along +x), mask quality and generation invalidation. Retain true visible holes; do not close gaps to manufacture streamlines. Document static obstacle approximation, no rotating wheels, no moving ground, zero yaw. Preserve raw mask and separate cleaned solver mask, their hashes and transforms; report area change due to cleanup and downsampling. Use isotropic cells; pad upstream, downstream and transverse independently. Record domain limits in metres and in reference lengths; start with 5 L upstream, 10 L downstream and 5 L above/below for open-flow research, then test extent. A confined benchmark uses its published channel instead. Do not silently crop to budget. Reject clipped geometry, blocked inlet/outlet and excessive blockage. Start with frozen posture and crank phase, then multiple phase snapshots; do not treat averaged silhouettes as real bodies. Match front/side configurations using separate calibration IDs and paired replicate identifiers, not frame synchronization. Baseline/candidate: >=3 independent repeats, 30–60 s pedalling, matched cadence/power and equipment, randomized or counterbalanced order, repeat baseline after remount. Record actual matching quality and uncertainty.

## Potential-flow pressure and boundary-layer branch

Use existing `aerodynamics.flow2d.solve` and `trace`. For a steady inviscid zero-circulation field, with q = rho U_inf^2/2, calculate Cp = 1 - (u^2+v^2)/U_inf^2 and pressure relative to far field p - p_inf = q Cp. Render only finite exterior cells; keep solid and disconnected cells invalid. This is ideal pressure, not measured surface pressure. Do not integrate it as a real drag estimate. Surface extraction needs ordered contours, smoothed only within quantified uncertainty, outward normals and sampling at successively refined off-wall distances; cell-centre averages adjacent to staircase walls are not accurate surface velocities. Select stagnation point and separate downstream branches on each surface, use tangential external speed Ue > 0, unwrap arc length s, smooth derivatives with sensitivity tests, and flag sharp corners, reattachment, narrow gaps, ambiguous or multiply connected paths. Do not integrate across these events.

Bernoulli gives dp/ds = -rho Ue dUe/ds. Deceleration is an adverse pressure gradient; it is not proof of separation. Boundary-layer momentum integral:

$$\frac{d\theta}{ds}+(2+H)\frac{\theta}{U_e}\frac{dU_e}{ds}=\frac{C_f}{2},\quad H=\frac{\delta^*}{\theta},\quad C_f=\frac{2\tau_w}{\rho U_e^2}.$$

Implement a one-way laminar Thwaites screening model first:

$$\theta^2(s)U_e^6(s)=\theta_0^2 U_{e0}^6+0.45\nu\int_{s_0}^{s} U_e^5(\xi)d\xi,\qquad \lambda=\frac{\theta^2}{\nu}\frac{dU_e}{ds}.$$

Use a supplied positive Ue and initial momentum thickness; for a smooth stagnation point Ue ≈ a s, use the limiting theta^2 ≈ 0.075 nu/a to initialize at a positive s. Never divide by zero. Detect first lambda <= -0.09 as an empirical laminar separation-risk threshold; stop the attached solution and mark subsequent values invalid. For a smooth constant external speed with theta0=0, theta/sqrt(nu s/Ue)=sqrt(0.45) ≈ 0.671 vs Blasius 0.664 (roughly 1% difference). For an imposed linear deceleration, compare against independent quadrature and report derivative and step-size sensitivity. If adding a Cf/H closure, document fit range and verify wall shear trend. Optional Head entrainment turbulent closure, transition treatment and displacement coupling are separate research work; do not apply laminar criterion to a fully turbulent boundary layer. Helmet/back risk map is explicitly hypothesis-generating, particularly where rider flow is massively separated.

**Reference delivered:** `aerodynamics/viscous/diagnostics.py` computes ideal Cp, a prescribed-edge-speed Thwaites branch and lattice feasibility. It does not extract contours or estimate actual surface flow from the webcam. All contour extraction, overlays and turbulent closure remain planned.

## D2Q9 lattice Boltzmann solver (AV-V04 to V08)

### Equations and scaling

Use double precision NumPy reference implementation first, then profile Numba. Choose lattice coordinate y upward physically; array row increments downward, handled explicitly in streaming and vorticity. In lattice units delta x = delta t = 1, velocities e_i = (0,0), (1,0), (0,1), (-1,0), (0,-1), (1,1), (-1,1), (-1,-1), (1,-1). Weights 4/9, four 1/9, four 1/36; c_s^2 = 1/3. Opposite mapping [0,3,4,1,2,7,8,5,6].

$$ f_i^{eq}=w_i\rho[1+3\mathbf e_i\cdot\mathbf u+\tfrac92(\mathbf e_i\cdot\mathbf u)^2-\tfrac32|\mathbf u|^2], $$
$$ f_i(\mathbf x+\mathbf e_i,t+1)=f_i(\mathbf x,t)-\frac{f_i-f_i^{eq}}{\tau},\quad \rho=\sum_i f_i,\quad \rho\mathbf u=\sum_i f_i\mathbf e_i. $$

Pressure p_lu=c_s^2 rho_lu; use pressure differences, not absolute atmospheric pressure. For forcing use a consistent Guo-style forcing and half-step momentum correction or a separately verified implementation. Do not add a force term without recovering the intended macroscopic balance. BGK viscosity nu_lu=(tau-0.5)/3. For selected characteristic length L, N_L=L/h, U_lu=U_phys dt/h, Re_sim=U_lu N_L/nu_lu. Thus dt=U_lu h/U_phys and nu_phys_effective=nu_lu h^2/dt. Density scale rho_phys/rho_lu_ref; velocity conversion h/dt; pressure scale rho_scale(h/dt)^2. In 2D force per span converts as F'_phys = F_lu rho_scale h^3/dt^2. Prefer dimensionless drag to avoid ambiguity. Time is simulation time; not webcam capture time.

At U=40 km/h, rho=1.225 kg/m3, mu=1.81e-5 Pa s, L=1 m, Re_phys ≈ 752000. Example N_L=128, U_lu=0.05, target Re=100 implies tau=0.692; matching Re_phys would require tau≈0.500026, dangerously near the BGK limit at coarse resolution. Inlet Ma=U_lu/sqrt(1/3)≈0.087; local accelerated flow may exceed inlet Ma. Proposed conservative BGK screening policy: require tau >=0.53 and inlet Ma <=0.1; monitor maximum local Ma and report >0.1; stop/reject sustained or severe excursions (initial hard limit 0.2), density drift, nonfinite or invalid populations. These limits are screening choices, not a proof of stability. For N_L=128 and U_lu=0.05 the tau floor limits Re to 640. Start Re_sim=20, 100, 200; clearly label reduced-Re simulation, show Re_phys and Re_sim separately. Never silently change viscosity or label reduced-Re flow as race-condition CFD. Higher Re requires resolution, improved TRT/MRT collision, interpolated walls, and justified turbulence closure; MRT alone does not solve unresolved turbulence. GPU only after CPU benchmark parity. Even high-resolution 2D is not a 3D cyclist model.

### Boundaries, forces and stepping

Use half-way bounce-back on stationary fluid-solid links; record link-wise momentum exchange for obstacle only, not outer channel walls. For each post-collision distribution directed into solid, reflect to opposite direction at source fluid cell, transfer 2 f_i* e_i to the obstacle for stationary wall. Sum x and y link forces per timestep. Account for all diagonal links exactly once. Validate sign and known zero-net-force symmetries; improve curved wall accuracy with interpolated bounce-back after baseline verification. For inlet prescribe velocity via Zou/He or verified non-equilibrium reconstruction; outlet prescribe density/pressure or verified convective outlet, check reflections. Top/bottom use documented far-field/slip or benchmark no-slip; never use accidental wraparound `np.roll` at open boundaries. Explicitly handle corner reconstruction. Open-boundary balance accounts for actual inlet/outlet mass flux; don't demand total mass constant in open domain. No ground or wheel rotation in initial silhouette runs. Initialize equilibrium or verified converged state; ramp inlet if necessary, discard transient. Limit max iterations, time, RAM and result size; allow cancellation between step chunks. Use simulation time tU/L to judge transients, average drag after stable mean/periodic state, and sample enough shedding cycles (at least ten if stationary periodicity is established). If not settled, return partial diagnostics without accepted force statistics.

$$C_{d,2D}=\frac{F'_x}{\tfrac12\rho U_\infty^2 L_{ref}},\quad C_{l,2D}=\frac{F'_y}{\tfrac12\rho U_\infty^2 L_{ref}},\quad St=f_s L_{ref}/U_\infty.$$

Fix L_ref between compared positions (e.g. documented 1 m or bicycle wheelbase); never use changing area as normalization. Output F' N/m, dimensionless coefficients and their temporal mean/std, not cyclist force N or CdA m². Report time convergence, wall resolution, mass balance, residual/statistical stationarity, local Ma, density range, sampling window and discretization uncertainty. Validate drag against an independent control-volume balance or reference data for matching boundaries. A finite-volume or LBM solution that looks attractive but fails its numerical checks is not eligible for comparison.

## Alternative 2D Navier–Stokes branch (AV-V11)

For laminar incompressible flow with constant nu, use vorticity-streamfunction equations with x right, y up:

$$\omega=\partial_x v-\partial_y u,\quad \partial_t\omega+u\partial_x\omega+v\partial_y\omega=\nu\nabla^2\omega,$$
$$\nabla^2\psi=-\omega,\quad u=\partial_y\psi,\quad v=-\partial_x\psi.$$

Start with a rectangular lid-driven cavity or channel, second-order spatial differences and bounded advection; sparse Poisson solve at each step. Enforce wall streamfunction and wall vorticity consistent with no-slip, use stable time step (e.g. explicit diffusion nu dt/h² <= 1/4 and advection CFL subject to selected scheme). For exterior multiply connected masks, constant streamfunction on each body is not enough: circulation/flux constraints must determine constants and compatible wall vorticity. If unsuitable, use a staggered-grid pressure-projection finite-volume method with consistent pressure BC, no-slip, conservative fluxes and pressure recovery. Implement open boundary conditions and test domain effects before silhouette use. Derive force from pressure and viscous stress or full momentum control volume; vorticity alone does not give force. A 2D URANS/eddy-viscosity extension must declare closure (e.g. SST k-omega), inlet turbulence and wall resolution; do not present coarse laminar DNS as URANS or claim physical turbulence from vorticity. Compare LBM and Navier–Stokes only at same Re, geometry, BC, resolution study and averaging window. This branch is optional independent solver research, not a blocker for LBM or field CdA.

## Wake and separation diagnostics

Calculate omega = dv/dx - du/dy, with mask-aware derivatives and row sign. Show signed units 1/s and normalized omega L_ref/U. No derivative across solids or invalid cells. Streamlines integrate instantaneous fields; particles/pathlines integrate time-dependent velocity with correct simulation timestamps and interpolation. Display different labels; don't call unsteady particle trails streamlines. Define wake stations x/L_ref at fixed distances downstream of a common reference plane; compare mean normalized velocity u/U, velocity deficit 1-u/U, wake width using a declared threshold (e.g. 0.05) and region, recirculation area integral over connected downstream region where mean u < -epsilon U (epsilon default 0.01; sensitivity required), vorticity RMS and shedding frequency from lift signal or probe spectrum. Vorticity RMS is not turbulence intensity. Optional resolved unsteadiness u_rms/U is a 2D numerical statistic only. Wall shear zero and sign reversal may indicate 2D separation when wall resolution is demonstrated; do not label a reverse-flow pixel as wall separation. No claim that less vorticity or smaller wake width guarantees less drag.

A far wake with recovered static pressure, negligible transverse flux/stress and uniform inlet permits D'≈rho integral u(U-u)dy. Use actual dy, complete wake coverage and time-averaged momentum product (not product of means when fluctuating). Compare multiple stations and against momentum exchange; do not clamp negative deficits or omit bypass acceleration. If pressure recovery, boundary flux or unsteady terms are material, use full control-volume momentum balance (pressure, viscous stress, storage and all boundaries). Report wake-deficit index rather than drag if assumptions fail. Real cyclist wake integration would require 3D measurements of an entire plane, not one image (see TU Delft references below).

## Optional observed-flow module: tuft tracking (AV-V09)

Use one SIDE camera with actual airflow from a guarded fan, with secure short tufts on selected helmet/back/shoulder surfaces, kept away from drivetrain, wheels, trainer, fan, eyes and moving parts. Test stationary first; stop if anything detaches. Fan is optional, not part of MVP. Record fan location, setting, airspeed survey with an anemometer if available, lighting, background, geometry, frame rate and exposure. Baseline no-flow clip and repeated fan-on runs; indoor fan flow is nonuniform and not race-speed wind-tunnel flow. Track anchor and tip via high-contrast markers, optical flow (Lucas–Kanade) or contour segmentation; subtract camera/body motion with local reference markers. Reject occlusions and low confidence. Angle from anchor-to-tip in calibrated image plane, circular mean atan2(mean sin, mean cos), resultant length R and circular variance 1-R, reversal fraction relative to known local reference, oscillation spectrum below Nyquist, track acceptance fraction. Require manual labelled clips, static/no-flow and known-angle synthetic checks; proposed median angular error <=10° on visible tufts. Motion is evidence about projected tuft orientation, a qualitative attachment/unsteadiness proxy, not actual speed, separation map, turbulence intensity or drag. Compare against model cautiously and mark unmatched fan conditions.

## Independent field validation (AV-V10 / AV-010)

Use Garmin FIT export (optional parser isolated from core) or canonical CSV of t, power_W, speed_mps, elevation_m, distance_m, cadence_rpm, position ID, sensor/source and missing-value flags. Record mass, tyre pressure, Crr prior, drivetrain eta, calibrated power meter, density, wind and course. No automatic location upload. Inspect pauses, spikes, missing data, cadence and braking, enforce monotonic timestamps and unit conversions. Use lap-level energy closure rather than noisy instantaneous division. In still air:

$$\eta\int Pdt-\Delta(\tfrac12 m_{eff}v^2)-mg\Delta z=mg C_{rr}\int v\cos\gamma\,dt+\tfrac12\rho G\int v^3 dt.$$

For low slopes and no wind, virtual elevation follows from integrating residual energy / mg, with rolling term approximated by distance. Fit G=CdA and Crr with bounded weighted least squares over controlled loops or elevation profiles, or constrain Crr independently; include eta, density and speed uncertainty. Check identifiability/condition number; use multiple speeds. For wind use longitudinal apparent-wind force times ground speed, not relative-air-speed cubed; no yaw inference without measurements. Repeated safe sheltered closed-loop/out-and-back tests, no drafting, traffic hazards or unsafe riding posture, consistent equipment, reference/candidate/reference and randomized blocks. Exclude braking and traffic interruptions, use repeated sessions and hold-out laps. Report matched configuration, fitted CdA, CI/uncertainty, residuals, fit rank, sensitivity to wind/Crr/eta and minimum detectable change. Bootstrap independent trial blocks rather than video frames. If uncertainty interval for candidate-minus-reference includes zero, or change is below detectable threshold, report inconclusive. An independently estimated CdA can be joined to frontal A for derived Cd only under matched conditions. Synthetic test must recover known CdA and flag nonidentifiable single-speed fits; field observations remain required. Do not calibrate a 2D drag coefficient to a single rider run and then present it as independent validation.

## Integration, storage and dashboard contracts

Keep a modular monolith; `aerodynamics/flow2d/` unchanged, `aerodynamics/viscous/` for diagnostics and future boundary_layer, lbm, navier_stokes, wake modules; `experiments/tufts/` and `experiments/field_cda/` planned. Separate pure numerical functions from job transport. A typed common Field2D contract includes grid mask, h, physical x/y mapping, u/v, validity, model ID, source image generation and units; optional pressure/vorticity and time arrays. Do not pretend all solvers provide the same fields. Runtime local, non-root, loopback, read-only except optional explicit export volume. CPU workers use bounded queue (one running, one pending latest snapshot); no unbounded timestep stream. Potential solve can be frequent after profiling; boundary-layer analysis on demand; LBM/NS frozen snapshot jobs with progress and cancellation; no real-time promise. Start with CPU, profile elapsed time and peak RAM; optional GPU profile in separate image only after parity and hardware test. No new required dependencies for reference code.

Proposed API extension to existing v1.1 session API: POST `/api/v1/sessions/{id}/viscous/jobs` accepts method (`potential_pressure`, `thwaites`, `lbm_d2q9`, `ns2d`), SIDE setup/calibration, source snapshot/mask hash, generation, grid/BC, physical U/rho/mu/Lref, simulated Re, timestep budget, precision and diagnostics. GET `/api/v1/jobs/{id}` returns queued/running/completed/failed/cancelled/stale, progress and warnings; DELETE cancels. Validate per-model capability, local session ownership, finite bounded dimensions/steps, correct SIDE mode and generation. Unknown method 422, stale 409, queue full 429. Use shared v1.1 result validation; never let stale outputs overlay current video. Field import and tuft jobs are separate, with explicit user consent. Return JSON metadata plus bounded NPZ arrays (no pickle), no NaN JSON; encode invalid as null or separate masks. Persist SI units, software commit, solver/model version, grid/mask hash, both Re, Ma, tau, BC, time window, convergence, field provenance and limitations. Add `drag_2d_per_span_N_m`, `Cd_2d`, `Cp_ideal`, `separation_risk_laminar`, `tuft_observation`, `CdA_field_m2` as distinct fields; never alias 2D drag to `CdA_measured_m2`. Separate reference/candidate panels, same legend scales, validity badges and source snapshot. FRONT remains functional without SIDE extensions. Schema examples in `HYBRID_RESULT_EXAMPLE.json` are illustrative, not API implementation.

## Verification matrix and release gates

| Gate | Proposed evidence (not achieved unless recorded) |
|---|---|
| P | Existing cylinder potential test; Cp=1-U²/Uinf², analytic cylinder Cp=1-4 sin²(angle), wall sampling convergence |
| BL | Flat plate Thwaites vs analytic quadrature / Blasius; prescribed adverse gradient threshold and post-stop invalidity; no ambiguous contour result |
| LBM-1 | Equilibrium moments, periodic uniform conservation, no accidental wraparound, rest obstacle symmetry, viscosity scaling, Poiseuille profile L2 error <=2% target |
| LBM-2 | Lid-driven cavity Re=100,400 against Ghia et al.; cylinder Re=20 steady and Re=100 unsteady against matching published benchmark; compare drag, lift, St, pressure difference, not just plots |
| LBM-3 | Three resolutions and larger domains, averaging-window sensitivity, force balance, density drift <1% target and explicit mass flux error; target <=5% changes in mean Cd/St between finest grids, if feasible |
| NS | Manufactured solution, cavity profile, cylinder matched BC cross-check and grid/time convergence |
| SIDE | Physical remount, mask quality, orientation, job cancellation, bounded memory, stale suppression; independent tests for invalid inputs |
| Tufts | Manual annotated angles, rejection cases, motion correction and repeated fan conditions; no force claim |
| Field | Synthetic exact energy recovery, rank/uncertainty tests, repeated actual field runs, held-out agreement; no improvement claim until independent uncertainty gate |

Use benchmark-specific definitions: the Schäfer–Turek confined cylinder uses channel geometry and parabolic inlet, not unbounded uniform cylinder. For 2D-1 use the published Re=20 steady setup; for 2D-2 Re=100 periodic setup; freeze a reference case manifest including coordinates, inlet profile, reference mean speed, wall/outlet BC and force sign before selecting numerical targets. Compare against published intervals for the exact case, not numbers from a different domain. Record raw benchmark outputs, wall times and failures. Require synthetic and physical validation separately; v1.1 front/potential MVP gate before attaching new models to live UI. Model comparisons may be labelled exploratory even after numerical verification. Actual drag evidence requires independent field/wind-tunnel validation.

## Research reading list

- Thwaites-type momentum integral and limitations: *An extension of Thwaites' method for turbulent boundary layers*, Flow (2024), https://www.cambridge.org/core/journals/flow/article/an-extension-of-thwaites-method-for-turbulent-boundary-layers/A372BFAC4896C1E126A6BC75664DBF69 .
- He and Luo (1997), *A priori derivation of the lattice Boltzmann equation*, https://doi.org/10.1103/PhysRevE.55.R6333 .
- Zou and He (1997), *On pressure and velocity boundary conditions for the lattice Boltzmann BGK model*, https://doi.org/10.1063/1.869307 .
- Schäfer and Turek et al. (1996), *Benchmark computations of laminar flow around a cylinder*, https://doi.org/10.1007/978-3-322-89849-4_39 .
- Ghia, Ghia and Shin (1982), *High-Re solutions for incompressible flow using the Navier–Stokes equations and a multigrid method*, https://doi.org/10.1016/0021-9991(82)90058-4 .
- TU Delft, *Cyclist Aerodynamic Drag Analysis through Large-Scale PIV*, https://research.tudelft.nl/en/publications/cyclist-aerodynamic-drag-analysis-through-large-scale-piv/ .
- TU Delft, *Experimental Characterization of a Cyclist's Wake*, https://research.tudelft.nl/en/publications/experimental-characterization-of-a-cyclists-wake/ .
- *Validity and Reliability of an On-Bike Sensor System for the Determination of Aerodynamic Drag in Cycling* (2025), https://pmc.ncbi.nlm.nih.gov/articles/PMC12661900/ .

# Biomechanics, multiview and aerodynamic validation

## Pose estimation and 3D reconstruction

Frontal images provide apparent head height, elbow separation and shoulder-width proxies but do not identify sagittal joint angles reliably. Use the same calibrated webcam sequentially from the side for initial lateral analysis. Synchronized additional cameras are a later optional research phase. A torso inclination can be computed from the shoulder-to-hip vector in the sagittal plane; hip angle from vectors from hip to shoulder and hip to knee, using a dot-product angle and declared sign convention. Occluded landmarks and low confidence must be flagged; validate against manual annotations or an independent biomechanical system. Pose-model 3D outputs without metric calibration should not be treated as ground-truth geometry.

For multiview reconstruction, calibrate each camera's intrinsics and extrinsics, synchronize frames relative to crank phase, reconstruct a metric visual hull or surface, and validate against known shapes and held-out views. Visual hulls miss concavities and textureless/occluded regions; a pair of views does not guarantee a CFD-quality watertight surface. Use additional cameras or structured scanning if required. Render orthographic projections of the union at specified yaw angles. Quantify geometry uncertainty, surface completeness, scale and repeatability before CFD.

## Independent CdA from field data

Indoor trainer power does not measure aerodynamic drag because there is no corresponding free-stream bicycle speed or aerodynamic resistance load. Field trials require reliable power, speed, gradient, atmospheric density and wind assumptions; consistent tyres, pressure, drivetrain and equipment. With measured mechanical data and still-air conditions, solve the power balance for drag area:

$$ G=\frac{2(\eta P_{crank}-P_{rr}-P_{grade}-P_{acc})}{\rho v^3}. $$

This instantaneous estimator is sensitive to speed noise and grade errors; fit across controlled segments instead of relying on low-speed samples or noisy derivatives. Virtual elevation can integrate the energy balance and fit CdA/Crr using repeated closed or out-and-back courses with matched elevation endpoints and varying speeds. CdA and Crr can be correlated if speed range is limited; constrain or independently measure rolling resistance. Use sheltered courses, repeat in both directions, model wind if available, and quantify uncertainty. Validate on held-out runs. GPS altitude noise, accelerations, drafting, traffic, wind and power-meter calibration can dominate the estimate. Never derive CdA from frontal area alone or claim the trainer's virtual speed is an aerodynamic measurement.

## CFD research plan

Use the complete rider–bicycle geometry, including relevant helmet, cockpit and wheels, not simply a body silhouette. Define reference area, flow axes and yaw. At representative speed 11.1 m/s, characteristic length 1 m and kinematic viscosity $\nu\approx1.5\times10^{-5}$ m²/s, $Re=UL/\nu\approx7.4\times10^5$, so separation and turbulence are material. Start with steady incompressible RANS, such as a justified SST $k$–$\omega$ setup, then examine unsteady models when necessary. Implement geometry cleanup, domain size and blockage assessment, inlet turbulence, outlet, wall and moving-ground conditions, appropriate wheel rotation and pedal-phase assumptions. Use mesh-quality metrics, three systematic mesh refinements and force convergence; report wall treatment and $y^+$ distribution, sensitivity to domain, turbulence model, mesh and geometry. Research shows substantial cyclist drag sensitivity to near-wall resolution [4,5]. The numerical output is total force from pressure and viscous stresses integrated on rider/bicycle surfaces, with coefficients normalized to documented reference area. Compare to independent field/wind-tunnel data and account for measurement uncertainty. A rigid static CFD model is a surrogate for a dynamic athlete and must not be represented as exact race behaviour. Start with 0°, then representative positive and negative yaw values, e.g. ±5° and ±10°, with a justified distribution for later optimization.

# Optimization framework

Let $\mathbf{x}$ describe torso/head inclination, shoulder/elbow separation, hand height, aerobar stack and tilt, saddle position and equipment. Define the feasible set $\mathcal X$ by fit limits, sustainable power, vision, control, comfort and safety. The primary screening objective is low mean projected area with low instability. The final objective is lower independently validated drag area across relevant yaw and cadence, while maintaining physiological performance.

$$ \min_{\mathbf{x}\in\mathcal X} \left[\mathbb E_\beta[G(\mathbf{x},\beta)],\ \sigma_A(\mathbf{x}),\ P_{loss}(\mathbf{x}),\ D_{comfort}(\mathbf{x})\right]. $$

Use Pareto fronts or a weighted objective only with explicit scales and weights. Estimate $P_{loss}$ from controlled sustained-power testing, not from vision. Start with one-factor changes to identify feasible ranges, followed by a randomized factorial or space-filling design, a calibrated surrogate (e.g. Gaussian process) and constrained Bayesian optimization. Propagate uncertainty, penalize extrapolation, and validate selected candidates prospectively. Reserve a validation set independent of optimization. A low estimated area may be rejected if drag coefficient increases or if posture degrades endurance performance.

Optional later research may encode discrete fit configurations as binary variables with quadratic objective and feasibility penalties (QUBO), then compare classical exact/heuristic solvers against hybrid quantum methods on identical instances. Continuous parameters require explicit discretization; QUBO approximations of interaction effects must be validated against data. Quantum computation is not required for the MVP and no speedup is assumed. The research question is whether any method improves solution quality or evaluation efficiency under a fair compute and feasibility budget.

# Verification, validation and acceptance criteria

Verification asks whether the numerical/software implementation meets its specification; validation asks whether it measures the intended physical quantity. Synthetic images establish pixel counting correctness but not real-world accuracy. Use known rectangles, overlapping shapes, holes, clipped ROIs, static trainer patterns and invalid calibration. Check physics against analytic values and test finite ranges, input rejection and unit conversion. Integration tests should cover health, frame processing, malformed/oversize requests, state isolation, configuration invalidation and restart behaviour. Browser tests should include camera permission denial, resolution changes, disconnects, invalid masks and exports. Docker build and runtime tests should verify non-root user, loopback publishing, health and repeatability.

| Gate | Proposed acceptance target / evidence |
|:--|:--|
| G0 software | Synthetic tests pass; container builds; health 200; live camera permission and export |
| G1 calibration | Held-out planar area error ≤2%; reprojection RMS ≤0.5 px target; quantify depth error |
| G2 segmentation | Held-out IoU ≥0.95 and signed area bias within ±2%; thin-part and failure reporting |
| G3 timing | Target ≥10 accepted fps at 1080p; measure latency, coverage and cadence aliasing |
| G4 repeatability | Initial baseline trial-mean CV ≤2%; repeated resets, uncertainty and detectable change |
| G5 field validation | Independent CdA repeatability, matched conditions, wind/Crr sensitivity, uncertainty |
| G6 CFD/optimization | Mesh/model validation, held-out configurations and prospective improvement |

These thresholds are engineering targets, not demonstrated results or universally sufficient accuracy. A 2% repeatability CV may still make small aerodynamic differences indeterminate. Establish the uncertainty appropriate to the desired minimum change. Separate measurement bias, within-session variation and between-day setup variation. Release an absolute area accuracy claim only after an orthographic or otherwise defensible reference validates it. The MVP's model values are clearly distinguished from physical measurements. Record exact software versions, test commands, raw results, known failures, and skipped tests in `docs/VALIDATION_LOG.md`.

# Development work packages and agent governance

The repository's `AGENTS.md` is the canonical agent guardrail; `docs/IMPLEMENTATION_BACKLOG.md` gives dependency-ordered tasks and acceptance criteria. The `.github/copilot-instructions.md` file points GitHub Copilot agents to these documents. Other IDE agents can be explicitly asked to read them. Agent-generated changes must be reviewed as scientific software: no fabricated results, no new dependencies without a reason, no conflation of measured and modelled quantities, and no removal of working tests to make CI pass.

The sequence is: AV-001 container verification; AV-002 typed domain engine; AV-003 intrinsic calibration; AV-004 session API; AV-005 capture and quality; AV-006 trial analytics/persistence; AV-007 physical validation; AV-008 neural segmentation; AV-009 side-view biomechanics (sequential first, synchronized only in later research); AV-010 independent field CdA; AV-011 multiview reconstruction; AV-012 CFD worker; AV-013 constrained optimization. The AV-F01 to AV-F06 Flow2D workstream remains mandatory and takes priority over live viscous integration. The new AV-V01–V12 workstream follows its gates; AV-V10 (same as AV-010) may proceed independently after metrology, while V09 and V11 are optional. See the revised backlog. Each task has a testable exit condition; do not jump to AI/CFD before measuring and understanding baseline error. Implement one vertical slice at a time and preserve the usable application.

Use branches and small commits, unit and integration tests, CI on CPU, explicit API/schema versions, dependency locks and architecture decision records. A future CI pipeline can build the runtime image, run tests and dependency scans, and archive synthetic benchmark results. Physical tests run on the athlete's machine and are recorded separately. Raw camera data and credentials remain outside version control. The supplied starter is intentionally a small foundation, not a full production platform.

# Limitations and conclusions

A monocular RGB camera measures a perspective silhouette, not the flow field or drag coefficient. Depth variation, occlusion, lens distortion, segmentation errors, motion blur, camera drift, pedal phase and environmental changes can bias area. Relative posture comparisons are only defensible under matched acquisition and quantified repeatability; they do not prove a change in CdA. The initial software has a fixed background, approximate planar scale, low processing rate, in-memory shared state and no intrinsic calibration, pose model or independent field measurement. The Docker and Dev Container configurations require host verification; no image build or physical webcam validation was performed in the delivery environment. Future modules and targets are explicitly proposed, not implemented.

AeroVision TT establishes a practical route from reproducible image-based screening to physically validated aerodynamic optimization. A containerized CPU-first application provides a controlled starting point for software agents. The priority is to establish calibration, mask accuracy and trial repeatability, then use independent aerodynamic data to evaluate whether candidate positions deliver useful drag reduction without sacrificing sustainable power, comfort or control. Numerical 2D streamline visualization is an MVP capability, but its inviscid model cannot predict drag reduction or a real wake. The v1.2 hybrid workstream adds limited boundary-layer risk and viscous 2D model comparisons; these cannot establish actual drag reduction without independent field or wind-tunnel evidence. CFD, machine learning and optional quantum optimization are research extensions that should be justified by experimental evidence, not substitutes for measurement.

# References

1. Debraux, P., Grappe, F., Manolova, A. V., & Bertucci, W. (2011). Aerodynamic drag in cycling: methods of assessment. *Sports Biomechanics*. <https://pubmed.ncbi.nlm.nih.gov/21936289/>
2. Crouch, T. N., Burton, D., LaBry, Z. A., & Blair, K. B. (2017). Riding against the wind: a review of competition cycling aerodynamics. *Sports Engineering*. <https://doi.org/10.1007/s12283-017-0234-1>
3. Olds, T. S., & Olive, S. (1999). Methodological considerations in the determination of projected frontal area in cyclists. *Journal of Sports Sciences*. <https://doi.org/10.1080/026404199366046>
4. Defraeye, T., Blocken, B., Koninckx, E., Hespel, P., & Carmeliet, J. (2010). Aerodynamic study of different cyclist positions: CFD analysis and full-scale wind-tunnel tests. *Journal of Biomechanics*. <https://www.sciencedirect.com/science/article/pii/S002192901000059X>
5. van Druenen, T., & Blocken, B. (2024). CFD simulations of cyclist aerodynamics: Impact of computational parameters. *Journal of Wind Engineering and Industrial Aerodynamics*. <https://doi.org/10.1016/j.jweia.2024.105714>
6. Malizia, F., & Blocken, B. (2021). Cyclist aerodynamics through time: Better, faster, stronger. *Journal of Wind Engineering and Industrial Aerodynamics*. <https://doi.org/10.1016/j.jweia.2021.104673>
7. OpenCV documentation. Camera calibration. <https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html>
8. MDN Web Docs. MediaDevices: getUserMedia(). <https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia>
9. Docker Docs. GPU support in Docker Desktop for Windows. <https://docs.docker.com/desktop/features/gpu/>
10. Docker Docs. Develop with Docker Desktop using WSL 2 on Windows. <https://docs.docker.com/desktop/features/wsl/use-wsl/>
11. Microsoft. Developing inside a Container. Visual Studio Code documentation. <https://code.visualstudio.com/docs/devcontainers/containers>

12. Oregon State University. *Intermediate Fluid Mechanics: Potential Flows*. <https://open.oregonstate.education/intermediate-fluid-mechanics/chapter/potential-flows/>
13. NIST FiPy. *Finite Volume Method*. <https://pages.nist.gov/fipy/en/stable/numerical/discret.html>

# Appendix: repository entry points

The accompanying bundle contains the original experimental application, Docker bootstrap, Dev Container definition, this Markdown paper, an implementation backlog, validation log, Flow2D and viscous-flow specifications, offline potential solver and hybrid diagnostics, and agent instructions. Open the repository root in VS Code. For the first AI-agent task, ask the agent to read the paper and `AGENTS.md`, execute AV-001 verification only, and document actual outcomes rather than rewriting the application. This separation allows the paper to evolve independently while engineering decisions remain traceable.
