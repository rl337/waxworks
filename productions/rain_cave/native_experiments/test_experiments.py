import unittest
import numpy as np
from convergence import TileConvergence,image_error

class ConvergenceTests(unittest.TestCase):
    def test_constant_requires_minimum(self):
        c=TileConvergence(17,19);image=np.zeros((17,19,3))
        for count in (32,64,96):self.assertTrue(c.update(image,count).all())
        self.assertFalse(c.update(image,128).any())
    def test_noisy_tile_keeps_neighbours(self):
        c=TileConvergence(40,40);a=np.zeros((40,40,3));b=a.copy();b[16:24,16:24]=1
        for count,image in [(32,a),(64,b),(96,a),(128,b)]:mask=c.update(image,count)
        self.assertTrue(mask[8:32,8:32].all())
        self.assertFalse(mask[:8,:8].any())
    def test_one_unstable_pixel_prevents_tile_stopping(self):
        c=TileConvergence(8,8);a=np.zeros((8,8,3));b=a.copy();b[0,0]=1
        for count,image in [(32,a),(64,b),(96,a),(128,b)]:mask=c.update(image,count)
        self.assertTrue(mask.all())
    def test_reject_nonfinite(self):
        c=TileConvergence(8,8)
        with self.assertRaises(ValueError):c.update(np.full((8,8,3),np.nan),32)
    def test_error_uses_signed_difference(self):
        error=image_error(np.zeros((2,2,3),np.uint8),np.full((2,2,3),255,np.uint8))
        self.assertEqual(error['maximum'],1)
        self.assertEqual(error['mean_absolute'],1)

if __name__=='__main__':unittest.main()

class FineTileTests(unittest.TestCase):
    def test_pixel_mode_preserves_only_unsettled_pixel(self):
        c=TileConvergence(8,8,tile=1,halo=0)
        a=np.zeros((8,8,3));b=a.copy();b[3,3]=1
        for count,image in ((32,a),(64,b),(96,a),(128,b)):mask=c.update(image,count)
        self.assertEqual(np.count_nonzero(mask),1)
        self.assertEqual(mask[3,3],255)
    def test_pixel_halo_keeps_nine_pixels(self):
        c=TileConvergence(8,8,tile=1,halo=1)
        a=np.zeros((8,8,3));b=a.copy();b[3,3]=1
        for count,image in ((32,a),(64,b),(96,a),(128,b)):mask=c.update(image,count)
        self.assertEqual(np.count_nonzero(mask),9)
