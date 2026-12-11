import unittest
from jsonschema import Draft202012Validator
from tool_registry import ToolRegistry,definitions
import test_nutrition_app
from test_recipe_details import DATA
class RegistryTests(unittest.TestCase):
    def setUp(self):
        fixture=test_nutrition_app.AppTests(); fixture.setUp(); self.r=ToolRegistry(fixture.app); self.calls=fixture.calls
    def test_schemas(self):
        self.assertEqual(len(definitions()),7)
        for d in definitions(): Draft202012Validator.check_schema(d['function']['parameters'])
    def test_unknown(self): self.assertEqual(self.r.invoke('__class__',{})['error'],'unknown_tool')
    def test_extra(self): self.assertEqual(self.r.invoke('search_recipes',{'opener':'evil'})['error'],'invalid_arguments')
    def test_boolean_number(self): self.assertFalse(self.r.invoke('search_recipes',{'limit':True})['ok'])
    def test_nan(self): self.assertFalse(self.r.invoke('search_recipes',{'max_calories':float('nan')})['ok'])
    def test_search(self): self.assertTrue(self.r.invoke('search_recipes',{'q':'chicken'})['ok'])
    def test_details(self): self.assertTrue(self.r.invoke('recipe_details',{'slug':DATA['slug']})['ok'])
    def test_consent(self):
        p=dict(age=30,sex='male',activity='active',goal='maintenance',height_cm=180,weight_kg=80)
        self.assertEqual(self.r.invoke('calculate',p)['error'],'confirmation_required'); self.assertFalse(self.calls)
        self.assertEqual(self.r.invoke('calculate',{**p,'consent':True})['error'],'invalid_arguments')
    def test_mixed_units(self): self.assertEqual(self.r.invoke('calculate',dict(age=30,sex='male',activity='active',goal='maintenance',height_cm=180,weight_kg=80,weight_lb=176))['error'],'invalid_arguments')
    def test_validate(self):
        self.r.invoke('recipe_details',{'slug':DATA['slug']})
        self.assertTrue(self.r.invoke('validate_nutrition',{'items':[{'recipe':DATA['slug'],'servings':1}]})['ok'])
    def test_plan(self): self.assertEqual(self.r.invoke('plan_days',{'days':{'Monday':{'lunch':'chicken'}},'minimum':{'calories':140},'maximum':{'calories':150}})['result']['status'],'matched')
