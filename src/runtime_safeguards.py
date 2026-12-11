"""Host-owned, ephemeral session authorization and trusted recipe storage."""
import json
from copy import deepcopy
from collections import OrderedDict
from time import monotonic
from recipe_details import normalize_recipe

class SessionSafeguards:
    def __init__(self, *, clock=monotonic, ttl=900, capacity=100):
        self.clock=clock; self.ttl=ttl; self.capacity=capacity
        self._approval=None; self._recipes=OrderedDict()
    @staticmethod
    def fingerprint(profile):
        return json.dumps(profile,sort_keys=True,allow_nan=False,separators=(',',':'))
    def confirm(self, profile, *, consent, clinical_clearance):
        self._approval=None
        if consent is True and clinical_clearance is True:
            self._approval=(self.fingerprint(profile),self.clock()+self.ttl)
    def consume(self, profile):
        approval=self._approval; self._approval=None
        return bool(approval and self.clock()<approval[1] and self.fingerprint(profile)==approval[0])
    def remember(self, recipe):
        recipe=normalize_recipe(recipe,recipe['slug']); slug=recipe['slug']
        self._recipes[slug]=(deepcopy(recipe),self.clock()+self.ttl)
        self._recipes.move_to_end(slug)
        while len(self._recipes)>self.capacity: self._recipes.popitem(last=False)
    def resolve(self, slug):
        entry=self._recipes.get(slug)
        if not entry or self.clock()>=entry[1]:
            self._recipes.pop(slug,None); raise ValueError('Recipe not retrieved in this session')
        return deepcopy(entry[0])
    def clear(self):
        self._approval=None; self._recipes.clear()
