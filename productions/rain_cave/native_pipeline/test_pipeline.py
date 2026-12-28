import unittest
import numpy as np
from preparation import pass_indices,ambiguity_flags

class PreparationTests(unittest.TestCase):
    def test_lists_preserve_order_and_mixed_materials(self):
        m=np.zeros((15,4));m[:,2]=[0,0,0,4,4,4,9,9,9,3,5,3,4,9,4]
        lists=pass_indices(m)
        np.testing.assert_array_equal(lists['glass'],[3,4,5,9,10,11,12,13,14])
        np.testing.assert_array_equal(lists['shadow'],[0,1,2,9,10,11,12,13,14])
    def records(self,offset,material):
        r=np.zeros((2,7,4));r[:,0,:3]=[0,0,0];r[:,1,:3]=[1,0,0];r[:,2,:3]=[0,1,0]
        r[1,:3,2]=offset;r[1,1,3]=material
        return r
    def nodes(self):
        return np.array([[[-1,-1,-1,1],[2,2,2,0],[2,0,0,0]]],float)
    def test_touching_distinct_objects_need_compatibility(self):
        self.assertTrue(ambiguity_flags(self.records(0,2),self.nodes(),1).all())
    def test_separated_objects_use_native_path(self):
        self.assertFalse(ambiguity_flags(self.records(.01,2),self.nodes(),1).any())
    def test_same_medium_adjacency_is_left_to_shader_edge_guard(self):
        self.assertFalse(ambiguity_flags(self.records(0,0),self.nodes(),1).any())
    def test_medium_coefficients_are_part_of_ambiguity(self):
        records=self.records(0,0);records[1,6,0]=10
        self.assertTrue(ambiguity_flags(records,self.nodes(),1).all())

if __name__=='__main__':unittest.main()
