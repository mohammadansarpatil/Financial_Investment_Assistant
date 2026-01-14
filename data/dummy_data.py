# data/dummy_data.py
import pandas as pd
from datetime import datetime, timedelta
import random

def generate_dummy_data():
    # User data
    user_count = 47
    domains = ["gmail", "yahoo", "outlook", "protonmail"]
    sectors = ["Technology", "Healthcare", "Finance", "Education", "Retail"]
    
    users = []
    for i in range(1, user_count + 1):
        signup_date = datetime.now() - timedelta(days=random.randint(1, 90))
        users.append({
            "user_id": i,
            "name": f"User {i}",
            "email": f"user{i}@{random.choice(domains)}.com",
            "signup_date": signup_date.strftime("%Y-%m-%d"),
            "last_login": (signup_date + timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d %H:%M"),
            "risk_profile": random.choice(["Low", "Medium", "High"]),
            "portfolio_count": random.randint(1, 5)
        })
    
    # System logs
    actions = ["LOGIN", "DATA_REFRESH", "CONFIG_UPDATE", "USER_UPDATE"]
    statuses = ["SUCCESS", "FAILED", "WARNING"]
    
    logs = []
    for i in range(1, 102):
        logs.append({
            "timestamp": (datetime.now() - timedelta(minutes=random.randint(1, 1440))).strftime("%Y-%m-%d %H:%M"),
            "action": random.choice(actions),
            "status": random.choice(statuses),
            "admin_user": f"admin{random.randint(1, 3)}",
            "details": f"Action performed on {random.choice(['users', 'system', 'portfolios'])}"
        })
    
    return {
        "users": pd.DataFrame(users),
        "logs": pd.DataFrame(logs)
    }