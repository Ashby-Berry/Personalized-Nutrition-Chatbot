"""Hybrid adult macro estimates; not clinical nutrition prescriptions."""
import math
from nutrition_targets import FACTORS


def positive(x):
    return type(x) in (int, float) and math.isfinite(x) and x > 0


def macro_targets(kcal, weight_kg, goal, resistance_training, response):
    if not positive(kcal) or not positive(weight_kg) or goal not in FACTORS or type(resistance_training) is not bool:
        raise ValueError('Invalid macro inputs')
    if goal == 'maintenance':
        p, f = round(kcal * .20 / 4), round(kcal * .30 / 9)
    else:
        if resistance_training:
            p = round(weight_kg * (2.2 if goal in ('cutting', 'recomposition') else 2.0))
        else:
            bounds = response.get('protein_targets', {}).get('range', {})
            lo, hi = bounds.get('minGrams'), bounds.get('maxGrams')
            if not positive(lo) or not positive(hi) or lo > hi:
                raise ValueError('Missing or invalid API protein range')
            p = round((lo + hi) / 2)
        f = round(kcal * .25 / 9)
    c = round((kcal - 4*p - 9*f)/4)
    if c < 130 or p < .8 * weight_kg or p*4/kcal > .35 or f*9/kcal < .20:
        raise ValueError('Macro targets require individualized review')
    total = 4*p + 4*c + 9*f
    if abs(total-kcal) > 2:
        raise ValueError('Macro energy mismatch')
    shares = {'protein': 4*p/total, 'carbs': 4*c/total, 'fat': 9*f/total}
    ranges = {'protein': (.10,.35), 'carbs': (.45,.65), 'fat': (.20,.35)}
    warnings = [f'{name} outside general adult AMDR' for name, (lo,hi) in ranges.items() if not lo <= shares[name] <= hi]
    return dict(protein_g=p, carbs_g=c, fat_g=f, macro_kcal=total, warnings=warnings)
