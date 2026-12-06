# ADR 0002 — staged hybrid 2D aerodynamic evidence

Status: accepted design, implementation partial. Date: 5 December 2026.

Context: potential flow cannot reproduce viscous separation, recirculation or net drag. The project still uses one webcam and a local CPU runtime. A lateral projection is not a true aerodynamic section.

Decision: retain front/potential MVP, then add ideal pressure and Thwaites risk, benchmarked D2Q9 LBM as primary viscous branch, optional independent NS2D and tuft experiments, and independent Garmin FIT/CSV field CdA. All numerical solvers operate on frozen, normalized side masks; a bounded asynchronous job API and separate provenance prevents stale overlays. Explicit simulated/physical Re and low-Mach stability screening are mandatory. The initial reference diagnostics do not implement LBM/NS time stepping. Actual gains require independent CdA evidence. No 3D solver or GPU requirement in this phase.

Alternatives: immediate full 3D CFD rejected for geometry and compute requirements; decorative flow rejected for scientific validity; LBM only rejected because fast potential feedback and field evidence remain useful. Optional NS branch provides independent numerical cross-check, not an MVP blocker.

Consequences: additional validation gates and computational cost; reduced-Re simulations are exploratory, not quantitative cyclist drag. No conversion of 2D force to CdA. The field branch can proceed independently after metrology. Existing Docker/Dev Container remains the runtime foundation; extra dependencies require justified reviewed changes.
