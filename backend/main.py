"""
FastAPI backend for Global News Topic Tracker.
Provides REST API endpoints for scraping, clustering, and retrieving topics.
"""

import logging
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime
import os
from dotenv import load_dotenv

from backend.scraper import scrape_google_news
from backend.clustering import cluster_news_articles
from backend.summarizer import summarize_news_topics
from backend.database import get_database
from backend.utils import get_env_var

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Global News Topic Tracker API",
    description="API for scraping, clustering, and summarizing global news topics",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Get database instance
db = get_database(get_env_var("DATA_FILE", "data/topics.json"))


# Pydantic models for API responses
class TopicResponse(BaseModel):
    topic_id: int
    label: str
    keywords: List[str]
    num_articles: int
    summary: Optional[str]
    articles: List[Dict[str, Any]]


class TopicsListResponse(BaseModel):
    last_updated: Optional[str]
    num_topics: int
    total_articles: int
    topics: List[TopicResponse]


class RefreshResponse(BaseModel):
    status: str
    message: str
    num_articles: int
    num_topics: int
    timestamp: str


class HealthResponse(BaseModel):
    status: str
    backend: str
    database: str
    ollama_available: bool
    last_updated: Optional[str]


# Global flag to track if refresh is in progress
refresh_in_progress = False

# Cache settings
CACHE_DURATION_MINUTES = 10  # Cache results for 10 minutes
last_refresh_time = None
cached_result = None


def run_scraping_pipeline() -> Dict[str, Any]:
    """
    Run the complete scraping, clustering, and summarization pipeline.

    Returns:
        Dictionary with results
    """
    try:
        # Configuration from environment
        rss_feed_url = get_env_var("RSS_FEED_URL", "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en")
        max_articles = get_env_var("MAX_ARTICLES", 100)
        num_topics = get_env_var("NUM_TOPICS", 8)
        ollama_url = get_env_var("OLLAMA_BASE_URL", "http://localhost:11434")
        ollama_model = get_env_var("OLLAMA_MODEL", "mistral")
        use_fallback = get_env_var("USE_HUGGINGFACE_FALLBACK", True)

        # Step 1: Scrape articles
        logger.info("Step 1: Scraping articles from RSS feed")
        articles = scrape_google_news(
            rss_feed_url=rss_feed_url,
            max_articles=max_articles,
            extract_full_text=False  # Set to True for better quality but slower
        )

        if not articles:
            raise ValueError("No articles scraped from RSS feed")

        logger.info(f"Scraped {len(articles)} articles")

        # Step 2: Cluster articles into topics
        logger.info("Step 2: Clustering articles into topics")
        topics = cluster_news_articles(
            articles=articles,
            num_topics=num_topics,
            model_name=get_env_var("SENTENCE_TRANSFORMER_MODEL", "all-MiniLM-L6-v2")
        )

        if not topics:
            raise ValueError("No topics generated from clustering")

        logger.info(f"Created {len(topics)} topics")

        # Step 3: Summarize topics
        logger.info("Step 3: Summarizing topics with LLM")
        topics = summarize_news_topics(
            topics=topics,
            ollama_base_url=ollama_url,
            ollama_model=ollama_model,
            use_fallback=use_fallback
        )

        logger.info("Summarization complete")

        # Step 4: Save to database
        metadata = {
            "total_articles": len(articles),
            "num_topics": len(topics),
            "rss_feed_url": rss_feed_url,
            "model_used": ollama_model
        }

        db.save_topics(topics, metadata)
        logger.info("Topics saved to database")

        return {
            "success": True,
            "num_articles": len(articles),
            "num_topics": len(topics),
            "topics": topics
        }

    except Exception as e:
        logger.error(f"Error in scraping pipeline: {e}")
        raise


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Global News Topic Tracker API",
        "version": "1.0.0",
        "endpoints": {
            "GET /topics": "Get all current topics",
            "POST /refresh": "Refresh news data",
            "GET /health": "Check system health"
        }
    }


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check():
    """Check system health and status."""
    from backend.summarizer import TopicSummarizer

    # Check Ollama availability
    summarizer = TopicSummarizer(
        ollama_base_url=get_env_var("OLLAMA_BASE_URL", "http://localhost:11434"),
        ollama_model=get_env_var("OLLAMA_MODEL", "mistral")
    )

    return HealthResponse(
        status="healthy",
        backend="running",
        database="connected",
        ollama_available=summarizer.ollama_available,
        last_updated=db.get_last_updated()
    )


@app.get("/topics", response_model=TopicsListResponse, tags=["Topics"])
async def get_topics():
    """
    Get all current topics from the database.

    Returns:
        List of topics with summaries and articles
    """
    try:
        data = db.get_topics()

        topics = data.get("topics", [])
        metadata = data.get("metadata", {})

        return TopicsListResponse(
            last_updated=data.get("last_updated"),
            num_topics=len(topics),
            total_articles=metadata.get("total_articles", 0),
            topics=[TopicResponse(**topic) for topic in topics]
        )

    except Exception as e:
        logger.error(f"Error retrieving topics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/refresh", response_model=RefreshResponse, tags=["Topics"])
async def refresh_topics(background_tasks: BackgroundTasks):
    """
    Trigger a refresh of news data.
    Runs scraping, clustering, and summarization pipeline.
    Uses caching to avoid re-processing within 10 minutes.

    Returns:
        Status of the refresh operation
    """
    global refresh_in_progress, last_refresh_time, cached_result

    if refresh_in_progress:
        raise HTTPException(
            status_code=409,
            detail="Refresh already in progress. Please wait."
        )

    # Check cache validity
    if last_refresh_time and cached_result:
        time_since_refresh = (datetime.now() - last_refresh_time).total_seconds() / 60
        if time_since_refresh < CACHE_DURATION_MINUTES:
            logger.info(f"Returning cached result (age: {time_since_refresh:.1f} minutes)")
            return RefreshResponse(
                status="success",
                message=f"Using cached data (refreshed {time_since_refresh:.1f} minutes ago)",
                num_articles=cached_result["num_articles"],
                num_topics=cached_result["num_topics"],
                timestamp=last_refresh_time.isoformat()
            )

    try:
        refresh_in_progress = True

        # Run the pipeline
        result = run_scraping_pipeline()

        # Update cache
        last_refresh_time = datetime.now()
        cached_result = result

        refresh_in_progress = False

        return RefreshResponse(
            status="success",
            message="News data refreshed successfully",
            num_articles=result["num_articles"],
            num_topics=result["num_topics"],
            timestamp=last_refresh_time.isoformat()
        )

    except Exception as e:
        refresh_in_progress = False
        logger.error(f"Error refreshing topics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/topics/{topic_id}", response_model=TopicResponse, tags=["Topics"])
async def get_topic_by_id(topic_id: int):
    """
    Get a specific topic by ID.

    Args:
        topic_id: ID of the topic to retrieve

    Returns:
        Topic with articles and summary
    """
    try:
        data = db.get_topics()
        topics = data.get("topics", [])

        # Find topic by ID
        topic = next((t for t in topics if t["topic_id"] == topic_id), None)

        if not topic:
            raise HTTPException(status_code=404, detail=f"Topic {topic_id} not found")

        return TopicResponse(**topic)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving topic {topic_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/topics", tags=["Topics"])
async def clear_topics():
    """Clear all topics from the database."""
    try:
        db.clear_topics()
        return {"status": "success", "message": "All topics cleared"}
    except Exception as e:
        logger.error(f"Error clearing topics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    host = get_env_var("BACKEND_HOST", "0.0.0.0")
    port = get_env_var("BACKEND_PORT", 8000)

    logger.info(f"Starting FastAPI server on {host}:{port}")
    uvicorn.run(app, host=host, port=port)
