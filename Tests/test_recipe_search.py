import io,json,unittest
from urllib.parse import urlsplit,parse_qs
from urllib.error import HTTPError,URLError
from recipe_search import search_recipes,RecipeSearchError

class SearchTests(unittest.TestCase):
    def call(self, payload=None, **kwargs):
        def opener(url,timeout):
            self.params=parse_qs(urlsplit(url).query)
            self.assertEqual(timeout,15)
            return io.BytesIO(json.dumps(payload if payload is not None else {'recipes':[]}).encode())
        return search_recipes(opener=opener,**kwargs)
    def test_keyword(self):
        self.call(q='chicken & rice'); self.assertEqual(self.params['q'],['chicken & rice'])
    def test_filters(self):
        self.call(max_calories=600,min_rating=4,food_group='protein-foods',category='Main dish'); self.assertEqual(self.params['max_calories'],['600']); self.assertEqual(self.params['min_rating'],['4']); self.assertEqual(self.params['food_group'],['protein-foods']); self.assertEqual(self.params['category'],['Main dish'])
    def test_ingredients(self):
        self.call(ingredients=['rice','chicken']); self.assertEqual(self.params['ingredients'],['rice, chicken'])
    def test_pagination(self):
        self.call(limit=5,offset=10); self.assertEqual(self.params['offset'],['10']); self.assertEqual(self.params['limit'],['5'])
    def test_invalid(self):
        for kw in [dict(limit=101),dict(offset=-1),dict(limit=True),dict(min_rating=6),dict(max_calories=float('nan')),dict(ingredients=['a']*21),dict(food_group='invalid'),dict(q='')]:
            with self.subTest(kw=kw),self.assertRaises(ValueError): self.call(**kw)
    def test_empty(self): self.assertEqual(self.call(),{'recipes':[]})
    def test_preserve(self): self.assertEqual(self.call({'example':'card'}),{'example':'card'})
    def test_bad_response(self):
        for payload in [[],{'error':'bad'}]:
            with self.assertRaises(RecipeSearchError): self.call(payload)
    def test_invalid_json(self):
        with self.assertRaises(RecipeSearchError): search_recipes(opener=lambda *a,**k:io.BytesIO(b'not json'))
    def test_network(self):
        def fail(*a,**k): raise URLError('offline')
        with self.assertRaises(RecipeSearchError): search_recipes(opener=fail)
    def test_rate_limit(self):
        def fail(*a,**k): raise HTTPError('https://myplate.food',429,'limit',{},None)
        with self.assertRaisesRegex(RecipeSearchError,'429'): search_recipes(opener=fail)
    def test_size_limit(self):
        with self.assertRaises(RecipeSearchError): search_recipes(opener=lambda *a,**k:io.BytesIO(b'x'*2_000_001))
