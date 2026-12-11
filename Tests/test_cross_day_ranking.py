import unittest
from meal_plan_generator import rank_plan, generate_plan


class CrossDayRankingTests(unittest.TestCase):

    def setUp(self):
        self.a = {
            "slug": "recipe-a",
            "nutrition_per_serving": {
                "calories": 500,
                "protein_g": 30,
                "carbs_g": 50,
                "fat_g": 20
            }
        }

        self.b = {
            **self.a,
            "slug": "recipe-b"
        }

        self.minimum = {
            "calories": 450,
            "protein_g": 25
        }

        self.maximum = {
            "calories": 550,
            "protein_g": 35
        }

        self.result = {
            "totals": {
                "calories": 500,
                "protein_g": 30,
                "carbs_g": 50,
                "fat_g": 20
            }
        }

    def score(self, recipe, history=None):
        return rank_plan(
            [("Lunch", recipe, 1)],
            self.result,
            self.minimum,
            self.maximum,
            prior_usage=history
        )

    def test_unused_recipe_preferred(self):
        history = {"recipe-a": 1}
        self.assertLess(
            self.score(self.b, history),
            self.score(self.a, history)
        )

    def test_repetition_remains_rankable(self):
        score = self.score(
            self.a, {"recipe-a": 5}
        )
        self.assertEqual(
            score,
            self.score(self.a) + 7.5
        )

    def test_cumulative_repetition(self):
        once = self.score(
            self.a, {"recipe-a": 1}
        )
        twice = self.score(
            self.a, {"recipe-a": 2}
        )
        self.assertAlmostEqual(twice - once, 1.5)

    def test_nutritional_priority(self):
        result = generate_plan(
            {"Lunch": []},
            minimum=self.minimum,
            maximum=self.maximum,
            ranked=True,
            prior_usage={"recipe-a": 10}
        )
        self.assertEqual(result["status"], "no_match")

    def test_empty_history_compatibility(self):
        self.assertEqual(
            self.score(self.a),
            self.score(self.a, {})
        )

    def test_invalid_history(self):
        for history in (
            {"recipe-a": -1},
            {"recipe-a": True},
            {"recipe-a": 1.5},
            ["recipe-a"]
        ):
            with self.subTest(history=history):
                with self.assertRaises(ValueError):
                    generate_plan(
                        {"Lunch": []},
                        minimum=self.minimum,
                        maximum=self.maximum,
                        ranked=True,
                        prior_usage=history
                    )


if __name__ == "__main__":
    unittest.main()
