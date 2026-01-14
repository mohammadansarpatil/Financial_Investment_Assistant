import streamlit as st

def go_to_onboarding():
    st.session_state.show_onboarding = True
    st.session_state.show_admin = False
    st.rerun()

def go_to_main_app():
    st.session_state.show_news = False
    st.session_state.show_onboarding = False
    st.session_state.show_admin = False
    st.rerun()

def go_to_admin():
    st.session_state.show_onboarding = False
    st.session_state.show_admin = True
    st.rerun()

def go_to_news():
    st.session_state.show_news = True
    st.session_state.show_onboarding = False
    st.session_state.show_admin = False
    st.rerun()
