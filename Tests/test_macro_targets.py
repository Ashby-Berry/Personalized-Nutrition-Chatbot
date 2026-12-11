import unittest
from macro_targets import macro_targets

class MacroTests(unittest.TestCase):
    def setUp(self):
        self.response = {'protein_targets': {'range': {'minGrams':96,'maxGrams':136}}}
    def test_lifting_goals(self):
        for goal,kcal,p in [('cutting',2610,176),('lean_bulking',3225,160),('bulking',3378,160),('recomposition',3071,176)]:
            with self.subTest(goal=goal):
                r=macro_targets(kcal,80,goal,True,self.response)
                self.assertEqual(r['protein_g'],p)
                self.assertLessEqual(abs(r['macro_kcal']-kcal),2)
    def test_maintenance(self):
        for lifts in (True,False):
            r=macro_targets(2800,80,'maintenance',lifts,{})
            self.assertEqual(r['protein_g'],140)
            self.assertEqual(r['fat_g'],93)
    def test_non_lifter(self):
        self.assertEqual(macro_targets(2610,80,'cutting',False,self.response)['protein_g'],116)
    def test_missing_range(self):
        with self.assertRaises(ValueError): macro_targets(2610,80,'cutting',False,{})
    def test_unsafe(self):
        with self.assertRaises(ValueError): macro_targets(1500,150,'cutting',True,{})
    def test_invalid(self):
        for w in (0,-1,float('nan'),True):
            with self.assertRaises(ValueError): macro_targets(2800,w,'maintenance',False,{})
    def test_warning(self):
        self.assertTrue(macro_targets(2000,79,'cutting',True,{})['warnings'])
