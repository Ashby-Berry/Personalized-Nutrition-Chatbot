import unittest
from nutrition_targets import goal_calories

class TestTargets(unittest.TestCase):
    def setUp(self):
        self.response = dict(calculator='calorie-needs', tdee=3071, bmr=1780, weight_loss_floor_kcal=1500, weight_loss_withheld=None, weight_loss_targets=[{'intake':2821},{'intake':2571},{'intake':2321}])
    def test_goals(self):
        for goal, expected in [('cutting',2610),('lean_bulking',3225),('bulking',3378),('maintenance',3071),('recomposition',3071)]:
            with self.subTest(goal=goal): self.assertEqual(goal_calories(self.response,goal),expected)
    def test_withheld(self):
        self.response['weight_loss_withheld']='withheld'
        with self.assertRaises(ValueError): goal_calories(self.response,'cutting')
    def test_floor(self):
        self.response['weight_loss_floor_kcal']=2700
        self.assertEqual(goal_calories(self.response,'cutting'),2700)
    def test_invalid_goal(self):
        with self.assertRaises(ValueError): goal_calories(self.response,'unknown')
    def test_invalid_tdee(self):
        self.response['tdee']=0
        with self.assertRaises(ValueError): goal_calories(self.response,'maintenance')

if __name__ == '__main__': unittest.main()
