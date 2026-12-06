"""Steady zero-circulation potential flow on a padded square Cartesian grid.
Array rows increase downward; physical x increases right, y increases upward.
Outer ring is prescribed potential at cell centres; solid faces have zero flux.
Disconnected enclosed fluid is excluded. No viscous drag or wake prediction.
"""
from dataclasses import dataclass
import numpy as np
from scipy.ndimage import label
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

@dataclass(frozen=True)
class FlowField:
    phi: np.ndarray
    u: np.ndarray
    v: np.ndarray
    fluid: np.ndarray
    h_m: float
    speed_mps: float
    relative_residual: float
    max_cell_flux_imbalance: float


def solve(solid: np.ndarray, h_m: float, speed_mps: float = 1.0, *, outer_phi=None) -> FlowField:
    """Solve Laplace(phi)=0 with uniform +x far field unless outer_phi supplied.

    outer_phi is an optional manufactured/analytic boundary array in m²/s,
    used for numerical verification. Mask True means solid. No ground model.
    """
    solid = np.asarray(solid)
    if solid.ndim != 2 or solid.dtype != np.bool_ or min(solid.shape) < 5 or solid.size > 262144:
        raise ValueError('Boolean 2D grid, 5+ cells/axis, <=262144 cells required')
    if not np.isfinite(h_m) or h_m <= 0 or not np.isfinite(speed_mps) or speed_mps <= 0:
        raise ValueError('Positive finite spacing and speed required')
    edge = np.zeros_like(solid); edge[[0,-1],:] = True; edge[:,[0,-1]] = True
    if np.any(solid & edge): raise ValueError('Obstacle touches outer boundary; pad or reject clipping')
    tags, _ = label(~solid)
    fluid = np.isin(tags, np.unique(tags[edge])) & ~solid
    unknown = fluid & ~edge
    ny,nx = solid.shape
    x = (np.arange(nx) - (nx-1)/2)*h_m
    bc = np.broadcast_to(speed_mps*x, solid.shape) if outer_phi is None else np.asarray(outer_phi, dtype=float)
    if bc.shape != solid.shape or not np.isfinite(bc[edge]).all(): raise ValueError('Invalid outer potential')
    ids = np.full(solid.shape,-1,dtype=int); ids[unknown] = np.arange(unknown.sum())
    r,c = np.where(unknown); n = len(r)
    if n == 0: raise ValueError('No interior fluid cells')
    diag=np.zeros(n); b=np.zeros(n); rows=[]; cols=[]; vals=[]
    for dr,dc in [(0,1),(0,-1),(1,0),(-1,0)]:
        rr,cc=r+dr,c+dc; f=fluid[rr,cc]; diag+=f
        q=unknown[rr,cc]; rows.extend(ids[r[q],c[q]]); cols.extend(ids[rr[q],cc[q]]); vals.extend(-np.ones(q.sum()))
        q=edge[rr,cc]; b[q]+=bc[rr[q],cc[q]]
    rows.extend(np.arange(n)); cols.extend(np.arange(n)); vals.extend(diag)
    mat=coo_matrix((vals,(rows,cols)),shape=(n,n)).tocsr()
    p=spsolve(mat,b); residual=mat@p-b
    rel=float(np.linalg.norm(residual)/max(np.linalg.norm(b),np.finfo(float).eps))
    if not np.isfinite(p).all() or rel > 1e-8: raise RuntimeError('Potential solve failed')
    phi=np.full(solid.shape,np.nan); phi[edge]=bc[edge]; phi[unknown]=p
    # Face velocities use oriented differences; solid faces exactly zero. Centre
    # velocities are averages, for display only (face flux is conservative).
    fx=np.where(fluid[:,:-1]&fluid[:,1:], np.diff(phi,axis=1)/h_m, 0.)
    fy=np.where(fluid[:-1,:]&fluid[1:,:], -np.diff(phi,axis=0)/h_m, 0.)
    u=np.zeros(solid.shape); v=np.zeros(solid.shape)
    u[:,1:-1]=(fx[:,:-1]+fx[:,1:])/2; u[:,0]=fx[:,0]; u[:,-1]=fx[:,-1]
    v[1:-1,:]=(fy[:-1,:]+fy[1:,:])/2; v[0,:]=fy[0,:]; v[-1,:]=fy[-1,:]
    u[~fluid]=np.nan; v[~fluid]=np.nan
    imbalance=fx[1:-1,1:]-fx[1:-1,:-1]+fy[:-1,1:-1]-fy[1:,1:-1]
    err=float(np.max(np.abs(imbalance[unknown[1:-1,1:-1]]))/speed_mps)
    return FlowField(phi,u,v,fluid,float(h_m),float(speed_mps),rel,err)


def trace(field: FlowField, seed_xy_px, *, step_px=0.25, max_steps=4096):
    """RK4 arclength integration in grid coordinates (x=col, y=row down).
    Reject interpolation stencils touching solid or excluded fluid. Conservative
    stopping leaves a one-cell safety band; never extrapolate across obstacles.
    """
    if not 0 < step_px <= .5 or not 1 <= max_steps <= 8192: raise ValueError('Invalid trace limits')
    ny,nx=field.fluid.shape
    def tangent(p):
        x,y=p
        if not (0 <= x < nx-1 and 0 <= y < ny-1): return None
        i,j=int(y),int(x)
        if not field.fluid[i:i+2,j:j+2].all(): return None
        a,b=x-j,y-i; w=np.array([[(1-a)*(1-b),a*(1-b)],[(1-a)*b,a*b]])
        d=np.array([(field.u[i:i+2,j:j+2]*w).sum(),-(field.v[i:i+2,j:j+2]*w).sum()]); norm=np.linalg.norm(d)
        return d/norm if norm > 1e-7*field.speed_mps else None
    p=np.asarray(seed_xy_px,dtype=float)
    if p.shape!=(2,) or not np.isfinite(p).all(): raise ValueError('Invalid seed')
    if tangent(p) is None: return np.empty((0,2))
    out=[p.copy()]
    for _ in range(max_steps):
        k1=tangent(p)
        if k1 is None: break
        k2=tangent(p+.5*step_px*k1)
        if k2 is None: break
        k3=tangent(p+.5*step_px*k2)
        if k3 is None: break
        k4=tangent(p+step_px*k3)
        if k4 is None: break
        q=p+step_px*(k1+2*k2+2*k3+k4)/6
        if any(tangent(p+t*(q-p)) is None for t in (.25,.5,.75,1.)): break
        p=q; out.append(p.copy())
    return np.asarray(out)
