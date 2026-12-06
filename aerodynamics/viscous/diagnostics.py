"""Offline screening tools only; no measured drag or actual separation claims."""
from dataclasses import dataclass
import numpy as np
from scipy.integrate import cumulative_trapezoid


def ideal_cp(field):
    """Steady Bernoulli pressure coefficient, valid exterior fluid only."""
    U = float(field.speed_mps)
    if not np.isfinite(U) or U <= 0:
        raise ValueError('Positive freestream required')
    u, v, fluid = np.asarray(field.u), np.asarray(field.v), np.asarray(field.fluid)
    if u.shape != v.shape or u.shape != fluid.shape or fluid.dtype != np.bool_:
        raise ValueError('Inconsistent field')
    return np.where(fluid & np.isfinite(u) & np.isfinite(v), 1-(u*u+v*v)/U**2, np.nan)


@dataclass(frozen=True)
class LaminarScreen:
    theta_m: np.ndarray
    lambda_parameter: np.ndarray
    valid_attached: np.ndarray
    first_risk_index: int | None


def thwaites(s_m, ue_mps, nu_m2ps, theta0_m=0.):
    """Prescribed smooth positive edge speed on one downstream branch.

    Stops at the first empirical laminar separation threshold. No contour
    extraction, turbulence/transition, displacement coupling, or real drag.
    Caller must initialize correctly near stagnation (no zero Ue samples).
    """
    s, u = np.asarray(s_m, float), np.asarray(ue_mps, float)
    if s.ndim != 1 or s.shape != u.shape or s.size < 3 or not np.isfinite(s).all() or not np.isfinite(u).all() or np.any(np.diff(s)<=0) or np.any(u<=0):
        raise ValueError('Need >=3 increasing finite s samples and positive Ue')
    if not np.isfinite(nu_m2ps) or nu_m2ps<=0 or not np.isfinite(theta0_m) or theta0_m<0:
        raise ValueError('Invalid viscosity or starting thickness')
    theta2 = (theta0_m**2*u[0]**6 + .45*nu_m2ps*cumulative_trapezoid(u**5,s,initial=0.))/u**6
    lam = theta2/nu_m2ps*np.gradient(u,s,edge_order=2)
    if not np.isfinite(theta2).all() or not np.isfinite(lam).all():
        raise ValueError('Nonfinite numerical result')
    hit = np.flatnonzero(lam<=-.09)
    idx = int(hit[0]) if hit.size else None
    valid = np.ones(s.size,bool)
    if idx is not None:
        valid[idx:]=False
        # Retain threshold value only as risk indicator, not attached solution.
        theta2[idx:]=np.nan
        lam[idx+1:]=np.nan
    return LaminarScreen(np.sqrt(theta2),lam,valid,idx)


def lattice_feasibility(*, speed_mps, length_m, rho_kg_m3, mu_pa_s, cells_per_length, u_lu, re_sim):
    """D2Q9 BGK scaling audit, not a stability guarantee or solver."""
    vals = np.array([speed_mps,length_m,rho_kg_m3,mu_pa_s,cells_per_length,u_lu,re_sim],float)
    if not np.isfinite(vals).all() or (vals<=0).any() or cells_per_length<4:
        raise ValueError('Positive finite physical and numerical scales required')
    h=length_m/cells_per_length; dt=u_lu*h/speed_mps
    re_phys=rho_kg_m3*speed_mps*length_m/mu_pa_s
    nu_lu=u_lu*cells_per_length/re_sim
    tau=.5+3*nu_lu; mach=u_lu*np.sqrt(3)
    return dict(re_physical=float(re_phys), re_simulated=float(re_sim), h_m=float(h), dt_s=float(dt),
                nu_effective_m2ps=float(nu_lu*h*h/dt), tau=float(tau), mach_inlet=float(mach),
                tau_for_physical_re=float(.5+3*u_lu*cells_per_length/re_phys),
                passes_initial_bgk_screen=bool(tau>=.53 and mach<=.1),
                reduced_re=bool(not np.isclose(re_phys,re_sim,rtol=.01,atol=0)))
