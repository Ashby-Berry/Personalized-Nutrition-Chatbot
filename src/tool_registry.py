"""Provider-neutral function schemas and restricted dispatcher."""
import json
from jsonschema import Draft202012Validator
from nutrition_app import NutritionApp, ProviderUnavailable, RateLimit
from recipe_search import RecipeSearchError
from nutrition_targets import FACTORS
from recipe_filtering import filter_recipes
from nutritional_validation import validate_nutrition
from meal_plan_generator import generate_plan
from runtime_safeguards import SessionSafeguards

def obj(props, required=()):
    return {'type':'object','properties':props,'required':list(required),'additionalProperties':False}
S={'type':'string','minLength':1,'maxLength':500}
N={'type':'number','minimum':0}
B={'type':'boolean'}
I={'type':'integer','minimum':0}
A={'type':'array','items':S,'maxItems':20}
R={'type':'string','pattern':'^[a-z0-9]+(?:-[a-z0-9]+)*$','maxLength':200}
RA={'type':'array','items':R,'maxItems':100}
BOUNDS=obj({k:N for k in ('calories','protein_g','carbs_g','fat_g')})
RESTRICT={'exclude':A,'require':A,'allergies':A}
LIMITS={'minimum':BOUNDS,'maximum':BOUNDS}
PORTIONS={'type':'array','items':{'type':'number','exclusiveMinimum':0,'maximum':100},'minItems':1,'maxItems':10}
PROFILE=obj({'age':{'type':'integer','minimum':18},'sex':{'enum':['male','female']},'activity':{'enum':['sedentary','moderately-active','active','very-active']},'goal':{'enum':sorted(FACTORS)},'height_cm':N,'weight_kg':N,'height_ft':I,'height_in':N,'weight_lb':N,'resistance_training':B},('age','sex','activity','goal'))
PROFILE['oneOf']=[{'required':['height_cm','weight_kg'],'not':{'anyOf':[{'required':[k]} for k in ('height_ft','height_in','weight_lb')]}},{'required':['height_ft','height_in','weight_lb'],'not':{'anyOf':[{'required':[k]} for k in ('height_cm','weight_kg')]}}]
DEFINITIONS={
'calculate':('Calculate adult nutrition targets; requires independently confirmed consent and clinical screening.',PROFILE),
'search_recipes':('Find candidate recipe slugs; search calories are per serving.',obj({'q':S,'ingredients':A,'food_group':{'enum':['fruits','vegetables','grains','protein-foods','dairy']},'category':S,'max_calories':N,'min_rating':{'type':'number','minimum':0,'maximum':5},'limit':{'type':'integer','minimum':1,'maximum':100},'offset':I})),
'recipe_details':('Retrieve source recipe details by slug.',obj({'slug':{'type':'string','pattern':'^[a-z0-9]+(?:-[a-z0-9]+)*$','maxLength':200}},['slug'])),
'filter_recipes':('Filter previously retrieved recipe slugs; never certify allergy safety.',obj({'recipes':RA,**LIMITS,**RESTRICT},['recipes'])),
'validate_nutrition':('Calculate portion-adjusted nutrition from previously retrieved recipe slugs.',obj({'items':{'type':'array','minItems':1,'maxItems':1000,'items':obj({'recipe':R,'servings':{'type':'number','exclusiveMinimum':0,'maximum':100}},['recipe','servings'])},**LIMITS},['items'])),
'generate_plan':('Select meals from previously retrieved candidate slugs within explicit daily bounds.',obj({'meals':{'type':'object','minProperties':1,'maxProperties':8,'additionalProperties':RA},**LIMITS,**RESTRICT,'portions':PORTIONS},['meals','minimum','maximum'])),
'plan_days':('Retrieve and generate up to seven daily plans using explicit bounds.',obj({'days':{'type':'object','minProperties':1,'maxProperties':7,'additionalProperties':{'type':'object','minProperties':1,'maxProperties':8,'additionalProperties':S}},**LIMITS,**RESTRICT,'portions':PORTIONS},['days','minimum','maximum']))}

def definitions():
    return json.loads(json.dumps([{'type':'function','function':{'name':n,'description':d,'parameters':s}} for n,(d,s) in DEFINITIONS.items()]))

class ToolRegistry:
    def __init__(self,app=None, safeguards=None):
        self.app=app or NutritionApp(); self.safeguards=safeguards or SessionSafeguards()
    def confirm_profile(self,profile,*,consent,clinical_clearance):
        Draft202012Validator(PROFILE).validate(profile)
        self.safeguards.confirm(profile,consent=consent,clinical_clearance=clinical_clearance)
    def clear_session(self): self.safeguards.clear()
    def invoke(self,name,args,*,consent=False,clinical_clearance=False):
        if not isinstance(name,str) or name not in DEFINITIONS: return {'ok':False,'error':'unknown_tool'}
        try:
            raw=json.dumps(args,allow_nan=False)
            if len(raw)>2_000_000: raise ValueError()
            Draft202012Validator(DEFINITIONS[name][1]).validate(args)
        except Exception: return {'ok':False,'error':'invalid_arguments'}
        try:
            if name=='calculate':
                if not self.safeguards.consume(args): return {'ok':False,'error':'confirmation_required'}
                result=self.app.targets(**args,consent=True,clinical_clearance=True)
            else:
                args=json.loads(raw)
                if name=='filter_recipes': args['recipes']=[self.safeguards.resolve(x) for x in args['recipes']]
                if name=='validate_nutrition': args['items']=[{**x,'recipe':self.safeguards.resolve(x['recipe'])} for x in args['items']]
                if name=='generate_plan': args['meals']={k:[self.safeguards.resolve(x) for x in v] for k,v in args['meals'].items()}
                fn={'search_recipes':self.app.search,'recipe_details':self.app.details,'filter_recipes':filter_recipes,'validate_nutrition':validate_nutrition,'generate_plan':generate_plan,'plan_days':self.app.plan}[name]
                result=fn(**args)
                if name=='recipe_details': self.safeguards.remember(result)
            return {'ok':True,'result':result}
        except RateLimit: return {'ok':False,'error':'rate_limit'}
        except (ProviderUnavailable,RecipeSearchError,OSError): return {'ok':False,'error':'provider_unavailable'}
        except (ValueError,TypeError,KeyError): return {'ok':False,'error':'invalid_or_incomplete_data'}
