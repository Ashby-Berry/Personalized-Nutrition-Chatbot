import unittest
from runtime_safeguards import SessionSafeguards
from tool_registry import ToolRegistry
from test_recipe_details import DATA
from unittest.mock import Mock
P=dict(age=30,sex='male',activity='active',goal='maintenance',height_cm=180,weight_kg=80)
class SafeguardTests(unittest.TestCase):
    def setUp(self):
        self.now=0; self.s=SessionSafeguards(clock=lambda:self.now); self.app=Mock(); self.app.details.return_value=__import__('copy').deepcopy(DATA); self.app.targets.return_value={'target_kcal':2000}; self.r=ToolRegistry(self.app,self.s)
    def approve(self): self.r.confirm_profile(P,consent=True,clinical_clearance=True)
    def test_single_use(self):
        self.approve(); self.assertTrue(self.r.invoke('calculate',P)['ok']); self.assertFalse(self.r.invoke('calculate',P)['ok']); self.app.targets.assert_called_once()
    def test_changed_profile(self):
        self.approve(); self.assertFalse(self.r.invoke('calculate',{**P,'weight_kg':81})['ok']); self.app.targets.assert_not_called()
    def test_expired(self):
        self.approve(); self.now=900; self.assertFalse(self.r.invoke('calculate',P)['ok'])
    def test_host_flags_not_enough(self): self.assertFalse(self.r.invoke('calculate',P,consent=True,clinical_clearance=True)['ok'])
    def test_forgery(self): self.assertFalse(self.r.invoke('validate_nutrition',{'items':[{'recipe':DATA,'servings':1}]})['ok'])
    def test_unknown_slug(self): self.assertFalse(self.r.invoke('filter_recipes',{'recipes':[DATA['slug']]})['ok'])
    def test_mutation(self):
        r=self.r.invoke('recipe_details',{'slug':DATA['slug']}); r['result']['nutrition'][0]['amount']=9999
        v=self.r.invoke('validate_nutrition',{'items':[{'recipe':DATA['slug'],'servings':1}]}); self.assertEqual(v['result']['totals']['calories'],148.66)
    def test_isolation(self):
        self.s.remember(DATA); other=ToolRegistry(self.app); self.assertFalse(other.invoke('filter_recipes',{'recipes':[DATA['slug']]})['ok'])
    def test_clear(self):
        self.s.remember(DATA); self.approve(); self.r.clear_session(); self.assertFalse(self.r.invoke('calculate',P)['ok']); self.assertFalse(self.r.invoke('filter_recipes',{'recipes':[DATA['slug']]})['ok'])
    def test_recipe_expiry(self):
        self.s.remember(DATA); self.now=900; self.assertFalse(self.r.invoke('filter_recipes',{'recipes':[DATA['slug']]})['ok'])
