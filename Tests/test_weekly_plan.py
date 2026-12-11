import unittest, io, json
from collections import Counter
from urllib.parse import urlsplit, parse_qs
from nutrition_app import NutritionApp, Transport

class WeeklyPlanTests(unittest.TestCase):
    def test_weekly_fixture(self):
        calls = []
        specs = {'egg': ('Breakfast', 500, 35), 'chicken': ('Main dish', 650, 45), 'beef': ('Main dish', 750, 50), 'yogurt': ('Snack', 250, 20)}
        def opener(url, timeout):
            calls.append(url)
            p = urlsplit(url)
            if p.path.endswith('/recipes'):
                q = parse_qs(p.query)['q'][0]
                cat, kcal, protein = specs[q]
                data = {'results': [{'slug': f'{q}-{i}', 'name': f'{q} fixture {i}', 'category': cat, 'calories': kcal} for i in range(3)]}
            else:
                slug = p.path.rsplit('/', 1)[-1]
                q = slug.split('-')[0]
                cat, kcal, protein = specs[q]
                data = {'slug': slug, 'name': slug, 'serving_size': '1 portion', 'yield': '1 serving', 'directions': 'Synthetic test fixture only.', 'ingredients': [{'text': q, 'note': None}], 'nutrition': [{'key': k, 'amount': v, 'unit': u} for k,v,u in [('total_calories',kcal,None),('protein',protein,'g'),('carbohydrates',50,'g'),('total_fat',20,'g')]]}
            return io.BytesIO(json.dumps(data).encode())
        app = NutritionApp(Transport(opener, clock=lambda: 0))
        days = {d: {'Breakfast':'egg','Lunch':'chicken','Dinner':'beef','Snack':'yogurt'} for d in ('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')}
        result = app.plan(days, minimum={'calories':2000,'protein_g':140}, maximum={'calories':2300,'protein_g':180}, portions=[1])
        self.assertEqual(result['status'], 'matched')
        self.assertEqual(len(result['days']), 7)
        usage = Counter()
        for day in result['days'].values():
            self.assertTrue(day['validation']['within_bounds'])
            self.assertEqual(len(day['meals']),4)
            self.assertEqual(day['validation']['totals']['calories'],2150)
            self.assertEqual(day['validation']['totals']['protein_g'],150)
            usage.update(m['recipe']['slug'] for m in day['meals'])
        self.assertEqual(len(usage),12)
        self.assertEqual(sum(usage.values()),28)
        self.assertLessEqual(max(usage.values()),3)
        self.assertEqual(len(calls),16)
        self.assertEqual(app.plan(days, minimum={'calories':2000,'protein_g':140}, maximum={'calories':2300,'protein_g':180}, portions=[1]),result)
        self.assertEqual(len(calls),16)
