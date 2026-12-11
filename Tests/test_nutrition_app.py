import unittest,io,json
from nutrition_app import NutritionApp,Transport,RateLimit,ProviderUnavailable
from test_recipe_details import DATA
from urllib.error import HTTPError
class AppTests(unittest.TestCase):
    def setUp(self):
        self.calls=[]; self.now=0
        def opener(url,timeout):
            self.calls.append(url)
            return io.BytesIO(json.dumps(DATA if '/recipes/' in url else {'results':[{
                'slug':DATA['slug'],
                'name':'2-Step Chicken',
                'category':'Main dish',
                'calories':149
            }]}).encode())
        self.transport=Transport(opener,clock=lambda:self.now); self.app=NutritionApp(self.transport)
    def test_consent(self):
        with self.assertRaises(ValueError): self.app.targets(consent=False,clinical_clearance=True)
        self.assertFalse(self.calls)
    def test_clinical(self):
        with self.assertRaises(ValueError): self.app.targets(consent=True)
        self.assertFalse(self.calls)
    def test_plan(self):
        r=self.app.plan({'Monday':{'lunch':'chicken'},'Tuesday':{'lunch':'chicken'}},minimum={'calories':140},maximum={'calories':150})
        self.assertEqual(r['status'],'matched'); self.assertEqual(len(self.calls),2)
        self.assertEqual(r['days']['Monday']['validation']['totals']['calories'],148.66)
    def test_no_match(self):
        r=self.app.plan({'Monday':{'lunch':'chicken'}},minimum={'calories':999},maximum={})
        self.assertEqual(r['status'],'incomplete')
    def test_allergy(self):
        self.assertEqual(self.app.plan({'Monday':{'lunch':'chicken'}},minimum={},maximum={},allergies=['milk'])['status'],'no_match'); self.assertFalse(self.calls)
    def test_limit(self):
        self.transport.minute_limit=1; self.app.search(q='chicken')
        with self.assertRaises(RateLimit): self.app.details(DATA['slug'])
        self.now=60; self.app.details(DATA['slug'])
    def test_daily_limit(self):
        self.transport.detail_limit = 1

        # Initial retrieval consumes one API request.
        original = self.app.details(DATA['slug'])
        self.assertEqual(len(self.calls), 1)

        self.now = 60

        # Cached retrieval consumes no additional requests.
        cached = self.app.details(DATA['slug'])
        self.assertEqual(cached, original)
        self.assertEqual(len(self.calls), 1)

        # An uncached recipe must respect the daily limit.
        with self.assertRaises(RateLimit):
            self.app.details('another-recipe')

        self.assertEqual(len(self.calls), 1)

        # Cached recipes remain available.
        self.assertEqual(
            self.app.details(DATA['slug']),
            original
        )
        self.assertEqual(len(self.calls), 1)

        # Advance the simulated clock by 24 hours.
        self.now = 86400

        # The cache expires and the daily budget renews.
        refreshed = self.app.details(DATA['slug'])
        self.assertEqual(refreshed, original)
        self.assertEqual(len(self.calls), 2)
    def test_url(self):
        with self.assertRaises(ValueError): self.transport('https://evil.test/api/v1/recipes')
    def test_429(self):
        def fail(url,timeout): raise HTTPError(url,429,'limit',{},None)
        self.transport.opener=fail
        with self.assertRaises(RateLimit): self.app.search(q='chicken')
        with self.assertRaises(RateLimit): self.app.details(DATA['slug'])
    def test_bad_days(self):
        with self.assertRaises(ValueError): self.app.plan({'Monday':{}},minimum={},maximum={})
