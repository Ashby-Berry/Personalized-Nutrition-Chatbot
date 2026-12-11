import io
import json
import unittest
from personalized_nutrition import calculate

class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.response = dict(calculator='calorie-needs', tdee=3071, bmr=1780, weight_loss_floor_kcal=1500, weight_loss_withheld=None, weight_loss_targets=[{'intake':2821},{'intake':2571},{'intake':2321}])
    def fake(self, url, timeout):
        self.url = url
        return io.BytesIO(json.dumps(self.response).encode())
    def test_metric(self):
        r=calculate(30,'male','active','cutting',height_cm=180,weight_kg=80,opener=self.fake)
        self.assertEqual(r['target_kcal'],2610)
        self.assertIn('height_cm=180',self.url)
    def test_imperial(self):
        r=calculate(30,'male','active','bulking',height_ft=5,height_in=11,weight_lb=176,opener=self.fake)
        self.assertEqual(r['target_kcal'],3378)
        self.assertIn('weight_lb=176',self.url)
    def test_mixed(self):
        with self.assertRaises(ValueError): calculate(30,'male','active',height_cm=180,weight_lb=176,opener=self.fake)
    def test_minor(self):
        with self.assertRaises(ValueError): calculate(17,'male','active',height_cm=180,weight_kg=80,opener=self.fake)
    def test_invalid_activity(self):
        with self.assertRaises(ValueError): calculate(30,'male','unknown',height_cm=180,weight_kg=80,opener=self.fake)
    def test_network_failure(self):
        def fail(*args,**kwargs): raise OSError('offline')
        with self.assertRaises(OSError): calculate(30,'male','active',height_cm=180,weight_kg=80,opener=fail)
    def test_macro_integration(self):
        r=calculate(30,'male','active','cutting',height_cm=180,weight_kg=80,opener=self.fake,resistance_training=True)
        self.assertEqual(r['macros']['protein_g'],176)
    def test_missing_training(self):
        r=calculate(30,'male','active','cutting',height_cm=180,weight_kg=80,opener=self.fake)
        self.assertIsNone(r['macros'])
        self.assertEqual(r['missing_parameters'],['resistance_training'])
    def test_imperial_macros(self):
        r=calculate(30,'male','active','bulking',height_ft=5,height_in=11,weight_lb=176.37,opener=self.fake,resistance_training=True)
        self.assertEqual(r['macros']['protein_g'],160)
