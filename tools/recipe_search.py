"""On-demand MyPlate recipe search; no catalog storage."""
import json
import math
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import HTTPError, URLError

URL = 'https://myplate.food/api/v1/recipes'
GROUPS = {'fruits','vegetables','grains','protein-foods','dairy'}

class RecipeSearchError(RuntimeError):
    pass

def search_recipes(*, q=None, ingredients=None, food_group=None, category=None,
                   max_calories=None, min_rating=None, limit=20, offset=0, opener=urlopen):
    params = dict(limit=limit, offset=offset)
    if type(limit) is not int or not 1 <= limit <= 100 or type(offset) is not int or offset < 0:
        raise ValueError('Invalid pagination')
    for key, value in [('q',q), ('category',category)]:
        if value is not None:
            if not isinstance(value,str) or not value.strip() or len(value)>500:
                raise ValueError('Invalid '+key)
            params[key]=value.strip()
    if ingredients is not None:
        if not isinstance(ingredients,(list,tuple)) or not 1 <= len(ingredients) <= 20 or any(not isinstance(x,str) or not x.strip() or ',' in x or len(x)>100 for x in ingredients):
            raise ValueError('Supply 1–20 individual ingredients')
        params['ingredients']=', '.join(x.strip() for x in ingredients)
    if food_group is not None:
        if not isinstance(food_group,str) or food_group not in GROUPS:
            raise ValueError('Invalid food group')
        params['food_group']=food_group
    for key,value,maximum in [('max_calories',max_calories,None),('min_rating',min_rating,5)]:
        if value is not None:
            if type(value) not in (int,float) or not math.isfinite(value) or value<0 or (maximum is not None and value>maximum):
                raise ValueError('Invalid '+key)
            params[key]=value
    try:
        with opener(URL+'?'+urlencode(params),timeout=15) as stream:
            raw=stream.read(2_000_001)
        if len(raw)>2_000_000:
            raise RecipeSearchError('Response exceeds size limit')
        result=json.loads(raw)
    except HTTPError as exc:
        raise RecipeSearchError(f'Provider HTTP {exc.code}; retry later' if exc.code==429 else f'Provider HTTP {exc.code}') from exc
    except (URLError, OSError, ValueError) as exc:
        raise RecipeSearchError('Recipe provider unavailable or invalid JSON') from exc
    if not isinstance(result,dict) or 'error' in result:
        raise RecipeSearchError('Unexpected recipe response')
    # OpenAPI does not specify card envelope fields. Preserve raw object until live verification.
    return result
