import unittest
from datetime import datetime, timedelta
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend import rules_engine as re


class TestRulesEngine(unittest.TestCase):

    def test_calculate_age(self):
        today = datetime.now()
        dob = today.replace(year=today.year - 30).strftime("%Y-%m-%d")
        age = re.calculate_age(dob)
        self.assertEqual(age, 30)

    def test_calculate_suggested_investment_high_income(self):
        result = re.calculate_suggested_investment(120000)
        self.assertEqual(result["percentage"], 0.20)
        self.assertEqual(result["amount"], 24000)

    def test_calculate_suggested_investment_mid_income(self):
        result = re.calculate_suggested_investment(70000)
        self.assertEqual(result["percentage"], 0.15)
        self.assertEqual(result["amount"], 10500)

    def test_calculate_suggested_investment_low_income(self):
        result = re.calculate_suggested_investment(20000)
        self.assertEqual(result["percentage"], 0.10)
        self.assertEqual(result["amount"], 3000)  # Should default to min $3000

    def test_determine_risk_level_high(self):
        self.assertEqual(re.determine_risk_level(age=30, salary=60000), re.RiskLevel.HIGH)

    def test_determine_risk_level_medium(self):
        self.assertEqual(re.determine_risk_level(age=45, salary=40000), re.RiskLevel.MEDIUM)

    def test_determine_risk_level_low(self):
        self.assertEqual(re.determine_risk_level(age=65, salary=80000), re.RiskLevel.LOW)

    def test_get_investment_recommendation_high(self):
        dob = (datetime.now().replace(year=datetime.now().year - 30)).strftime("%Y-%m-%d")
        result = re.get_investment_recommendation(dob, 60000)
        self.assertEqual(result["suggested_risk"], re.RiskLevel.HIGH)
        self.assertGreaterEqual(result["suggested_investment"], 3000)
        self.assertIn("Growth Focus", result["description"])

    def test_get_investment_recommendation_medium(self):
        dob = (datetime.now().replace(year=datetime.now().year - 40)).strftime("%Y-%m-%d")
        result = re.get_investment_recommendation(dob, 55000)
        self.assertEqual(result["suggested_risk"], re.RiskLevel.MEDIUM)
        self.assertIn("Balanced", result["description"])

    def test_get_investment_recommendation_low(self):
        dob = (datetime.now().replace(year=datetime.now().year - 65)).strftime("%Y-%m-%d")
        result = re.get_investment_recommendation(dob, 50000)
        self.assertEqual(result["suggested_risk"], re.RiskLevel.LOW)
        self.assertIn("Conservative", result["description"])
        self.assertGreaterEqual(result["suggested_investment"], 3000)


if __name__ == "__main__":
    unittest.main()
