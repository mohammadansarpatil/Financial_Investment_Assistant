import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
import random
import subprocess
from frontend.navigation import go_to_main_app, go_to_onboarding

# Configuration
ADMIN_CONFIG = {
    "credentials": {
        "username": "admin",
        "password": "securepassword123"
    },
    "page_config": {
        "page_title": "Admin Portal",
        "page_icon": "🔐",
        "layout": "wide"
    }
}

# Generate dummy data
def generate_dummy_data():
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

DUMMY_DATA = generate_dummy_data()

def show_login():
    st.set_page_config(**ADMIN_CONFIG["page_config"])
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("## 👋 Welcome Back, Admin")
        st.markdown("### 🔐 Admin Login")
        st.markdown("Fields marked with * are required")

        with st.form("admin_login"):
            username = st.text_input("Username *", placeholder="Enter admin username")
            password = st.text_input("Password *", type="password", placeholder="Enter password")
            login_clicked = st.form_submit_button("Login", use_container_width=True)

            if login_clicked:
                if (username == ADMIN_CONFIG["credentials"]["username"] and 
                    password == ADMIN_CONFIG["credentials"]["password"]):
                    st.session_state.admin_authenticated = True
                    st.rerun()
                else:
                    st.error("Invalid credentials")

        if st.button("← Back to Onboarding", use_container_width=True):
            go_to_onboarding()

def show_user_management():
    st.subheader("User Management")
    tab1, tab2, tab3 = st.tabs(["User List", "Analytics", "Activity Logs"])

    with tab1:
        st.write("Registered Users")
        page_size = 10
        page_number = st.number_input("Page", min_value=1, 
                                    max_value=len(DUMMY_DATA["users"])//page_size+1, 
                                    value=1)

        start_idx = (page_number-1)*page_size
        end_idx = start_idx + page_size

        st.dataframe(DUMMY_DATA["users"].iloc[start_idx:end_idx], 
                    use_container_width=True,
                    column_config={
                        "user_id": "ID",
                        "name": "Name",
                        "email": "Email",
                        "signup_date": "Signup Date",
                        "last_login": "Last Login",
                        "risk_profile": "Risk Profile",
                        "portfolio_count": "Portfolios"
                    })

    with tab2:
        st.write("User Signups Over Time")
        signups = DUMMY_DATA["users"].groupby("signup_date").size().reset_index(name="count")
        fig = px.line(signups, x="signup_date", y="count", 
                     title="Daily User Signups",
                     markers=True)
        st.plotly_chart(fig, use_container_width=True)

    with tab3:
        st.write("Recent User Activity")
        st.dataframe(DUMMY_DATA["users"].sort_values("last_login", ascending=False).head(10),
                    use_container_width=True,
                    column_config={
                        "name": "User",
                        "last_login": "Last Activity",
                        "risk_profile": "Current Profile"
                    })

def show_system_admin():
    st.subheader("System Administration")
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### API Status")
        status = st.selectbox("Yahoo Finance API", ["✅ Operational", "⚠️ Degraded", "❌ Outage"])
        st.metric("Response Time", "142ms", "-8ms from average")

        if st.button("🔄 Manual Data Refresh", type="secondary"):
            st.markdown("""
                <style>
                    .overlay {
                        position: fixed;
                        top: 0; left: 0;
                        width: 100%; height: 100%;
                        background: rgba(255, 255, 255, 0.7);
                        z-index: 9999;
                        display: flex;
                        justify-content: center;
                        align-items: center;
                    }
                </style>
                <div class="overlay">
                    <div style="text-align: center;">
                        <h3>🔄 Refreshing Data...</h3>
                        <p>Please wait, this may take up to a minute</p>
                    </div>
                </div>
            """, unsafe_allow_html=True)

            st.empty()  # Optional, just to help clear layout

            try:
                subprocess.run(["python", "backend/utils.py"], check=True)
                subprocess.run(["python", "backend/preprocess.py"], check=True)
                subprocess.run(["python", "backend/analysis.py"], check=True)
                st.experimental_rerun()
            except subprocess.CalledProcessError as e:
                st.error(f"❌ Data refresh failed: {e}")


    with col2:
        st.markdown("#### Audit Logs")
        st.dataframe(DUMMY_DATA["logs"].head(10),
                    use_container_width=True,
                    column_config={
                        "timestamp": "Time",
                        "action": "Action",
                        "status": "Status",
                        "admin_user": "Admin",
                        "details": "Details"
                    })
        if st.button("View Full Logs"):
            st.session_state.show_logs = True

def show_dashboard():
    st.set_page_config(**ADMIN_CONFIG["page_config"])
    st.title("👨‍💼 Admin Dashboard")
    st.markdown("---")
    tab1, tab2 = st.tabs(["User Management", "System Administration"])

    with tab1:
        show_user_management()

    with tab2:
        show_system_admin()

    if st.button("← Back to Main App", type="secondary"):
        st.session_state.admin_authenticated = False
        go_to_main_app()

def main():
    if st.session_state.get("admin_authenticated", False):
        show_dashboard()
    else:
        show_login()

if __name__ == "__main__":
    main()
