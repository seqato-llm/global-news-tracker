"""
Streamlit dashboard for Global News Topic Tracker.
Displays trending topics, summaries, and article links.
"""

import streamlit as st
import requests
from typing import Dict, Any, List, Optional
from datetime import datetime
import time
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


def get_backend_url() -> str:
    """Get backend URL from environment or default."""
    return BACKEND_URL


def format_timestamp(iso_timestamp: Optional[str]) -> str:
    """Format ISO timestamp to human-readable format."""
    if not iso_timestamp:
        return "Never"

    try:
        dt = datetime.fromisoformat(iso_timestamp.replace('Z', '+00:00'))
        return dt.strftime("%B %d, %Y at %I:%M %p")
    except:
        return iso_timestamp


def get_relative_time(iso_timestamp: Optional[str]) -> str:
    """Get relative time description."""
    if not iso_timestamp:
        return "Never"

    try:
        from datetime import timezone
        dt = datetime.fromisoformat(iso_timestamp.replace('Z', '+00:00'))
        now = datetime.now(dt.tzinfo or None)

        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
            now = datetime.now(timezone.utc)

        diff = now - dt
        seconds = diff.total_seconds()

        if seconds < 60:
            return "just now"
        elif seconds < 3600:
            minutes = int(seconds / 60)
            return f"{minutes} min ago"
        elif seconds < 86400:
            hours = int(seconds / 3600)
            return f"{hours} hour{'s' if hours != 1 else ''} ago"
        else:
            days = int(seconds / 86400)
            return f"{days} day{'s' if days != 1 else ''} ago"
    except:
        return "Unknown"


def check_backend_health() -> Dict[str, Any]:
    """Check if backend is healthy."""
    try:
        response = requests.get(f"{get_backend_url()}/health", timeout=5)
        if response.status_code == 200:
            return response.json()
        return {"status": "error", "ollama_available": False}
    except:
        return {"status": "offline", "ollama_available": False}


def fetch_topics() -> Optional[Dict[str, Any]]:
    """Fetch topics from backend API."""
    try:
        response = requests.get(f"{get_backend_url()}/topics", timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        st.error(f"Error fetching topics: {e}")
        return None


def refresh_topics() -> bool:
    """Trigger topic refresh on backend."""
    try:
        with st.spinner("Refreshing news data... This should take 1-2 minutes with optimizations."):
            # Increased timeout for safety (parallel processing makes it much faster)
            response = requests.post(f"{get_backend_url()}/refresh", timeout=600)
            if response.status_code == 200:
                return True
            else:
                st.error(f"Refresh failed: {response.text}")
                return False
    except Exception as e:
        st.error(f"Error refreshing topics: {e}")
        return False


def render_topic_card(topic: Dict[str, Any]):
    """Render a topic card with summary and articles."""
    topic_id = topic.get("topic_id", 0)
    label = topic.get("label", "Unknown Topic")
    keywords = topic.get("keywords", [])
    num_articles = topic.get("num_articles", 0)
    summary = topic.get("summary", "No summary available")
    articles = topic.get("articles", [])

    # Create expander for each topic
    with st.expander(f"📰 **{label}** ({num_articles} articles)", expanded=False):
        # Keywords
        if keywords:
            keyword_badges = " • ".join([f"`{kw}`" for kw in keywords[:5]])
            st.markdown(f"**Keywords:** {keyword_badges}")

        # Summary
        st.markdown("### Summary")
        st.write(summary)

        # Articles list
        st.markdown("### Articles")

        for i, article in enumerate(articles[:10], 1):  # Show max 10 articles
            title = article.get("title", "Untitled")
            url = article.get("url", "#")
            source = article.get("source", "Unknown")
            published = article.get("published", "")

            # Format article entry
            if url and url != "#":
                st.markdown(f"{i}. [{title}]({url})")
            else:
                st.markdown(f"{i}. {title}")

            # Show metadata
            meta_parts = []
            if source and source != "Unknown":
                meta_parts.append(f"Source: {source}")
            if published:
                meta_parts.append(f"Published: {published[:10]}")

            if meta_parts:
                st.caption(" | ".join(meta_parts))

            st.divider()


def main():
    """Main Streamlit application."""
    # Page configuration
    st.set_page_config(
        page_title="Global News Topic Tracker",
        page_icon="🌍",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Title and description
    st.title("🌍 Global News Topic Tracker")
    st.markdown("""
    **Discover trending news topics** powered by AI clustering and summarization.
    News articles are automatically grouped by topic and summarized using local LLMs.
    """)

    # Sidebar
    with st.sidebar:
        st.header("⚙️ System Status")

        # Check backend health
        health = check_backend_health()

        if health["status"] == "offline":
            st.error("❌ Backend Offline")
            st.warning("Please start the FastAPI backend server.")
            st.code("python -m uvicorn backend.main:app --reload")
            return
        elif health["status"] == "healthy":
            st.success("✅ Backend Online")
        else:
            st.warning("⚠️ Backend Status Unknown")

        # Ollama status
        if health.get("ollama_available"):
            st.success("✅ Ollama Available")
        else:
            st.warning("⚠️ Ollama Offline (using fallback)")

        # Last updated
        last_updated = health.get("last_updated")
        if last_updated:
            st.info(f"**Last Updated:** {get_relative_time(last_updated)}")
        else:
            st.info("**Last Updated:** Never")

        st.divider()

        # Refresh button
        st.header("🔄 Actions")

        if st.button("🔄 Refresh News", use_container_width=True, type="primary"):
            if refresh_topics():
                st.success("✅ News refreshed successfully!")
                st.rerun()
            else:
                st.error("❌ Refresh failed")

        st.markdown("""
        **Note:** Refreshing takes 1-2 minutes with parallel processing optimizations.
        """)

        st.divider()

        # About section
        st.header("ℹ️ About")
        st.markdown("""
        This dashboard displays trending news topics from Google News, clustered using machine learning and summarized with local LLMs.

        **Tech Stack:**
        - FastAPI backend
        - Streamlit frontend
        - Sentence Transformers
        - Ollama (Mistral)
        - scikit-learn (KMeans)
        """)

    # Main content area
    data = fetch_topics()

    if not data:
        st.warning("⚠️ No topics available. Click 'Refresh News' to fetch latest articles.")
        return

    topics = data.get("topics", [])
    num_topics = data.get("num_topics", 0)
    total_articles = data.get("total_articles", 0)
    last_updated = data.get("last_updated")

    # Metrics
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("📊 Topics", num_topics)

    with col2:
        st.metric("📰 Articles", total_articles)

    with col3:
        if last_updated:
            st.metric("🕒 Last Updated", get_relative_time(last_updated))
        else:
            st.metric("🕒 Last Updated", "Never")

    st.divider()

    # Display topics
    if topics:
        st.header("🔥 Trending Topics")

        # Sort options
        sort_option = st.selectbox(
            "Sort by:",
            ["Number of Articles (Most)", "Number of Articles (Least)", "Topic ID"]
        )

        # Sort topics
        if sort_option == "Number of Articles (Most)":
            topics = sorted(topics, key=lambda x: x.get("num_articles", 0), reverse=True)
        elif sort_option == "Number of Articles (Least)":
            topics = sorted(topics, key=lambda x: x.get("num_articles", 0))
        else:
            topics = sorted(topics, key=lambda x: x.get("topic_id", 0))

        # Render topic cards
        for topic in topics:
            render_topic_card(topic)

    else:
        st.info("No topics to display. Click 'Refresh News' to fetch the latest articles.")

    # Footer
    st.divider()
    st.caption("Global News Topic Tracker | Powered by Ollama, Sentence Transformers, and FastAPI")


if __name__ == "__main__":
    main()
