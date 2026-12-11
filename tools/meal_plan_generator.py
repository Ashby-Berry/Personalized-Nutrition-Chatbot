"""Bounded deterministic meal selection from retrieved recipe details."""
from itertools import product
from decimal import Decimal
from recipe_filtering import filter_recipes, NUTRIENTS, number
from nutritional_validation import validate_nutrition


def generate_plan(meals, *, minimum, maximum, portions=(.5,1,1.5,2), exclude=(), require=(), allergies=(), search_budget=20000, ranked=False, prior_usage=None):
    """Choose one recipe per named meal; explicit daily bounds, no invented food.

    Each meal maps to a list of retrieved recipe details. Search is bounded;
    failure means no match found within the supplied candidates and budget.
    """
    if not isinstance(meals,dict) or not 1 <= len(meals) <= 8 or any(not isinstance(k,str) or not k.strip() or not isinstance(v,list) or len(v)>100 for k,v in meals.items()):
        raise ValueError('Expected 1–8 named meals with up to 100 candidates each')
    if not isinstance(portions,(tuple,list)) or not 1<=len(portions)<=10 or any(not number(p) or not 0<p<=100 for p in portions):
        raise ValueError('Invalid portions')
    if type(search_budget) is not int or not 1<=search_budget<=100000:
        raise ValueError('Invalid search budget')
    for b in (minimum,maximum):
        if not isinstance(b,dict) or any(k not in NUTRIENTS or not number(v) for k,v in b.items()): raise ValueError('Invalid bounds')
    if not minimum and not maximum: raise ValueError('Explicit nutritional bounds required')
    if any(k in maximum and v>maximum[k] for k,v in minimum.items()): raise ValueError('Contradictory bounds')
    if prior_usage is None:
        prior_usage = {}

    if not isinstance(prior_usage, dict) or any(
        not isinstance(slug, str)
        or not slug.strip()
        or type(count) is not int
        or count < 0
        for slug, count in prior_usage.items()
    ):
        raise ValueError('Invalid prior recipe usage')

    choices=[]
    for name, recipes in meals.items():
        filtered=filter_recipes(recipes,exclude=exclude,require=require,allergies=allergies)
        if not filtered['matches']:
            return {'status':'no_match','reason':'no_eligible_candidates','meal':name,'checked':0,'allergen_notice':filtered['allergen_notice']}
        choices.append([(name,r,p) for r in filtered['matches'] for p in portions])
    checked=0
    best=None
    best_score=None
    truncated=False
    for combo in product(*choices):
        if checked>=search_budget:
            truncated=True
            break
        checked+=1
        items=[{'recipe':r,'servings':p} for _,r,p in combo]
        result=validate_nutrition(items,minimum=minimum,maximum=maximum)
        if result['within_bounds']:
            candidate={
                'status':'matched',
                'checked':checked,
                'meals':[
                    {'meal':name,'recipe':r,'servings':p}
                    for name,r,p in combo
                ],
                'validation':result
            }
            if not ranked:
                return candidate

            score=rank_plan(
                combo, result, minimum, maximum,
                prior_usage=prior_usage
            )

            if best_score is None or score < best_score:
                best_score=score
                best=candidate

    if best is not None:
        best['checked']=checked
        best['ranking_score']=best_score
        best['search_complete']=not truncated
        return best

    if truncated:
        return {'status':'search_limit','checked':checked}

    return {'status':'no_match','reason':'nutritional_bounds','checked':checked}


def rank_plan(
    combo, result, minimum, maximum, *, prior_usage=None
):
    """Lower scores indicate more desirable valid plans."""

    totals=result['totals']
    calories=totals['calories']

    slugs=[recipe['slug'] for _,recipe,_ in combo]
    repetition=len(slugs)-len(set(slugs))
    prior_usage = prior_usage or {}
    cross_day_repetition = sum(
        prior_usage.get(slug, 0) for slug in slugs
    )

    weights={
        'breakfast':0.25,
        'lunch':0.30,
        'dinner':0.35,
        'snack':0.10
    }

    meal_weights=[
        weights.get(name.strip().casefold(), 0.25)
        for name,_,_ in combo
    ]

    weight_total=sum(meal_weights)
    distribution=0.0
    portion_penalty=0.0

    for (name,recipe,portion),weight in zip(combo,meal_weights):
        actual=recipe['nutrition_per_serving']['calories']*portion
        expected=calories*weight/weight_total

        distribution+=abs(actual-expected)/max(calories,1)
        portion_penalty+=max(0,portion-2)+max(0,0.5-portion)

    precision=0.0

    for nutrient in minimum.keys() & maximum.keys():
        target=(minimum[nutrient]+maximum[nutrient])/2
        precision+=abs(totals[nutrient]-target)/max(target,1)

    return round(
        3.0*repetition
        + 1.5*cross_day_repetition
        + 2.0*distribution
        + 0.5*portion_penalty
        + precision,
        8
    )
