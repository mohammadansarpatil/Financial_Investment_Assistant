import streamlit as st

if __name__ == "__main__":
    states = {
        'show_onboarding': True,
        'show_admin': False,
        'show_news': False
    }
    
    for key, default in states.items():
        if key not in st.session_state:
            st.session_state[key] = default
    
    try:
        if st.session_state.show_admin:
            from frontend.admin import main as admin_main
            admin_main()
        elif st.session_state.show_news:
            from frontend.news import main as news_main
            news_main()
        elif st.session_state.show_onboarding:
            from frontend.onboarding import main as onboarding_main
            onboarding_main()
        else:
            from frontend.app import main as app_main
            app_main()
    except Exception as e:
        st.error(f"Application error: {str(e)}")
        st.session_state.show_onboarding = True
        st.rerun()