"""Retrieve adult calorie estimates and apply the approved goal policy."""
import json
import math
from urllib.parse import urlencode
from urllib.request import urlopen
from nutrition_targets import goal_calories, FACTORS
from macro_targets import macro_targets

URL = 'https://myplate.food/api/v1/calculate/calorie-needs'
ACTIVITY = {'sedentary', 'moderately-active', 'active', 'very-active'}

def positive(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0

def calculate(age, sex, activity, goal='maintenance', *, height_cm=None, weight_kg=None, height_ft=None, height_in=None, weight_lb=None, opener=urlopen, resistance_training=None):
    if type(age) is not int or age < 18 or sex not in {'male', 'female'} or activity not in ACTIVITY or goal not in FACTORS:
        raise ValueError('Invalid adult profile, activity or goal')
    metric = height_cm is not None or weight_kg is not None
    imperial = any(x is not None for x in (height_ft, height_in, weight_lb))
    if metric == imperial:
        raise ValueError('Supply exactly one complete measurement system')
    if metric:
        if not positive(height_cm) or not positive(weight_kg):
            raise ValueError('Invalid metric measurements')
        units = dict(height_cm=height_cm, weight_kg=weight_kg)
    else:
        if type(height_ft) is not int or height_ft <= 0 or not isinstance(height_in, (int,float)) or isinstance(height_in,bool) or not 0 <= height_in < 12 or not positive(weight_lb):
            raise ValueError('Invalid imperial measurements')
        units = dict(height_ft=height_ft, height_in=height_in, weight_lb=weight_lb)
    params = dict(age=age, sex=sex, activity=activity, **units)
    with opener(URL + '?' + urlencode(params), timeout=15) as stream:
        response = json.load(stream)
    target = goal_calories(response, goal)
    result = {'maintenance_kcal': response['tdee'], 'target_kcal': target, 'goal': goal, 'api_response': response}
    if resistance_training is not None or goal == 'maintenance':
        result['macros'] = macro_targets(target, weight_kg if metric else weight_lb * 0.45359237, goal, False if resistance_training is None else resistance_training, response)
    else:
        result['macros'] = None
        result['missing_parameters'] = ['resistance_training']
    return result
