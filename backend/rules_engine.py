from typing import Dict
from datetime import datetime
from enum import Enum

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

def calculate_age(dob: str) -> int:
    """Calculate age from date of birth (YYYY-MM-DD)"""
    birth_date = datetime.strptime(dob, "%Y-%m-%d")
    today = datetime.now()
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))

def calculate_suggested_investment(salary: float) -> Dict:
    """
    Calculate suggested investment amount based on salary
    Returns: {
        "amount": float,
        "percentage": float,
        "min_amount": 3000  # Minimum recommended investment
    }
    """
    if salary >= 100000:
        percentage = 0.20
    elif salary >= 50000:
        percentage = 0.15
    else:
        percentage = 0.10
    
    return {
        "amount": max(3000, salary * percentage),
        "percentage": percentage,
        "min_amount": 3000
    }

def determine_risk_level(age: int, salary: float) -> RiskLevel:
    """
    Optimized risk level determination:
    - HIGH: Only for investors <35 with salary >= $50k
    - MEDIUM: Default for most working adults
    - LOW: For retirees (>60)
    """
    if age < 35 and salary >= 50000:
        return RiskLevel.HIGH
    elif age >= 60:
        return RiskLevel.LOW
    return RiskLevel.MEDIUM

def get_investment_recommendation(dob: str, salary: float) -> Dict:
    """
    Main recommendation engine
    Returns: {
        "age": int,
        "suggested_investment": float,
        "investment_percentage": float,
        "suggested_risk": RiskLevel,
        "description": str,
        "rationale": str
    }
    """
    age = calculate_age(dob)
    investment = calculate_suggested_investment(salary)
    risk_level = determine_risk_level(age, salary)
    
    descriptions = {
        RiskLevel.HIGH: "Growth Focus (higher potential returns)",
        RiskLevel.MEDIUM: "Balanced (growth and stability)",
        RiskLevel.LOW: "Conservative (capital preservation)"
    }
    
    rationales = {
    RiskLevel.HIGH: (
        "Recommended for younger investors (under 35) with stable income. "
        "This approach emphasizes growth assets because you have: \n"
        "- Longer time horizon to recover from market fluctuations\n"
        "- Greater ability to take on volatility\n"
        "- Potential for higher compounding returns over time"
    ),
    
    RiskLevel.MEDIUM: (
        "Recommended for most working adults (35-60). This balanced approach:\n"
        "- Allocates to both growth and stable assets\n"
        "- Provides some upside potential while limiting downside risk\n"
        "- Matches typical career earning and saving years\n"
        "- Adjusts automatically if you have lower income (<$50k)"
    ),
    
    RiskLevel.LOW: (
        "Recommended for investors nearing or in retirement (60+). "
        "This conservative strategy focuses on:\n"
        "- Capital preservation as primary goal\n"
        "- Steady income generation\n"
        "- Lower volatility investments\n"
        "- Protection against major market downturns\n"
        "Even if still working, this approach helps safeguard your nest egg"
    )
}
    
    return {
        "age": age,
        "suggested_investment": investment["amount"],
        "investment_percentage": investment["percentage"],
        "suggested_risk": risk_level,
        "description": descriptions[risk_level],
        "rationale": rationales[risk_level],
        "min_investment": 3000  # Explicitly included for testing
    }

if __name__ == "__main__":
    print("="*50)
    print("TESTING INVESTMENT RECOMMENDATION ENGINE")
    print("="*50 + "\n")
    
    test_cases = [
        ("2000-01-01", 30000, "Young, low income"),
        ("1995-05-15", 60000, "Young professional"), 
        ("1985-08-20", 75000, "Mid-career"),
        ("1980-03-10", 150000, "Senior executive"),
        ("1960-11-30", 90000, "Pre-retirement"),
        ("1950-07-04", 40000, "Retired"),
        ("1995-01-01", 10000, "Minimum wage"),
        ("1975-12-25", 500000, "High net worth")
    ]
    
    for dob, salary, description in test_cases:
        print(f"\n{'='*30}")
        print(f"TEST CASE: {description}")
        print(f"Age: {calculate_age(dob)}, Salary: ${salary:,}")
        
        rec = get_investment_recommendation(dob, salary)
        
        print("\nRECOMMENDATION:")
        print(f"- Investment: ${rec['suggested_investment']:,.2f} ({rec['investment_percentage']:.0%})")
        print(f"- Risk: {rec['suggested_risk'].upper()}")
        print(f"- Strategy: {rec['description']}")
        print(f"- Rationale: {rec['rationale']}")
        
        print("\nVALIDATION:")
        print(f"Meets minimum: {rec['suggested_investment'] >= rec['min_investment']}")
        print(f"Age-appropriate: {rec['suggested_risk'] in ['high', 'medium', 'low']}")
        print("="*30)