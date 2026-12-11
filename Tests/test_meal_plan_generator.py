import unittest
from test_recipe_details import DATA
from meal_plan_generator import generate_plan

class PlanTests(unittest.TestCase):
    def runplan(self,**kwargs):
        return generate_plan({'lunch':[DATA],'dinner':[DATA]},**({'minimum':{'protein_g':40},'maximum':{'calories':600}}|kwargs))
    def test_match(self):
        r=self.runplan(); self.assertEqual(r['status'],'matched'); self.assertTrue(r['validation']['within_bounds']); self.assertEqual(len(r['meals']),2)
    def test_portion(self): self.assertEqual(self.runplan(portions=[1.5])['validation']['totals']['calories'],445.98)
    def test_impossible(self): self.assertEqual(self.runplan(minimum={'protein_g':1000})['status'],'no_match')
    def test_budget(self): self.assertEqual(self.runplan(search_budget=1)['status'],'search_limit')
    def test_exclusion(self): self.assertEqual(self.runplan(exclude=['chicken'])['reason'],'no_eligible_candidates')
    def test_allergy(self): self.assertEqual(self.runplan(allergies=['peanut'])['status'],'no_match')
    def test_bad_portion(self):
        with self.assertRaises(ValueError): self.runplan(portions=[0])
    def test_conflict(self):
        with self.assertRaises(ValueError): self.runplan(minimum={'calories':700})
    def test_empty(self):
        with self.assertRaises(ValueError): generate_plan({},minimum={},maximum={})
    def test_missing_bounds(self):
        with self.assertRaises(ValueError): self.runplan(minimum={},maximum={})
