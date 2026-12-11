import unittest, copy
from recipe_filtering import filter_recipes
from test_recipe_details import DATA

class FilteringTests(unittest.TestCase):
    def test_match(self): self.assertEqual(len(filter_recipes([DATA],minimum={'protein_g':15},maximum={'calories':150})['matches']),1)
    def test_protein(self): self.assertFalse(filter_recipes([DATA],minimum={'protein_g':40})['matches'])
    def test_calories(self): self.assertFalse(filter_recipes([DATA],maximum={'calories':148})['matches'])
    def test_exclude(self): self.assertFalse(filter_recipes([DATA],exclude=['chicken'])['matches'])
    def test_require(self): self.assertFalse(filter_recipes([DATA],require=['rice'])['matches'])
    def test_note(self): self.assertFalse(filter_recipes([DATA],exclude=['cooking oil'])['matches'])
    def test_allergy(self): self.assertIn('possible_allergen:milk',filter_recipes([DATA],allergies=['milk'])['rejected'][0]['reasons'])
    def test_unknown_allergy(self): self.assertFalse(filter_recipes([DATA],allergies=['peanut'])['matches'])
    def test_invalid(self): self.assertFalse(filter_recipes([{}])['matches'])
    def test_limits(self):
        for v in [-1,True,float('nan')]:
            with self.assertRaises(ValueError): filter_recipes([DATA],minimum={'protein_g':v})
    def test_contradiction(self):
        with self.assertRaises(ValueError): filter_recipes([DATA],minimum={'protein_g':20},maximum={'protein_g':10})
    def test_no_mutation(self):
        d=copy.deepcopy(DATA); filter_recipes([d]); self.assertEqual(d,DATA)
    def test_empty(self): self.assertEqual(filter_recipes([])['matches'],[])
    def test_invalid_terms(self):
        with self.assertRaises(ValueError): filter_recipes([DATA],exclude='chicken')
