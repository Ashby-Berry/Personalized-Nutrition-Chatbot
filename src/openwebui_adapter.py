"""Native Open WebUI tool adapter; no independent HTTP server."""
import json
from threading import RLock
from collections import OrderedDict
from time import monotonic
from nutrition_app import NutritionApp, Transport
from tool_registry import ToolRegistry

_sessions = OrderedDict()
_lock = RLock()
_transport = Transport()

class Tools:
    def __init__(self):
        pass

    def _session(self, user, metadata):
        uid = (user or {}).get('id')
        cid = (metadata or {}).get('chat_id')
        if not isinstance(uid,str) or not uid or not isinstance(cid,str) or not cid:
            raise ValueError('Authenticated user and chat required')
        now = monotonic()
        for key, (stamp, _) in list(_sessions.items()):
            if now-stamp >= 900: del _sessions[key]
        key = (uid,cid)
        if key not in _sessions:
            _sessions[key] = (now, ToolRegistry(NutritionApp(_transport)))
        registry = _sessions[key][1]
        _sessions[key] = (now,registry)
        _sessions.move_to_end(key)
        while len(_sessions)>100: _sessions.popitem(last=False)
        return registry

    async def _invoke(self,name,args,user,metadata,event_call=None):
        import asyncio
        def run():
            with _lock:
                try: return self._session(user,metadata).invoke(name,args)
                except ValueError: return {'ok':False,'error':'session_required'}
        if name=='calculate':
            from tool_registry import PROFILE, Draft202012Validator
            if not Draft202012Validator(PROFILE).is_valid(args): return json.dumps({'ok':False,'error':'invalid_arguments'})
            if event_call is None: return json.dumps({'ok':False,'error':'confirmation_required'})
            try:
                with _lock: registry=self._session(user,metadata)
                accepted=await event_call({'type':'confirmation','data':{'title':'Confirm nutrition calculation','message':'Send this exact profile to myplate.food? Confirm only if you are an adult, not pregnant or breastfeeding, and have no eating disorder or medical condition requiring supervised nutrition. '+json.dumps(args,sort_keys=True)}})
                if accepted is not True: return json.dumps({'ok':False,'error':'confirmation_required'})
                def confirmed():
                    with _lock:
                        if self._session(user,metadata) is not registry: return {'ok':False,'error':'session_expired'}
                        registry.confirm_profile(args,consent=True,clinical_clearance=True)
                        return registry.invoke(name,args)
                return json.dumps(await asyncio.to_thread(confirmed),allow_nan=False)
            except Exception: return json.dumps({'ok':False,'error':'confirmation_unavailable'})
        return json.dumps(await asyncio.to_thread(run),allow_nan=False)

    async def calculate(self, profile: dict, __user__: dict=None, __metadata__: dict=None, __event_call__=None) -> str:
        """Calculate nutrition targets from an adult profile after explicit user confirmation. Profile includes age, sex, activity, goal, measurements and resistance_training."""
        return await self._invoke('calculate',profile,__user__,__metadata__,__event_call__)

    async def search_recipes(self, query: dict, __user__: dict=None, __metadata__: dict=None) -> str:
        """Search recipes using q, ingredients, category, food_group, max_calories, min_rating, limit or offset."""
        raw = await self._invoke('search_recipes',query,__user__,__metadata__)
        data = json.loads(raw)
        if data.get("ok") is True:
            result = data["result"]
            fields = ("slug", "name", "calories",
                      "category", "food_groups", "recipe_url")
            result["results"] = [
                {k: recipe[k] for k in fields if k in recipe}
                for recipe in result["results"]
            ]
        return json.dumps(data, separators=(",", ":"), allow_nan=False)

    async def recipe_details(self, slug: str, __user__: dict=None, __metadata__: dict=None) -> str:
        """Retrieve source recipe details by slug."""
        raw = await self._invoke('recipe_details',{'slug':slug},__user__,__metadata__)
        data = json.loads(raw)
        if data.get("ok") is True:
            result = data["result"]
            fields = (
                "slug", "name", "serving_size", "yield",
                "ingredients", "directions", "notes",
                "nutrition_per_serving", "food_groups",
                "recipe_url", "source_url", "source"
            )
            data["result"] = {
                k: result[k] for k in fields if k in result
            }
        return json.dumps(data, separators=(",", ":"), allow_nan=False)

    async def filter_recipes(self, request: dict, __user__: dict=None, __metadata__: dict=None) -> str:
        """Filter retrieved recipe slugs using recipes, minimum, maximum, exclude, require and allergies."""
        raw = await self._invoke('filter_recipes',request,__user__,__metadata__)
        data = json.loads(raw)
        if data.get("ok") is True:
            result = data["result"]
            fields = (
                "slug", "name", "serving_size",
                "nutrition_per_serving", "recipe_url"
            )
            result["matches"] = [
                {k: recipe[k] for k in fields if k in recipe}
                for recipe in result["matches"]
            ]
        return json.dumps(data, separators=(",", ":"), allow_nan=False)

    async def validate_nutrition(self, request: dict, __user__: dict=None, __metadata__: dict=None) -> str:
        """Calculate and validate portion-adjusted nutrition.
        Request format:
        {"items": [{"recipe": "2-step-chicken", "servings": 2}],
         "minimum": {"protein_g": 30},
         "maximum": {"calories": 350}}
        Each item must contain recipe (a previously retrieved slug)
        and servings (a positive number).
        Allowed nutrient keys: calories, protein_g, carbs_g, fat_g.
        Retrieve recipe_details before calling this tool.
        """
        return await self._invoke('validate_nutrition',request,__user__,__metadata__)

    async def generate_plan(self, request: dict, __user__: dict=None, __metadata__: dict=None) -> str:
        """Generate a daily plan using meals mapped to retrieved slugs, minimum and maximum bounds, and optional restrictions and portions."""
        raw = await self._invoke('generate_plan',request,__user__,__metadata__)
        data = json.loads(raw)
        if data.get("ok") is True:
            result = data["result"]
            fields = (
                "slug", "name", "serving_size", "yield",
                "ingredients", "directions", "notes",
                "nutrition_per_serving", "recipe_url",
                "source_url", "source"
            )
            for meal in result.get("meals", []):
                recipe = meal["recipe"]
                meal["recipe"] = {
                    k: recipe[k] for k in fields if k in recipe
                }
        return json.dumps(data, separators=(",", ":"), allow_nan=False)

    async def plan_days(self, request: dict, __user__: dict=None, __metadata__: dict=None) -> str:
        """Generate ranked daily or multi-day meal plans.

        Preferred tool for complete meal plans when specific recipes
        have not already been selected.

        Request format:
        {
            "days": {
                "Monday": {
                    "Breakfast": "egg",
                    "Lunch": "chicken",
                    "Dinner": "beef",
                    "Snack": "yogurt"
                }
            },
            "minimum": {"calories": 2000, "protein_g": 140},
            "maximum": {"calories": 2300, "protein_g": 180},
            "portions": [0.5, 1, 1.5, 2]
        }

        Supports one to seven days and up to eight meals per day.
        Use simple ingredient terms as meal search queries.
        Allowed nutrients: calories, protein_g, carbs_g, fat_g.
        Optional restrictions: exclude, require, allergies.
        Restrictions apply globally to candidate recipes.
        Minimum and maximum bounds apply separately to each day.
        The backend retrieves, filters, ranks and validates recipes.
        Inspect each day's status and validated nutritional totals.
        A matched plan may have search_complete=false.
        Never claim an incomplete plan satisfies all requirements.
        """
        raw = await self._invoke(
            'plan_days', request, __user__, __metadata__
        )
        data = json.loads(raw)

        if data.get("ok") is True:
            result = data["result"]

            for day in result.get("days", {}).values():
                if day.get("status") != "matched":
                    continue

                validation = day["validation"]
                entries = validation["entries"]
                meals = day["meals"]

                if len(entries) != len(meals):
                    return json.dumps({
                        "ok": False,
                        "error": "invalid_or_incomplete_data"
                    })

                compact_meals = []

                for meal, entry in zip(meals, entries):
                    recipe = meal["recipe"]

                    if (
                        recipe["slug"] != entry["slug"]
                        or meal["servings"] != entry["servings"]
                    ):
                        return json.dumps({
                            "ok": False,
                            "error": "invalid_or_incomplete_data"
                        })

                    compact_meals.append({
                        "meal": meal["meal"],
                        "recipe": {
                            k: recipe[k]
                            for k in (
                                "slug", "name", "serving_size",
                                "yield", "recipe_url"
                            )
                            if k in recipe
                        },
                        "servings": meal["servings"],
                        "portion_nutrition": entry["nutrition"]
                    })

                day["meals"] = compact_meals
                day["validation"] = {
                    k: validation[k]
                    for k in (
                        "totals", "within_bounds",
                        "issues", "bounds_checked"
                    )
                }

        return json.dumps(
            data, separators=(",", ":"), allow_nan=False
        )
