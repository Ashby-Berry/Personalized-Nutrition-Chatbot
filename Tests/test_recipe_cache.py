import unittest
import io
import json

from urllib.error import HTTPError
from nutrition_app import (
    NutritionApp,
    Transport,
    RecipeCache,
    ProviderUnavailable
)
from test_recipe_details import DATA


class RecipeCacheTests(unittest.TestCase):

    def setUp(self):
        self.now = 0
        self.calls = []

        def opener(url, timeout):
            self.calls.append(url)

            if "/recipes/" in url:
                result = DATA
            else:
                result = {
                    "results": [{
                        "slug": DATA["slug"],
                        "name": "2-Step Chicken",
                        "category": "Main dish",
                        "calories": 149
                    }]
                }

            return io.BytesIO(
                json.dumps(result).encode()
            )

        self.transport = Transport(
            opener,
            clock=lambda: self.now
        )

        self.app = NutritionApp(self.transport)

    def test_recipe_reuse(self):
        first = self.app.details(DATA["slug"])
        second = self.app.details(DATA["slug"])

        self.assertEqual(first, second)
        self.assertEqual(len(self.calls), 1)

    def test_search_reuse(self):
        first = self.app.search(q="chicken", limit=10)
        second = self.app.search(limit=10, q="chicken")

        self.assertEqual(first, second)
        self.assertEqual(len(self.calls), 1)

    def test_shared_transport(self):
        second_app = NutritionApp(self.transport)

        first = self.app.details(DATA["slug"])
        second = second_app.details(DATA["slug"])

        self.assertEqual(first, second)
        self.assertEqual(len(self.calls), 1)

    def test_expiration(self):
        self.app.details(DATA["slug"])
        self.app.search(q="chicken")

        self.now = 3599
        self.app.search(q="chicken")
        self.assertEqual(len(self.calls), 2)

        self.now = 3600
        self.app.search(q="chicken")
        self.assertEqual(len(self.calls), 3)

        self.now = 86399
        self.app.details(DATA["slug"])
        self.assertEqual(len(self.calls), 3)

        self.now = 86400
        self.app.details(DATA["slug"])
        self.assertEqual(len(self.calls), 4)

    def test_capacity(self):
        cache = RecipeCache(
            capacity=2,
            ttl=100,
            clock=lambda: self.now
        )

        cache.put("a", {"value": 1})
        cache.put("b", {"value": 2})

        cache.get("a")
        cache.put("c", {"value": 3})

        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), {"value": 1})
        self.assertEqual(cache.get("c"), {"value": 3})
        self.assertEqual(len(cache.entries), 2)

    def test_mutation_protection(self):
        first = self.app.details(DATA["slug"])
        original_name = first["name"]

        first["name"] = "Modified recipe"
        first["nutrition_per_serving"]["calories"] = 0

        second = self.app.details(DATA["slug"])

        self.assertEqual(second["name"], original_name)
        self.assertGreater(
            second["nutrition_per_serving"]["calories"],
            0
        )
        self.assertEqual(len(self.calls), 1)

    def test_failed_requests_not_cached(self):
        original_opener = self.transport.opener

        def fail(url, timeout):
            self.calls.append(url)
            raise HTTPError(
                url, 503, "Unavailable", {}, None
            )

        self.transport.opener = fail

        with self.assertRaises(ProviderUnavailable):
            self.app.details(DATA["slug"])

        self.assertIsNone(
            self.transport.recipe_cache.get(DATA["slug"])
        )

        self.transport.opener = original_opener
        result = self.app.details(DATA["slug"])

        self.assertEqual(result["slug"], DATA["slug"])
        self.assertEqual(len(self.calls), 2)

    def test_personal_calculations_not_cached(self):
        from unittest.mock import patch

        profile = {
            "age": 25,
            "sex": "male",
            "height_cm": 180,
            "weight_kg": 80,
            "activity": "active",
            "goal": "maintenance"
        }

        with patch(
            "nutrition_app.calculate",
            return_value={"calories": 2500}
        ) as calculator:

            for _ in range(2):
                self.app.targets(
                    consent=True,
                    clinical_clearance=True,
                    **profile
                )

            self.assertEqual(calculator.call_count, 2)

        self.assertEqual(
            len(self.transport.recipe_cache.entries), 0
        )

        self.assertEqual(
            len(self.transport.search_cache.entries), 0
        )

    def test_search_isolation(self):
        self.app.search(q="chicken")
        self.app.search(q="beef")
        self.app.search(q="chicken", limit=5)
        self.app.search(q="chicken")

        self.assertEqual(len(self.calls), 3)


if __name__ == "__main__":
    unittest.main()
