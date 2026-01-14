import streamlit as st
import requests
from datetime import datetime
from frontend.navigation import go_to_main_app
import os

# Your NewsAPI key
NEWS_API_KEY = "00f199c6626749f2a346d1fef6cfcc02"

# Use local dummy image from data folder
DUMMY_IMAGE_PATH = os.path.abspath("data/news_placeholder.jpeg")

def fetch_financial_news():
    """Fetch financial news headlines with fallback."""
    try:
        url = (
            f"https://newsapi.org/v2/top-headlines?"
            f"category=business&language=en&pageSize=10&apiKey={NEWS_API_KEY}"
        )
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json().get("articles", [])
    except requests.exceptions.RequestException as e:
        st.error(f"Failed to fetch news: {str(e)}")
        return []

def show_news_page():
    st.set_page_config(page_title="Finance News", page_icon="📰", layout="wide")

    st.markdown("""
    <style>
        .news-header {
            font-size: 2rem !important;
            font-weight: 700 !important;
            margin-bottom: 0.25rem;
            color: #2c3e50;
        }
        .news-subheader {
            color: #7f8c8d;
            font-size: 1rem;
            margin-bottom: 2rem;
        }
        .news-card {
            background-color: #ffffff;
            border-radius: 10px;
            padding: 1.2rem;
            margin-bottom: 1.8rem;
            box-shadow: 0 2px 8px rgba(0,0,0,0.05);
            border-left: 4px solid #4CAF50;
        }
        .news-title {
            font-size: 1.15rem;
            font-weight: 600;
            color: #2c3e50;
            margin-bottom: 0.4rem;
        }
        .news-source {
            font-size: 0.85rem;
            color: #888;
            margin-bottom: 0.7rem;
        }
        .news-description {
            font-size: 0.95rem;
            color: #333;
            line-height: 1.5;
        }
        .news-image {
            border-radius: 6px;
            width: 328px;
            height: 246px;
            object-fit: cover;
            display: block;
            margin-bottom: 0.75rem;
        }
        .back-btn {
            margin-top: 2rem;
        }
        .empty-state {
            text-align: center;
            padding: 3rem;
            color: #7f8c8d;
        }
    </style>
    """, unsafe_allow_html=True)


    st.markdown("<div class='news-header'>📰 Latest Financial News</div>", unsafe_allow_html=True)
    st.markdown("<div class='news-subheader'>Stay informed with up-to-date market insights and headlines</div>", unsafe_allow_html=True)

    with st.spinner("Loading financial headlines..."):
        news_list = fetch_financial_news()

    if not news_list:
        st.markdown("""
        <div class='empty-state'>
            <h3>No news available</h3>
            <p>Unable to retrieve news at this time. Please try again later.</p>
        </div>
        """, unsafe_allow_html=True)
        return

    for article in news_list:
        image_url = article.get("urlToImage")
        image_to_use = image_url if image_url else DUMMY_IMAGE_PATH

        title = article.get("title", "Untitled")
        url = article.get("url", "#")
        description = article.get("description", "")
        source = article.get("source", {}).get("name", "Unknown Source")
        published_at = article.get("publishedAt", "")
        date_str = datetime.strptime(published_at[:10], "%Y-%m-%d").strftime("%b %d, %Y") if published_at else "N/A"

        with st.container():
            col1, col2 = st.columns([1, 3])

            with col1:
                    if image_url:
                        st.image(image_to_use, use_container_width=True)
                    else:
                        st.image(image_to_use, width=328.50)

            with col2:
                st.markdown(f"<a class='news-title' href='{url}' target='_blank'>{title}</a>", unsafe_allow_html=True)
                st.markdown(f"<div class='news-source'>{source} • {date_str}</div>", unsafe_allow_html=True)
                if description:
                    st.markdown(f"<div class='news-description'>{description}</div>", unsafe_allow_html=True)
                st.markdown("</div>", unsafe_allow_html=True)

    # Back navigation
    st.markdown("<div class='back-btn'>", unsafe_allow_html=True)
    if st.button("← Back to Dashboard", use_container_width=True):
        st.session_state.show_news = False
        st.session_state.show_onboarding = False
        st.session_state.show_admin = False
        go_to_main_app()
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)

def main():
    show_news_page()
