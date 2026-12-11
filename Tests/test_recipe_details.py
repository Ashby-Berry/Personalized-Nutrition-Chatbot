import unittest, io, json, copy
from recipe_details import recipe_details, normalize_recipe

SLUG = '2-step-chicken'
# Reduced fixture from the user-provided live response.
DATA = {'slug': SLUG, 'name':'2-Step Chicken', 'serving_size':'1/2 chicken breast', 'yield':'4 Servings', 'directions':'Cook until chicken reaches 165 degrees F.', 'ingredients':[{'text':'1 tablespoon vegetable oil','note':'or cooking oil of choice'},{'text':'2 boneless, skinless chicken breasts','note':None},{'text':'1 can (10.75 ounces) reduced-sodium cream of chicken soup','note':None},{'text':'1/2 cup water','note':None}], 'nutrition':[{'key':k,'amount':v,'unit':u} for k,v,u in [('total_calories',148.66,None),('total_fat',6.09,'g'),('carbohydrates',7.08,'g'),('protein',15.21,'g')]]}
class DetailsTests(unittest.TestCase):
    def test_live_shape(self):
        def opener(url, timeout):
            self.assertEqual(url,'https://myplate.food/api/v1/recipes/'+SLUG)
            self.assertEqual(timeout,15)
            return io.BytesIO(json.dumps(DATA).encode())
        self.assertEqual(recipe_details(SLUG,opener=opener)['nutrition_per_serving'],{'calories':148.66,'fat_g':6.09,'carbs_g':7.08,'protein_g':15.21})
    def test_slug(self):
        for slug in ['../x','https://evil.test','x?y','']:
            with self.assertRaises(ValueError): recipe_details(slug)
    def test_missing(self):
        for key in ['nutrition','ingredients','directions','serving_size','yield']:
            d=copy.deepcopy(DATA); del d[key]
            with self.assertRaises(ValueError): normalize_recipe(d,SLUG)
    def test_bad_nutrient(self):
        for value in [-1,True,float('nan'),None]:
            d=copy.deepcopy(DATA); d['nutrition'][0]['amount']=value
            with self.assertRaises(ValueError): normalize_recipe(d,SLUG)
    def test_wrong_unit(self):
        d=copy.deepcopy(DATA); d['nutrition'][1]['unit']='mg'
        with self.assertRaises(ValueError): normalize_recipe(d,SLUG)
    def test_duplicate(self):
        d=copy.deepcopy(DATA); d['nutrition'].append(d['nutrition'][0])
        with self.assertRaises(ValueError): normalize_recipe(d,SLUG)
    def test_identity(self):
        with self.assertRaises(ValueError): normalize_recipe(DATA,'other')
    def test_network(self):
        def fail(*a,**kw): raise OSError('offline')
        with self.assertRaises(OSError): recipe_details(SLUG,opener=fail)
    def test_malformed(self):
        with self.assertRaises(ValueError): recipe_details(SLUG,opener=lambda *a,**kw:io.BytesIO(b'not json'))
    def test_size(self):
        with self.assertRaises(ValueError): recipe_details(SLUG,opener=lambda *a,**kw:io.BytesIO(b'x'*2000001))
if __name__=='__main__': unittest.main()
