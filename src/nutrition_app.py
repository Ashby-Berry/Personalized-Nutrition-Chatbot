"""Application facade: trusted transport, bounded retrieval and daily planning."""
from collections import deque, OrderedDict
from copy import deepcopy
import json
from threading import Lock
from time import monotonic
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from personalized_nutrition import calculate
from recipe_search import search_recipes, RecipeSearchError
from recipe_details import recipe_details
from recipe_filtering import filter_recipes
from nutritional_validation import validate_nutrition
from meal_plan_generator import generate_plan

class ProviderUnavailable(RuntimeError): pass
class RateLimit(ProviderUnavailable): pass
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs): return None

class RecipeCache:
    """Bounded, thread-safe cache for public recipe data."""

    def __init__(self, capacity, ttl, clock=monotonic):
        self.capacity = capacity
        self.ttl = ttl
        self.clock = clock
        self.entries = OrderedDict()
        self.lock = Lock()

    def get(self, key):
        with self.lock:
            if key not in self.entries:
                return None

            expires, value = self.entries[key]

            if self.clock() >= expires:
                del self.entries[key]
                return None

            self.entries.move_to_end(key)
            return deepcopy(value)

    def put(self, key, value):
        with self.lock:
            now = self.clock()

            for existing, (expires, _) in list(
                self.entries.items()
            ):
                if now >= expires:
                    del self.entries[existing]

            self.entries[key] = (
                now + self.ttl,
                deepcopy(value)
            )

            self.entries.move_to_end(key)

            while len(self.entries) > self.capacity:
                self.entries.popitem(last=False)


class Transport:
    def __init__(self, opener=None, clock=monotonic, minute_limit=20, detail_limit=100):
        if opener is None:
            client = build_opener(NoRedirect())
            client.addheaders = [
                ("User-Agent", "NutritionChatbotPrototype/1.0"),
                ("Accept", "application/json")
            ]
            self.opener = client.open
        else:
            self.opener = opener
        self.clock=clock; self.minute_limit=minute_limit; self.detail_limit=detail_limit
        self.recent=deque(); self.details=deque(); self.lock=Lock(); self.blocked_until=0

        self.recipe_cache = RecipeCache(
            capacity=256,
            ttl=86400,
            clock=clock
        )

        self.search_cache = RecipeCache(
            capacity=128,
            ttl=3600,
            clock=clock
        )

    def __call__(self,url,timeout=15):
        p=urlsplit(url)
        if p.scheme!='https' or p.netloc!='myplate.food' or not p.path.startswith('/api/v1/'):
            raise ValueError('Unapproved provider URL')
        detail=p.path.startswith('/api/v1/recipes/')
        with self.lock:
            now=self.clock()
            for queue,window in ((self.recent,60),(self.details,86400)):
                while queue and now-queue[0]>=window: queue.popleft()
            if now<self.blocked_until or len(self.recent)>=self.minute_limit or (detail and len(self.details)>=self.detail_limit):
                raise RateLimit('Provider request budget exhausted; retry later')
            self.recent.append(now)
            if detail: self.details.append(now)
        try: return self.opener(url,timeout=timeout)
        except HTTPError as e:
            if e.code==429:
                with self.lock: self.blocked_until=max(self.blocked_until,self.clock()+60)
                raise RateLimit('Provider rate limited; retry later') from None
            raise ProviderUnavailable('Provider HTTP error') from None
        except (URLError,OSError): raise ProviderUnavailable('Provider unavailable') from None

class NutritionApp:
    def __init__(self,transport=None): self.transport=transport or Transport()
    def targets(self, *, consent=False, clinical_clearance=False, **profile):
        if consent is not True or clinical_clearance is not True: raise ValueError('Confirm transmission consent and absence of clinical exclusions')
        return calculate(**profile,opener=self.transport)
    def search(self, **query):
        cache = getattr(
            self.transport, "search_cache", None
        )

        if cache is None:
            return search_recipes(
                **query, opener=self.transport
            )

        key = json.dumps(
            query,
            sort_keys=True,
            allow_nan=False,
            separators=(",", ":")
        )

        cached = cache.get(key)

        if cached is not None:
            return cached

        result = search_recipes(
            **query, opener=self.transport
        )

        cache.put(key, result)
        return result

    def details(self, slug):
        cache = getattr(
            self.transport, "recipe_cache", None
        )

        if cache is None:
            return recipe_details(
                slug, opener=self.transport
            )

        if not isinstance(slug, str):
            raise ValueError("Invalid recipe slug")

        cached = cache.get(slug)

        if cached is not None:
            return cached

        result = recipe_details(
            slug, opener=self.transport
        )

        cache.put(slug, result)
        return result
    def plan(self, days, *, minimum, maximum, exclude=(), require=(), allergies=(), portions=(.5,1,1.5,2)):
        """Days map to named meals, each containing a recipe search query. Reuse request-local and shared recipe caches."""
        if not isinstance(days,dict) or not 1<=len(days)<=7: raise ValueError('Expected 1–7 days')
        for day,meals in days.items():
            if not isinstance(day,str) or not day.strip() or not isinstance(meals,dict) or not 1<=len(meals)<=8 or any(not isinstance(n,str) or not n.strip() or not isinstance(q,str) or not q.strip() for n,q in meals.items()): raise ValueError('Invalid day or meal queries')
        if allergies: return {'status':'no_match','reason':'allergen_safety_unverified','days':{}}
        cache={}; searches={}; results={}
        prior_usage={}
        for day,meals in days.items():
            candidates={}
            for meal,q in meals.items():
                categories={
                    'breakfast':('Breakfast',),
                    'lunch':('Main dish','Salad','Soup'),
                    'dinner':('Main dish',),
                    'snack':('Snack','Dessert','Beverage')
                }

                allowed=categories.get(meal.strip().casefold(),())
                key=(q,allowed)

                if key not in searches:
                    envelope=self.search(q=q,limit=30)
                    rows=envelope.get('results')

                    if not isinstance(rows,list) or len(rows)>30:
                        raise ProviderUnavailable('Unexpected search results')

                    for row in rows:
                        if not isinstance(row,dict) or not isinstance(row.get('slug'),str):
                            raise ProviderUnavailable('Invalid search result')

                    eligible=[
                        row for row in rows
                        if not allowed or
                        str(row.get('category','')).casefold()
                        in {c.casefold() for c in allowed}
                    ]

                    eligible.sort(
                        key=lambda row: row.get('calories') or 0,
                        reverse=True
                    )

                    searches[key]=[]

                    for row in eligible[:3]:
                        slug=row['slug']

                        if slug not in cache:
                            cache[slug]=self.details(slug)

                        searches[key].append(cache[slug])

                candidates[meal]=filter_recipes(
                    searches[key],
                    require=[q]
                )['matches']
            results[day]=generate_plan(
                candidates,
                minimum=minimum,
                maximum=maximum,
                exclude=exclude,
                require=require,
                portions=portions,
                ranked=True,
                prior_usage=prior_usage
            )

            if results[day]['status'] == 'matched':
                for meal in results[day]['meals']:
                    slug = meal['recipe']['slug']
                    prior_usage[slug] = (
                        prior_usage.get(slug, 0) + 1
                    )
        return {'status':'matched' if all(r['status']=='matched' for r in results.values()) else 'incomplete','days':results}
