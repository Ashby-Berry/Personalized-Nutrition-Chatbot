"""Filter normalized recipe details; never certify allergen safety."""
import math
import re
from recipe_details import normalize_recipe

NUTRIENTS = {'calories', 'protein_g', 'carbs_g', 'fat_g'}
ALIASES = {'peanut': ('peanut', 'groundnut', 'arachis'), 'milk': ('milk', 'cream', 'cheese', 'butter', 'whey', 'casein', 'yogurt'), 'egg': ('egg', 'mayonnaise', 'albumen'), 'soy': ('soy', 'soya', 'tofu', 'edamame'), 'wheat': ('wheat', 'flour', 'bread', 'pasta'), 'sesame': ('sesame', 'tahini'), 'tree nut': ('almond', 'walnut', 'cashew', 'pecan', 'pistachio', 'hazelnut', 'macadamia', 'brazil nut'), 'fish': ('fish', 'salmon', 'tuna', 'anchovy', 'cod'), 'shellfish': ('shrimp', 'crab', 'lobster', 'prawn', 'oyster', 'clam', 'mussel', 'scallop')}

def number(x):
    return type(x) in (int, float) and math.isfinite(x) and x >= 0

def terms(values):
    if not isinstance(values, (list, tuple)) or any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError('Expected a list of nonempty ingredient terms')
    return [v.strip().casefold() for v in values]

def matches(text, term):
    return bool(re.search(r'(?<!\w)' + re.escape(term) + r'(?:s|es)?(?!\w)', text))

def filter_recipes(recipes, *, minimum=None, maximum=None, exclude=(), require=(), allergies=()):
    """Return matches and rejected reasons; all limits are per serving.

    Allergy requests are fail-closed: unverified recipes are not recommended.
    Ingredient matching is a lexical screen, not dietary certification.
    """
    minimum = {} if minimum is None else minimum
    maximum = {} if maximum is None else maximum
    for limits in (minimum, maximum):
        if not isinstance(limits, dict) or any(k not in NUTRIENTS or not number(v) for k,v in limits.items()):
            raise ValueError('Invalid nutrient limits')
    if any(v > maximum.get(k, math.inf) for k,v in minimum.items()):
        raise ValueError('Contradictory nutrient limits')
    exclude, require, allergies = map(terms, (exclude, require, allergies))
    accepted, rejected = [], []
    for raw in recipes:
        slug = raw.get('slug') if isinstance(raw, dict) else None
        reasons = []
        try:
            if not isinstance(slug, str) or not slug: raise ValueError('Missing slug')
            recipe = normalize_recipe(raw, slug)
            text = ' '.join(i['text'] + ' ' + (i.get('note') or '') for i in recipe['ingredients']).casefold()
        except (ValueError, TypeError, KeyError):
            rejected.append({'slug':slug,'reasons':['invalid_recipe']}); continue
        macros = recipe['nutrition_per_serving']
        for k,v in minimum.items():
            if macros[k] < v: reasons.append('below_minimum:'+k)
        for k,v in maximum.items():
            if macros[k] > v: reasons.append('above_maximum:'+k)
        reasons.extend('excluded:'+t for t in exclude if matches(text,t))
        reasons.extend('missing_required:'+t for t in require if not matches(text,t))
        for allergy in allergies:
            if any(matches(text,t) for t in ALIASES.get(allergy,(allergy,))):
                reasons.append('possible_allergen:'+allergy)
        if allergies: reasons.append('allergen_safety_unverified')
        if reasons: rejected.append({'slug':slug,'reasons':reasons})
        else: accepted.append(recipe)
    return {'matches':accepted,'rejected':rejected,'allergen_notice':'Ingredient screening cannot establish allergen safety; verify labels and preparation.' if allergies else None}
