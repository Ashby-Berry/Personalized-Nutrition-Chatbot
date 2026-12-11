import unittest, copy
from nutritional_validation import validate_nutrition
from test_recipe_details import DATA
class ValidationTests(unittest.TestCase):
    def item(self,s=1): return {'recipe':copy.deepcopy(DATA),'servings':s}
    def test_single(self): self.assertEqual(validate_nutrition([self.item()])['totals']['calories'],148.66)
    def test_fraction(self): self.assertEqual(validate_nutrition([self.item(.5)])['totals']['protein_g'],7.605)
    def test_multiple(self): self.assertEqual(validate_nutrition([self.item(2),self.item(.5)])['totals'],{'calories':371.65,'protein_g':38.025,'carbs_g':17.7,'fat_g':15.225})
    def test_boundary(self): self.assertTrue(validate_nutrition([self.item()],minimum={'protein_g':15.21},maximum={'calories':148.66})['within_bounds'])
    def test_failure(self): self.assertEqual(validate_nutrition([self.item()],minimum={'protein_g':40},maximum={'calories':100})['issues'],['below_minimum:protein_g','above_maximum:calories'])
    def test_bad_servings(self):
        for s in [0,-1,True,float('nan'),float('inf'),101,'2']:
            with self.assertRaises(ValueError): validate_nutrition([self.item(s)])
    def test_missing(self):
        i=self.item(); del i['recipe']['nutrition']
        with self.assertRaises(ValueError): validate_nutrition([i])
    def test_forged_totals(self):
        i=self.item(); i['recipe']['nutrition_per_serving']={'calories':1}
        self.assertEqual(validate_nutrition([i])['totals']['calories'],148.66)
    def test_bounds(self):
        for b in [{'unknown':1},{'calories':-1},{'protein_g':True}]:
            with self.assertRaises(ValueError): validate_nutrition([self.item()],minimum=b)
    def test_conflict(self):
        with self.assertRaises(ValueError): validate_nutrition([self.item()],minimum={'calories':200},maximum={'calories':100})
    def test_empty(self):
        with self.assertRaises(ValueError): validate_nutrition([])
    def test_no_bounds(self): self.assertFalse(validate_nutrition([self.item()])['bounds_checked'])
