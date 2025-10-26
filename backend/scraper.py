"""
News scraper module for fetching articles from Google News RSS feeds.
Extracts article content using newspaper3k library.
"""

import feedparser
import logging
from typing import List, Dict, Any, Optional
from newspaper import Article
from datetime import datetime
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NewsArticle:
    """Represents a news article with metadata."""

    def __init__(
        self,
        title: str,
        url: str,
        published: Optional[str] = None,
        source: Optional[str] = None,
        summary: Optional[str] = None,
        full_text: Optional[str] = None
    ):
        self.title = title
        self.url = url
        self.published = published
        self.source = source
        self.summary = summary
        self.full_text = full_text

    def to_dict(self) -> Dict[str, Any]:
        """Convert article to dictionary."""
        return {
            "title": self.title,
            "url": self.url,
            "published": self.published,
            "source": self.source,
            "summary": self.summary,
            "full_text": self.full_text
        }


class NewsScraper:
    """Scraper for fetching news from RSS feeds and extracting article content."""

    def __init__(self, rss_feed_url: str, max_articles: int = 100):
        """
        Initialize the news scraper.

        Args:
            rss_feed_url: URL of the RSS feed to scrape
            max_articles: Maximum number of articles to fetch
        """
        self.rss_feed_url = rss_feed_url
        self.max_articles = max_articles

    def fetch_rss_feed(self) -> List[Dict[str, Any]]:
        """
        Fetch articles from RSS feed.

        Returns:
            List of article entries from the feed
        """
        logger.info(f"Fetching RSS feed from: {self.rss_feed_url}")
        try:
            feed = feedparser.parse(self.rss_feed_url)

            if feed.bozo:
                logger.warning(f"Feed parsing warning: {feed.bozo_exception}")

            entries = feed.entries[:self.max_articles]
            logger.info(f"Fetched {len(entries)} articles from RSS feed")
            return entries

        except Exception as e:
            logger.error(f"Error fetching RSS feed: {e}")
            return []

    def extract_article_content(self, url: str) -> Optional[Dict[str, str]]:
        """
        Extract full article content using newspaper3k.

        Args:
            url: URL of the article to extract

        Returns:
            Dictionary with extracted text and metadata, or None if extraction fails
        """
        try:
            article = Article(url)
            article.download()
            article.parse()

            return {
                "text": article.text,
                "title": article.title,
                "authors": article.authors,
                "publish_date": str(article.publish_date) if article.publish_date else None
            }

        except Exception as e:
            logger.debug(f"Could not extract content from {url}: {e}")
            return None

    def scrape_articles(self, extract_full_text: bool = False) -> List[NewsArticle]:
        """
        Scrape articles from the RSS feed.

        Args:
            extract_full_text: Whether to extract full article text (slower)

        Returns:
            List of NewsArticle objects
        """
        entries = self.fetch_rss_feed()
        articles = []

        for idx, entry in enumerate(entries):
            try:
                # Extract basic information from RSS entry
                title = entry.get("title", "Untitled")
                url = entry.get("link", "")
                published = entry.get("published", None)
                source = entry.get("source", {}).get("title", "Unknown")
                summary = entry.get("summary", "")

                # Clean HTML from summary if present
                if summary:
                    # Simple HTML tag removal
                    import re
                    summary = re.sub(r'<[^>]+>', '', summary)

                full_text = None

                # Optionally extract full article text
                if extract_full_text and url:
                    logger.info(f"Extracting content from article {idx + 1}/{len(entries)}")
                    content = self.extract_article_content(url)
                    if content:
                        full_text = content["text"]
                        # Use extracted title if RSS title is missing
                        if not title or title == "Untitled":
                            title = content["title"]

                    # Rate limiting to avoid overwhelming servers
                    time.sleep(0.5)

                article = NewsArticle(
                    title=title,
                    url=url,
                    published=published,
                    source=source,
                    summary=summary,
                    full_text=full_text
                )

                articles.append(article)

            except Exception as e:
                logger.error(f"Error processing entry: {e}")
                continue

        logger.info(f"Successfully scraped {len(articles)} articles")
        return articles

    def scrape_articles_dict(self, extract_full_text: bool = False) -> List[Dict[str, Any]]:
        """
        Scrape articles and return as list of dictionaries.

        Args:
            extract_full_text: Whether to extract full article text (slower)

        Returns:
            List of article dictionaries
        """
        articles = self.scrape_articles(extract_full_text=extract_full_text)
        return [article.to_dict() for article in articles]


def scrape_google_news(
    rss_feed_url: str = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en",
    max_articles: int = 100,
    extract_full_text: bool = False
) -> List[Dict[str, Any]]:
    """
    Convenience function to scrape Google News.

    Args:
        rss_feed_url: Google News RSS feed URL
        max_articles: Maximum number of articles to fetch
        extract_full_text: Whether to extract full article text

    Returns:
        List of article dictionaries
    """
    scraper = NewsScraper(rss_feed_url, max_articles)
    return scraper.scrape_articles_dict(extract_full_text=extract_full_text)
