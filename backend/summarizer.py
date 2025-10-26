"""
Topic summarization module using local LLMs.
Primary: Ollama (Mistral)
Fallback: HuggingFace Transformers (distilbart-cnn)
"""

import logging
import requests
from typing import List, Dict, Any, Optional
from transformers import pipeline
from concurrent.futures import ThreadPoolExecutor, as_completed
import warnings

warnings.filterwarnings("ignore")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TopicSummarizer:
    """Summarizes news topics using local LLMs."""

    def __init__(
        self,
        ollama_base_url: str = "http://localhost:11434",
        ollama_model: str = "mistral",
        use_fallback: bool = True,
        huggingface_model: str = "sshleifer/distilbart-cnn-12-6"
    ):
        """
        Initialize the topic summarizer.

        Args:
            ollama_base_url: Base URL for Ollama API
            ollama_model: Ollama model name (e.g., mistral, phi3)
            use_fallback: Whether to use HuggingFace as fallback
            huggingface_model: HuggingFace model name for fallback
        """
        self.ollama_base_url = ollama_base_url
        self.ollama_model = ollama_model
        self.use_fallback = use_fallback
        self.huggingface_model = huggingface_model

        self.ollama_available = self._check_ollama_availability()
        self.hf_pipeline = None

        if not self.ollama_available:
            logger.warning("Ollama not available")
            if self.use_fallback:
                self._initialize_huggingface()

    def _check_ollama_availability(self) -> bool:
        """
        Check if Ollama is running and accessible.

        Returns:
            True if Ollama is available, False otherwise
        """
        try:
            response = requests.get(f"{self.ollama_base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                logger.info("Ollama is available")
                return True
        except Exception as e:
            logger.debug(f"Ollama not available: {e}")

        return False

    def _initialize_huggingface(self):
        """Initialize HuggingFace summarization pipeline."""
        try:
            logger.info(f"Loading HuggingFace model: {self.huggingface_model}")
            self.hf_pipeline = pipeline(
                "summarization",
                model=self.huggingface_model,
                device=-1  # CPU
            )
            logger.info("HuggingFace model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load HuggingFace model: {e}")
            self.hf_pipeline = None

    def _create_summary_prompt(self, topic: Dict[str, Any]) -> str:
        """
        Create a prompt for summarizing a topic.

        Args:
            topic: Topic dictionary with articles

        Returns:
            Prompt string
        """
        articles = topic.get("articles", [])
        topic_label = topic.get("label", "News Topic")

        # Prepare article titles and summaries
        article_texts = []
        for i, article in enumerate(articles[:10], 1):  # Limit to top 10 articles
            title = article.get("title", "Untitled")
            summary = article.get("summary", "")
            if summary:
                article_texts.append(f"{i}. {title}: {summary[:200]}")
            else:
                article_texts.append(f"{i}. {title}")

        articles_text = "\n".join(article_texts)

        prompt = f"""Summarize the following group of related news articles about "{topic_label}" into a concise paragraph (2-4 sentences). Focus on the key events, developments, and common themes:

{articles_text}

Summary:"""

        return prompt

    def _summarize_with_ollama(self, prompt: str) -> Optional[str]:
        """
        Generate summary using Ollama API.

        Args:
            prompt: Prompt for summarization

        Returns:
            Generated summary or None if failed
        """
        try:
            url = f"{self.ollama_base_url}/api/generate"
            payload = {
                "model": self.ollama_model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "num_predict": 100,
                    "num_ctx": 2048
                }
            }

            response = requests.post(url, json=payload, timeout=180)

            if response.status_code == 200:
                result = response.json()
                summary = result.get("response", "").strip()
                return summary if summary else None
            else:
                logger.error(f"Ollama API error: {response.status_code}")
                return None

        except Exception as e:
            logger.error(f"Error calling Ollama API: {e}")
            return None

    def _summarize_with_huggingface(self, text: str) -> Optional[str]:
        """
        Generate summary using HuggingFace transformers.

        Args:
            text: Text to summarize

        Returns:
            Generated summary or None if failed
        """
        if not self.hf_pipeline:
            return None

        try:
            # Truncate text if too long
            max_input_length = 1024
            if len(text) > max_input_length:
                text = text[:max_input_length]

            result = self.hf_pipeline(
                text,
                max_length=150,
                min_length=50,
                do_sample=False
            )

            summary = result[0]["summary_text"]
            return summary

        except Exception as e:
            logger.error(f"Error with HuggingFace summarization: {e}")
            return None

    def _create_fallback_summary(self, topic: Dict[str, Any]) -> str:
        """
        Create a simple fallback summary without LLM.

        Args:
            topic: Topic dictionary

        Returns:
            Simple summary string
        """
        num_articles = topic.get("num_articles", 0)
        keywords = topic.get("keywords", [])
        label = topic.get("label", "News Topic")

        keyword_text = ", ".join(keywords[:5]) if keywords else "various topics"

        summary = f"This topic contains {num_articles} article{'s' if num_articles != 1 else ''} about {label.lower()}, focusing on {keyword_text}."

        return summary

    def summarize_topic(self, topic: Dict[str, Any]) -> str:
        """
        Summarize a single topic using available LLM.

        Args:
            topic: Topic dictionary with articles

        Returns:
            Summary string
        """
        logger.info(f"Summarizing topic: {topic.get('label', 'Unknown')}")

        # Try Ollama first
        if self.ollama_available:
            prompt = self._create_summary_prompt(topic)
            summary = self._summarize_with_ollama(prompt)

            if summary:
                logger.info("Summary generated using Ollama")
                return summary

        # Fallback to HuggingFace
        if self.use_fallback and self.hf_pipeline:
            logger.info("Using HuggingFace fallback")

            # Combine article texts for HF summarization
            articles = topic.get("articles", [])
            combined_text = ". ".join([
                article.get("title", "") for article in articles[:10]
            ])

            summary = self._summarize_with_huggingface(combined_text)

            if summary:
                logger.info("Summary generated using HuggingFace")
                return summary

        # Final fallback: simple summary
        logger.warning("Using fallback summary (no LLM available)")
        return self._create_fallback_summary(topic)

    def summarize_topics(self, topics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Summarize all topics in parallel for faster processing.

        Args:
            topics: List of topic dictionaries

        Returns:
            Topics with summaries added
        """
        # Use parallel processing for faster summarization
        max_workers = min(4, len(topics))  # Limit to 4 concurrent requests

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all summarization tasks
            future_to_topic = {
                executor.submit(self.summarize_topic, topic): topic
                for topic in topics
            }

            # Collect results as they complete
            for future in as_completed(future_to_topic):
                topic = future_to_topic[future]
                try:
                    summary = future.result()
                    topic["summary"] = summary
                except Exception as e:
                    logger.error(f"Error summarizing topic {topic.get('label', 'Unknown')}: {e}")
                    topic["summary"] = self._create_fallback_summary(topic)

        logger.info(f"Summarized {len(topics)} topics in parallel")
        return topics


def summarize_news_topics(
    topics: List[Dict[str, Any]],
    ollama_base_url: str = "http://localhost:11434",
    ollama_model: str = "mistral",
    use_fallback: bool = True
) -> List[Dict[str, Any]]:
    """
    Convenience function to summarize news topics.

    Args:
        topics: List of topic dictionaries
        ollama_base_url: Ollama API base URL
        ollama_model: Ollama model name
        use_fallback: Whether to use HuggingFace fallback

    Returns:
        Topics with summaries
    """
    summarizer = TopicSummarizer(
        ollama_base_url=ollama_base_url,
        ollama_model=ollama_model,
        use_fallback=use_fallback
    )
    return summarizer.summarize_topics(topics)
