import unittest
import numpy as np
from aerodynamics.flow2d import solve, trace

class Flow2DTests(unittest.TestCase):
    def test_uniform(self):
        f=solve(np.zeros((40,80),bool),.02,11.)
        np.testing.assert_allclose(f.u,11.,atol=1e-10)
        np.testing.assert_allclose(f.v,0.,atol=1e-10)
        self.assertLess(f.max_cell_flux_imbalance,1e-10)
    def test_cylinder_analytic(self):
        h=.04; x=np.arange(-100,101)*h; X,Y=np.meshgrid(x,-x)
        r2=X*X+Y*Y; a=.5; U=10.; safe=np.maximum(r2,a*a)
        solid=r2<=a*a
        phi=U*X*(1+a*a/safe)
        f=solve(solid,h,U,outer_phi=phi)
        u=U*(1+a*a*(Y*Y-X*X)/safe**2); v=-2*U*a*a*X*Y/safe**2
        region=(r2>(a+4*h)**2)&(r2<2.**2)
        error=np.sqrt(np.mean((f.u[region]-u[region])**2+(f.v[region]-v[region])**2))/U
        print(f'cylinder exterior normalized vector RMS = {error:.6f}')
        self.assertLess(error,.05); self.assertLess(f.max_cell_flux_imbalance,1e-8)
    def test_line_and_speed(self):
        m=np.zeros((32,64),bool); m[12:20,29:35]=True
        f=solve(m,.02,1); g=solve(m,.02,10)
        np.testing.assert_allclose(f.u*10,g.u,atol=1e-9)
        p=trace(f,[1,7]); q=trace(g,[1,7]); np.testing.assert_allclose(p,q,atol=1e-8)
        self.assertGreater(len(p),30)
        for x,y in p:
            self.assertTrue(f.fluid[int(y):int(y)+2,int(x):int(x)+2].all())
    def test_enclosed(self):
        m=np.zeros((30,40),bool); m[10:20,15:25]=True; m[12:18,17:23]=False
        self.assertFalse(solve(m,.1).fluid[15,20])
    def test_invalid(self):
        m=np.zeros((8,8),bool); m[0,2]=True
        with self.assertRaises(ValueError): solve(m,.1)
        with self.assertRaises(ValueError): solve(np.zeros((8,8),bool),0)
        with self.assertRaises(ValueError): solve(np.zeros((8,8),bool),.1,float('nan'))
