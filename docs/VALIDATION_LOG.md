# Validation log

## Delivered baseline
- Existing source copied from v0.1. Added `--host`, `/healthz`, Dockerfile, Compose, VS Code Dev Container and agent instructions.
- Synthetic numerical tests: 6 of 6 passed (Python host). Native HTTP smoke: health, UI, background and 600-pixel synthetic frame passed.
- Docker image build/run: pending on host with Docker Engine.
- Webcam permissions, physical calibration, repeatability, GPU and field CdA: pending. No athlete performance measurements in this repository.

## v1.1 revision — native numerical verification, 5 December 2026
- Executed `python -m unittest discover -s tests -v` on the development host: 11/11 passed (6 legacy, 5 Flow2D), 0.338 s reported for this run. Versions: NumPy 2.3.5, OpenCV 4.13.0, SciPy 1.17.0.
- Circular cylinder: exact outer-ring potential, 201x201 grid, h=0.04 m, radius 0.5 m, U=10 m/s; normalized vector RMS 0.007062 over the stated exterior annulus. This is not a wall accuracy, cyclist or performance measurement.
- Tests cover uniform field, cylinder analytic field and flux imbalance, velocity scaling/trace invariance, enclosed pockets and invalid inputs. Broader grid/domain convergence, narrow geometry and near-wall trace tests still pending.
- Added SciPy CPU dependency, copied solver package into Dockerfile, Compose image tag 1.1.0; Docker engine unavailable, build/run unverified. Browser remains the legacy front-only application; no side API, live streamlines, camera remount pairing or physical measurements tested in this revision.

## v1.2 native numerical verification — 5 December 2026
- Ran `python -m unittest discover -s tests -v`: 17/17 passed in 0.332 s (11 original + 6 new). NumPy 2.3.5, SciPy 1.17.0, OpenCV 4.13.0. Original cylinder exterior normalized RMS remains 0.007062. No changes to original solver or application.
- New diagnostics tests: ideal Cp uniform flow and mask invalidity; constant-edge-speed Thwaites solution; analytic linear-deceleration threshold and stop; D2Q9 feasibility/scaling; invalid inputs. These are prescribed synthetic numerical tests, not validation of physical separation or pressure.
- LBM and NS stepping, wall force, wake extraction, contour/edge speed estimation, tuft tracking, field CdA and all live side UI/API features remain unimplemented. No benchmark drag or real aerodynamic result produced. Docker unavailable; updated Compose tag and existing Dockerfile not built/run here. Host camera, calibration and performance still pending. No new required dependencies.

## AV-001 Docker/host verification — 6 December 2026
- Native suite: `python3 -m unittest discover -s tests -v` — 17/17 passed in 0.593 s on Python 3.11.7.
- Docker Desktop: Docker 29.9.3, Docker Compose 5.7.0; `docker compose build` succeeded.
- Development image: `docker build --target dev -t aerovision-tt:1.2.0-dev .` succeeded; its build stage ran 17/17 tests in 0.616 s.
- Runtime image: `docker compose up -d` succeeded. The container reached healthy status, and `GET /healthz` returned `{"status":"ok"}` with HTTP 200.
- `GET /` returned HTTP 200 and served the existing browser application.
- Synthetic HTTP smoke: `/background` returned HTTP 200; `/process` returned HTTP 200 with a 22,400-pixel valid synthetic mask and JPEG overlay.
- Runtime image tag: `aerovision-tt:1.2.0`; image ID and repository digest `sha256:a1233c64f273b1a1166314677a5be06897325f2c36c0ddb3b09b241b45ce225b`.
- Runtime security inspection: non-root user `aero`, read-only root filesystem, all Linux capabilities dropped, `no-new-privileges` enabled.
- Compose publishes only `127.0.0.1:8765:8765`.
- Pending AV-001 browser evidence: host `getUserMedia` permission, live camera frame, background capture, reference scale, `/background` and `/process` smoke with real browser frames, and the browser/desktop result.
- Pending physical evidence: known-target calibration, repeatability, athlete sample, and field CdA. No physical or athletic measurement was recorded.

## AV-F01 browser lifecycle — 6 December 2026
- `python3 -m unittest discover -s tests -v`: 18 unittest cases passed, including a Node.js harness with five simulated browser lifecycle scenarios. These do not replace a real browser/webcam test.
- Docker rebuild and recreate succeeded. The updated runtime `/healthz` returned HTTP 200 and `GET /` served the AV-F01 FRONT/SIDE lifecycle UI.
- Updated runtime image: `sha256:675b320f5b56279f7d0961b4443e715a08b1d5f72e819f04d8f626a350ffa7ef`.
- FRONT/SIDE setup and invalidation are browser-only. SIDE flow, side mask and recording remain unimplemented; experiment pairing is not exported.
- Real camera permissions, remounting, unreported camera/crop changes, calibration, repeatability and physical validation remain unverified. No new measurements were produced.

## v2.0 documentation revision — 6 December 2026
- Extended `docs/TECHNICAL_PAPER.md`, `docs/IMPLEMENTATION_BACKLOG.md`, `AGENTS.md`, `docs/AI_AGENT_START.md` and `README.md` with the V2 digital-twin target.
- Added AV-014 through AV-024 to the backlog with dependencies and proposed evidence targets.
- Retained the mandatory sequential one-camera MVP; synchronized two-camera geometry remains a later optional phase, not a v2.0 prerequisite.
- Recorded distinct labels and scientific boundaries for illustrative, ideal, 2D simulated, surrogate-predicted and independently validated outputs.
- Documentation-only revision; no new solver, UI feature or physical measurement was implemented.

## Webcam inference revision — 6 December 2026
- Added a direct-to-independent inference ladder to the technical paper, backlog, README and agent instructions.
- Defined direct webcam outputs: frontal area, temporal stability, front pose features, side pose features and frozen 2D geometry.
- Defined higher-level outputs: conditional CdA/power, ideal/viscous 2D screening, independent field CdA, optional 3D CFD/surrogate and constrained position ranking.
- Explicitly excluded direct pixel-to-CdA, side-mask-to-frontal-area and 2D-force-to-cyclist-CdA inference.
- Documentation-only revision; no numerical, camera or physical validation gate was changed to passed status.

## GitHub publication and Docker cleanup — 6 December 2026
- Published repository to `https://github.com/rjamoriz/AeroVision_TT2.git` on `main`.
- Published commit: `69784d6` — `feat(av-f02): add side mask grid mapping`.
- Canonical Docker Compose runtime: healthy at `http://127.0.0.1:8765`.
- Runtime image digest: `sha256:f3fc5a984fc1bd3fde8967b4ae9b5ac88e9bbe0abf74a43741f19fcb415456a0`.
- Temporary source-mount deployment on port 8766 was removed after verification.

## AV-F02 frozen SIDE geometry — 6 December 2026

- Implemented only SIDE mask/grid mapping: `aerodynamics/flow2d/mapping.py`, local `/side/map` in `app.py`, and frozen-source/grid controls in `index.html`. Legacy `engine.py`, `/process`, background capture and offline flow/viscous solvers remain intact. No solve, streamlines, pressure, drag or optimization output was introduced.
- Added `tests/test_side_mapping.py`, `tests/test_side_api.py` and three SIDE cases in `tests/browser_lifecycle.test.js`. Coverage includes reversible facing transforms, metric isotropy, independently rounded padding, holes, conservative thin solids, topology/area changes, clipping, invalid inputs, bounded PNG/JPEG header decoding, background replacement, concurrency and stale-source suppression. Browser harness is simulated DOM/camera, not physical browser evidence.
- Native checkpoint: `python -m unittest discover -s tests -v` — 28/28 passed in 1.683 s, including 8/8 Node lifecycle scenarios, before the additional decoder test/final guards. A later full native/Node rerun was launched but moved to user-managed background; its output was not retrieved and no final result is asserted for that invocation.
- Final independently retrieved native run: `python3 -m unittest discover -s tests -p 'test_*.py' -v` — **29/29 passed in 1.856 s**, including **8/8 browser lifecycle scenarios**, zero skips. Repeated freezes retain setup/calibration identity while replacing source ID/generation; this is covered by the final browser test.
- Latest targeted checks: `python -m unittest discover -s tests -p 'test_side_mapping.py' -v` — 6/6 passed in 0.027 s; `node --test --test-name-pattern='SIDE' tests/browser_lifecycle.test.js` — 3/3 passed, including the frozen-canvas click guard.
- Docker Engine 29.9.3 available. Existing Compose runtime at `127.0.0.1:8765` was left unchanged. **No image build/rebuild was performed.** Current sources were tested and deployed using read-only mounts into the existing `aerovision-tt:1.2.0` image (`sha256:675b320f5b56279f7d0961b4443e715a08b1d5f72e819f04d8f626a350ffa7ef`); this is not an immutable AV-F02 release image.
- Docker test command:

```bash
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
  --mount "type=bind,src=$PWD/app.py,dst=/app/app.py,readonly" \
  --mount "type=bind,src=$PWD/index.html,dst=/app/index.html,readonly" \
  --mount "type=bind,src=$PWD/aerodynamics,dst=/app/aerodynamics,readonly" \
  --mount "type=bind,src=$PWD/tests,dst=/app/tests,readonly" \
  aerovision-tt:1.2.0 python -m unittest discover -s tests -v
```

- Docker suite: 29 unittest cases, 28 passed and 1 skipped (Node absent in runtime), 1.355 s. Existing cylinder normalized exterior RMS remains 0.007062. Final metric-range guard changes were additionally covered by the targeted native mapping run above.
- Current-source local deployment:

```bash
docker run -d --name aerovision-av-f02 --read-only --cap-drop ALL \
  --security-opt no-new-privileges --init -p 127.0.0.1:8766:8765 \
  --mount "type=bind,src=$PWD/app.py,dst=/app/app.py,readonly" \
  --mount "type=bind,src=$PWD/index.html,dst=/app/index.html,readonly" \
  --mount "type=bind,src=$PWD/aerodynamics,dst=/app/aerodynamics,readonly" \
  aerovision-tt:1.2.0
```

- Container `aerovision-av-f02` is running/healthy, non-root `aero`, read-only root, all capabilities dropped, no-new-privileges, loopback-only port 8766. Open **http://localhost:8766** for current-source AV-F02; 8765 remains the older Compose deployment. Stop this new container with `docker stop aerovision-av-f02`. Mounted source changes require restart to reload Python modules.
- Initial readiness curl hit an empty reply during startup; subsequent `curl --retry 5 --retry-all-errors --retry-delay 1 --fail --silent http://127.0.0.1:8766/healthz` returned `{"status":"ok"}`. Synthetic Docker smoke verified HTTP 200 for health, UI, background, `/side/map` and legacy `/process`: grid `[35,60]`, `h_m=0.02`, one preserved hole, explicit mirror, 1000 foreground pixels. No raw images were written.
- Pending: real browser camera permissions/remounting, held-out mask/trainer quality, lens/metric calibration and repeatability. Conservative rasterization may merge subcell gaps/holes; visible topology warnings require refinement, not acceptance as physical evidence. Source/setup/calibration IDs are client provenance; only background identity is server-checked, and legacy state is still single-user/single-tab. AV-003/005 and physical release gates remain unpassed. Engram/Pylance deferred tools were searched but unavailable; no external service was used.
- Exact changed files: `app.py`, `index.html`, `aerodynamics/flow2d/mapping.py`, `tests/test_side_mapping.py`, `tests/test_side_api.py`, `tests/browser_lifecycle.test.js`, `README.md`, `docs/FLOW2D_SPECIFICATION.md`, `docs/IMPLEMENTATION_BACKLOG.md`, `docs/AI_AGENT_START.md`, `docs/TECHNICAL_PAPER.md`, `docs/VALIDATION_LOG.md`. No dependency, solver, engine or Docker configuration changes.
