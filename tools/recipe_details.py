"""Retrieve and validate MyPlate.food recipe details."""
import json
import math
import re
from urllib.request import urlopen

BASE = 'https://myplate.food/api/v1/recipes/'
KEYS = {'total_calories': 'calories', 'protein': 'protein_g', 'carbohydrates': 'carbs_g', 'total_fat': 'fat_g'}

def normalize_recipe(data, slug):
    if not isinstance(data, dict) or data.get('slug') != slug:
        raise ValueError('Unexpected recipe identity')
    for key in ('name', 'serving_size', 'yield', 'directions'):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError('Missing recipe field: ' + key)
    ingredients = data.get('ingredients')
    if not isinstance(ingredients, list) or not ingredients or any(not isinstance(i, dict) or not isinstance(i.get('text'), str) or not i['text'].strip() for i in ingredients):
        raise ValueError('Missing or invalid ingredients')
    macros = {}
    rows = data.get('nutrition')
    if not isinstance(rows, list):
        raise ValueError('Missing nutrition')
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('Invalid nutrition row')
        key = row.get('key')
        if key not in KEYS:
            continue
        value = row.get('amount')
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0 or KEYS[key] in macros:
            raise ValueError('Invalid or duplicate nutrient')
        if row.get('unit') not in ((None, 'kcal') if key == 'total_calories' else ('g',)):
            raise ValueError('Unexpected nutrient unit')
        macros[KEYS[key]] = value
    if set(macros) != set(KEYS.values()) or macros['calories'] <= 0:
        raise ValueError('Incomplete nutrition')
    return {**data, 'nutrition_per_serving': macros}

def recipe_details(slug, *, opener=urlopen):
    if not isinstance(slug, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug) or len(slug) > 200:
        raise ValueError('Invalid recipe slug')
    with opener(BASE + slug, timeout=15) as stream:
        raw = stream.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError('Recipe response too large')
    return normalize_recipe(json.loads(raw), slug)
