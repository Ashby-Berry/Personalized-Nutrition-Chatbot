import unittest
from copy import deepcopy
from meal_plan_generator import generate_plan
from nutrition_app import NutritionApp
from test_recipe_details import DATA


class RankedPlanningTests(unittest.TestCase):

    def setUp(self):
        self.a = deepcopy(DATA)
        self.b = deepcopy(DATA)
        self.b["slug"] = "alternative-chicken"
        self.b["name"] = "Alternative Chicken"

    def test_ranked_match(self):
        result = generate_plan(
            {"Lunch": [self.a]},
            minimum={"calories": 140},
            maximum={"calories": 150},
            ranked=True
        )
        self.assertEqual(result["status"], "matched")
        self.assertTrue(result["validation"]["within_bounds"])
        self.assertTrue(result["search_complete"])

    def test_recipe_variety(self):
        result = generate_plan(
            {
                "Lunch": [self.a, self.b],
                "Dinner": [self.a, self.b]
            },
            minimum={"calories": 290},
            maximum={"calories": 310},
            portions=[1],
            ranked=True
        )
        self.assertEqual(result["status"], "matched")
        slugs = [
            m["recipe"]["slug"]
            for m in result["meals"]
        ]
        self.assertEqual(len(set(slugs)), 2)

    def test_nutritional_precision(self):
        result = generate_plan(
            {"Lunch": [self.a]},
            minimum={"calories": 70},
            maximum={"calories": 230},
            portions=[0.5, 1, 1.5],
            ranked=True
        )
        self.assertEqual(result["meals"][0]["servings"], 1)

    def test_impossible_bounds(self):
        result = generate_plan(
            {"Lunch": [self.a]},
            minimum={"calories": 1000},
            maximum={},
            ranked=True
        )
        self.assertEqual(result["status"], "no_match")

    def test_search_budget(self):
        result = generate_plan(
            {"Lunch": [self.a, self.b]},
            minimum={"calories": 140},
            maximum={"calories": 150},
            portions=[1],
            search_budget=1,
            ranked=True
        )
        self.assertEqual(result["status"], "matched")
        self.assertFalse(result["search_complete"])
        self.assertEqual(result["checked"], 1)

    def test_allergy_safeguard(self):
        result = generate_plan(
            {"Lunch": [self.a]},
            minimum={"calories": 100},
            maximum={"calories": 300},
            allergies=["milk"],
            ranked=True
        )
        self.assertEqual(result["status"], "no_match")

    def test_meal_category(self):
        app = NutritionApp()
        app.search = lambda **kwargs: {
            "results": [{
                "slug": self.a["slug"],
                "category": "Salad",
                "calories": 149
            }]
        }
        app.details = lambda slug: self.a

        result = app.plan(
            {"Monday": {"Snack": "chicken"}},
            minimum={"calories": 140},
            maximum={"calories": 150}
        )
        self.assertEqual(result["status"], "incomplete")

    def test_required_ingredient(self):
        app = NutritionApp()
        app.search = lambda **kwargs: {
            "results": [{
                "slug": self.a["slug"],
                "category": "Main dish",
                "calories": 149
            }]
        }
        app.details = lambda slug: self.a

        result = app.plan(
            {"Monday": {"Lunch": "banana"}},
            minimum={"calories": 140},
            maximum={"calories": 150}
        )
        self.assertEqual(result["status"], "incomplete")


if __name__ == "__main__":
    unittest.main()
