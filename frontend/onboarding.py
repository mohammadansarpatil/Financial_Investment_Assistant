import sys
import os
from datetime import date
import streamlit as st
from backend.rules_engine import get_investment_recommendation
from frontend.navigation import go_to_main_app, go_to_admin

def show_onboarding():
    st.set_page_config(
        page_title="Investment Profile Setup",
        page_icon="📝",
        layout="centered",
        initial_sidebar_state="collapsed"
    )

    st.title("👋 Welcome to Your Financial Journey")
    st.markdown("""
    <style>
        .required-field:after {
            content: " *";
            color: red;
        }
        .error-message {
            color: #d32f2f;
            font-size: 0.8em;
            margin-top: -15px;
            margin-bottom: 10px;
        }
        .stButton button:disabled {
            background-color: #f0f0f0;
            color: #a0a0a0;
            cursor: not-allowed;
        }
        .admin-btn {
            margin-top: 2rem;
        }
    </style>
    """, unsafe_allow_html=True)

    # Main content area
    with st.form("profile_form"):
        st.subheader("Tell Us About Yourself")
        st.caption("Fields marked with * are required")
        
        st.markdown('<div class="required-field">Full Name</div>', unsafe_allow_html=True)
        name = st.text_input(
            "Full name",
            key="onboarding_name",
            placeholder="John Doe",
            label_visibility="collapsed"
        )
        
        st.markdown('<div class="required-field">Date of Birth</div>', unsafe_allow_html=True)
        dob = st.date_input(
            "Date of Birth",
            min_value=date(1900, 1, 1),
            max_value=date.today(),
            key="onboarding_dob",
            label_visibility="collapsed"
        )
        
        st.markdown('<div class="required-field">Occupation Sector</div>', unsafe_allow_html=True)
        occupation = st.selectbox(
            "Occupation Sector",
            options=["Technology", "Healthcare", "Finance", 
                    "Education", "Retail", "Other"],
            key="onboarding_occupation",
            label_visibility="collapsed"
        )
        
        st.markdown('<div class="required-field">Annual Income and Savings (USD)</div>', unsafe_allow_html=True)
        income = st.number_input(
            "Annual Income",
            min_value=0,
            value=50000,
            step=1000,
            key="onboarding_income",
            label_visibility="collapsed",
            help="Minimum $3,000 required"
        )
        
        submitted = st.form_submit_button("Get Personalized Recommendation")
        
        if submitted:
            form_valid = True
            
            if not name:
                st.markdown('<div class="error-message">Please enter your name</div>', unsafe_allow_html=True)
                form_valid = False
            if income < 3000:
                st.markdown('<div class="error-message">Minimum $3,000 required</div>', unsafe_allow_html=True)
                form_valid = False
            
            if form_valid:
                try:
                    with st.spinner("Analyzing your profile..."):
                        recommendation = get_investment_recommendation(
                            dob.isoformat(), 
                            float(income))
                        
                        MAX_INVESTMENT = 100_000
                        if recommendation["suggested_investment"] > MAX_INVESTMENT:
                            recommendation["suggested_investment"] = MAX_INVESTMENT
                            recommendation["rationale"] += "\n\nNote: Your suggested investment was capped at the maximum allowed limit of $100,000."

                        st.session_state.user_profile = {
                            "name": name,
                            "dob": dob.isoformat(),
                            "occupation": occupation,
                            "income": income,
                            "age": recommendation["age"],
                            "suggested_investment": recommendation["suggested_investment"],
                            "suggested_risk": recommendation["suggested_risk"],
                            "description": recommendation["description"],
                            "rationale": recommendation["rationale"]
                        }
                        go_to_main_app()
                        
                except Exception as e:
                    st.error(f"""
                    **Recommendation Error**  
                    We couldn't process your request due to:  
                    `{str(e)}`  
                    Please try again later.
                    """)

    with st.sidebar:
            st.markdown("""
            <style>
                div[data-testid="stSidebar"] {
                    width: 300px !important;
                }
                .admin-btn button {
                    width: 100% !important;
                    margin: 1rem 0 !important;
                    padding: 0.5rem !important;
                    font-size: 1rem !important;
                }
            </style>
            """, unsafe_allow_html=True)
            
            if st.button("🔒 Admin Login", key="admin_login_btn", 
                        use_container_width=True):
                go_to_admin()

def main():
    show_onboarding()

if __name__ == "__main__":
    if 'show_onboarding' not in st.session_state:
        st.session_state.show_onboarding = True
    
    if st.session_state.show_onboarding:
        main()
    else:
        from frontend.app import main as app_main
        app_main()
