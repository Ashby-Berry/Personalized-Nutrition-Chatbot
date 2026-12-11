"""Calculate serving-adjusted totals from validated source recipes."""
from decimal import Decimal
from recipe_details import normalize_recipe
from recipe_filtering import NUTRIENTS, number

def validate_nutrition(items, *, minimum=None, maximum=None):
    """Compare unrounded totals to explicit inclusive bounds; no implicit tolerance."""
    minimum = {} if minimum is None else minimum
    maximum = {} if maximum is None else maximum
    for bounds in (minimum, maximum):
        if not isinstance(bounds, dict) or any(k not in NUTRIENTS or not number(v) for k,v in bounds.items()):
            raise ValueError('Invalid nutrient bounds')
    if any(k in maximum and v > maximum[k] for k,v in minimum.items()):
        raise ValueError('Contradictory bounds')
    if not isinstance(items, (list, tuple)) or not items or len(items)>1000:
        raise ValueError('Expected 1–1000 meal entries')
    totals = {k:Decimal(0) for k in sorted(NUTRIENTS)}
    entries=[]
    for item in items:
        if not isinstance(item,dict): raise ValueError('Invalid entry')
        recipe, servings = item.get('recipe'), item.get('servings')
        if not number(servings) or not 0 < servings <= 100:
            raise ValueError('Invalid serving quantity')
        if not isinstance(recipe,dict) or not isinstance(recipe.get('slug'),str) or not recipe['slug']:
            raise ValueError('Invalid recipe identity')
        recipe=normalize_recipe(recipe,recipe['slug'])
        values={k:Decimal(str(v))*Decimal(str(servings)) for k,v in recipe['nutrition_per_serving'].items()}
        for k,v in values.items(): totals[k]+=v
        entries.append({'slug':recipe['slug'],'servings':servings,'nutrition':{k:float(v) for k,v in values.items()}})
    issues=[]
    for k,v in minimum.items():
        if totals[k]<Decimal(str(v)): issues.append('below_minimum:'+k)
    for k,v in maximum.items():
        if totals[k]>Decimal(str(v)): issues.append('above_maximum:'+k)
    return {'entries':entries,'totals':{k:float(v) for k,v in totals.items()},'within_bounds':not issues,'issues':issues,'bounds_checked':bool(minimum or maximum)}
