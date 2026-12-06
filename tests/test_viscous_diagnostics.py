import unittest
import numpy as np
from aerodynamics.flow2d import solve
from aerodynamics.viscous.diagnostics import ideal_cp, thwaites, lattice_feasibility

class TestViscousDiagnostics(unittest.TestCase):
    def test_cp_uniform(self):
        f=solve(np.zeros((12,20),bool),.1,10.)
        np.testing.assert_allclose(ideal_cp(f),0.,atol=1e-12)
    def test_cp_mask(self):
        mask=np.zeros((20,30),bool); mask[8:12,12:18]=True
        f=solve(mask,.1,10.)
        cp=ideal_cp(f)
        self.assertTrue(np.isnan(cp[mask]).all())
        self.assertTrue(np.isfinite(cp[f.fluid]).all())
    def test_thwaites_flat_plate(self):
        s=np.linspace(0,1,101); u=np.full_like(s,10.); nu=1.5e-5
        out=thwaites(s,u,nu)
        np.testing.assert_allclose(out.theta_m,np.sqrt(.45*nu*s/10),atol=1e-12)
        self.assertIsNone(out.first_risk_index)
        self.assertTrue(out.valid_attached.all())
    def test_thwaites_adverse_stop(self):
        s=np.linspace(0,.9,901); u=10*(1-s)
        out=thwaites(s,u,1.5e-5)
        i=out.first_risk_index
        self.assertIsNotNone(i)
        # For U=U0(1-s), lambda=-.075[(1-s)^(-6)-1].
        expected=1-(1+.09/.075)**(-1/6)
        self.assertLess(abs(s[i]-expected),.002)
        self.assertFalse(out.valid_attached[i:].any())
        self.assertTrue(np.isnan(out.theta_m[i:]).all())
        self.assertLessEqual(out.lambda_parameter[i],-.09)
    def test_lattice_scaling(self):
        kw=dict(speed_mps=40/3.6,length_m=1.,rho_kg_m3=1.225,mu_pa_s=1.81e-5,cells_per_length=128,u_lu=.05)
        a=lattice_feasibility(**kw,re_sim=100)
        self.assertAlmostEqual(a['tau'],.692)
        self.assertAlmostEqual(kw['speed_mps']*kw['length_m']/a['nu_effective_m2ps'],100.)
        self.assertTrue(a['passes_initial_bgk_screen']); self.assertTrue(a['reduced_re'])
        b=lattice_feasibility(**kw,re_sim=a['re_physical'])
        self.assertFalse(b['passes_initial_bgk_screen'])
        self.assertFalse(b['reduced_re'])
    def test_invalid_inputs(self):
        with self.assertRaises(ValueError): thwaites([0,1,2],[0,1,2],1e-5)
        with self.assertRaises(ValueError): thwaites([0,1,1],[1,1,1],1e-5)
        with self.assertRaises(ValueError): lattice_feasibility(speed_mps=0,length_m=1,rho_kg_m3=1.2,mu_pa_s=1e-5,cells_per_length=128,u_lu=.05,re_sim=100)
