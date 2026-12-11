"""Goal adjustments for adult MyPlate.food calorie estimates."""
from decimal import Decimal, ROUND_HALF_UP

FACTORS = {'cutting': '0.85', 'lean_bulking': '1.05', 'bulking': '1.10', 'maintenance': '1', 'recomposition': '1'}

def goal_calories(response, goal):
    if goal not in FACTORS:
        raise ValueError('Unsupported goal')
    if response.get('calculator') != 'calorie-needs':
        raise ValueError('Unexpected calculator response')
    tdee = response['tdee']
    if isinstance(tdee, bool) or not isinstance(tdee, int) or tdee <= 0:
        raise ValueError('Invalid TDEE')
    target = int((Decimal(tdee) * Decimal(FACTORS[goal])).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    if goal == 'cutting':
        if response.get('weight_loss_withheld') or not response.get('weight_loss_targets'):
            raise ValueError('API does not offer weight loss targets')
        floor = max(response['weight_loss_floor_kcal'], response['bmr'], min(x['intake'] for x in response['weight_loss_targets']))
        target = max(target, floor)
        if target >= tdee:
            raise ValueError('No suitable deficit available')
    return target
