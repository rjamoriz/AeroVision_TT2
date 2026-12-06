import unittest
import numpy as np
from engine import scale_from_points, segment, aero

class EngineTests(unittest.TestCase):
    def setUp(self): self.bg=np.zeros((300,400,3),np.uint8)
    def test_exact_area_and_hole(self):
        frame=self.bg.copy(); frame[60:160,100:220]=255; frame[90:110,130:160]=0
        mask,n,clipped=segment(frame,self.bg)
        self.assertEqual(n,11400); self.assertFalse(clipped); self.assertEqual(mask[95,135],0)
        self.assertAlmostEqual(n*scale_from_points((0,0),(100,0),.5)**2,.285)
    def test_union_no_double_count(self):
        frame=self.bg.copy(); frame[50:100,100:150]=255; frame[75:125,125:175]=255
        self.assertEqual(segment(frame,self.bg)[1],4375)
    def test_static_trainer_and_noise(self):
        self.bg[240:260,50:350]=180; frame=self.bg.copy(); frame[60:160,100:220]=255; frame[40,50]=255
        self.assertEqual(segment(frame,self.bg)[1],12000)
    def test_roi_clipping(self):
        frame=self.bg.copy(); frame[40:100,80:140]=255
        _,n,clipped=segment(frame,self.bg,roi=(90,30,200,200)); self.assertEqual(n,3000); self.assertTrue(clipped)
    def test_bad_calibration(self):
        with self.assertRaises(ValueError): scale_from_points((0,0),(2,0),.5)
    def test_power(self):
        p=aero(.36,.65,40); self.assertAlmostEqual(p['cda_m2'],.234); self.assertAlmostEqual(p['power_w'],196.6049382716)
        self.assertAlmostEqual(aero(.4,.65,40)['power_w']-p['power_w'],21.8449931413)

if __name__=='__main__': unittest.main()
