"""
Topic clustering module using Sentence Transformers and KMeans.
Groups news articles into semantic topics based on their content.
"""

import logging
from typing import List, Dict, Any, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from backend.utils import clean_text, extract_keywords, create_topic_label

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TopicClusterer:
    """Clusters news articles into semantic topics using embeddings and KMeans."""

    def __init__(
        self,
        model_name: str = "all-MiniLM-L6-v2",
        num_topics: int = 8,
        random_state: int = 42
    ):
        """
        Initialize the topic clusterer.

        Args:
            model_name: Name of the SentenceTransformer model
            num_topics: Number of topics/clusters to create
            random_state: Random seed for reproducibility
        """
        self.model_name = model_name
        self.num_topics = num_topics
        self.random_state = random_state

        logger.info(f"Loading SentenceTransformer model: {model_name}")
        self.model = SentenceTransformer(model_name)
        logger.info("Model loaded successfully")

    def _prepare_text_for_embedding(self, article: Dict[str, Any]) -> str:
        """
        Prepare article text for embedding generation.

        Args:
            article: Article dictionary

        Returns:
            Combined text for embedding
        """
        # Combine title and summary (or full text if available)
        title = clean_text(article.get("title", ""))
        summary = clean_text(article.get("summary", ""))
        full_text = article.get("full_text", "")

        # Use full text if available (but truncate to avoid too long texts)
        if full_text and len(full_text) > 100:
            text = f"{title}. {full_text[:500]}"
        elif summary:
            text = f"{title}. {summary}"
        else:
            text = title

        return text

    def generate_embeddings(self, articles: List[Dict[str, Any]]) -> np.ndarray:
        """
        Generate embeddings for all articles.

        Args:
            articles: List of article dictionaries

        Returns:
            Numpy array of embeddings
        """
        logger.info(f"Generating embeddings for {len(articles)} articles")

        # Prepare texts
        texts = [self._prepare_text_for_embedding(article) for article in articles]

        # Generate embeddings
        embeddings = self.model.encode(
            texts,
            show_progress_bar=True,
            batch_size=32
        )

        logger.info(f"Generated embeddings with shape: {embeddings.shape}")
        return embeddings

    def cluster_articles(
        self,
        articles: List[Dict[str, Any]],
        embeddings: np.ndarray = None
    ) -> Tuple[np.ndarray, KMeans]:
        """
        Cluster articles using KMeans.

        Args:
            articles: List of article dictionaries
            embeddings: Pre-computed embeddings (optional)

        Returns:
            Tuple of (cluster labels, KMeans model)
        """
        # Generate embeddings if not provided
        if embeddings is None:
            embeddings = self.generate_embeddings(articles)

        # Adjust number of topics if we have fewer articles
        num_clusters = min(self.num_topics, len(articles))

        if num_clusters < 2:
            logger.warning("Too few articles to cluster, returning single cluster")
            return np.zeros(len(articles), dtype=int), None

        logger.info(f"Clustering into {num_clusters} topics")

        # Perform KMeans clustering
        kmeans = KMeans(
            n_clusters=num_clusters,
            random_state=self.random_state,
            n_init=10
        )
        labels = kmeans.fit_predict(embeddings)

        # Calculate silhouette score for cluster quality
        if len(set(labels)) > 1:
            score = silhouette_score(embeddings, labels)
            logger.info(f"Clustering silhouette score: {score:.3f}")

        return labels, kmeans

    def group_articles_by_topic(
        self,
        articles: List[Dict[str, Any]],
        labels: np.ndarray
    ) -> List[Dict[str, Any]]:
        """
        Group articles into topics based on cluster labels.

        Args:
            articles: List of article dictionaries
            labels: Cluster labels for each article

        Returns:
            List of topic dictionaries
        """
        topics = []
        unique_labels = sorted(set(labels))

        for cluster_id in unique_labels:
            # Get articles in this cluster
            cluster_articles = [
                article for i, article in enumerate(articles)
                if labels[i] == cluster_id
            ]

            # Extract keywords from all articles in cluster
            all_text = " ".join([
                f"{article.get('title', '')} {article.get('summary', '')}"
                for article in cluster_articles
            ])
            keywords = extract_keywords(all_text, top_n=5)

            # Create topic label
            topic_label = create_topic_label(cluster_id, keywords)

            # Sort articles by published date if available
            cluster_articles.sort(
                key=lambda x: x.get('published', ''),
                reverse=True
            )

            topic = {
                "topic_id": int(cluster_id),
                "label": topic_label,
                "keywords": keywords,
                "num_articles": len(cluster_articles),
                "articles": cluster_articles,
                "summary": None  # Will be filled by summarizer
            }

            topics.append(topic)

        # Sort topics by number of articles (descending)
        topics.sort(key=lambda x: x['num_articles'], reverse=True)

        logger.info(f"Created {len(topics)} topics")
        return topics

    def cluster_and_group(
        self,
        articles: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Complete pipeline: generate embeddings, cluster, and group articles.

        Args:
            articles: List of article dictionaries

        Returns:
            List of topic dictionaries with grouped articles
        """
        if not articles:
            logger.warning("No articles to cluster")
            return []

        # Generate embeddings
        embeddings = self.generate_embeddings(articles)

        # Cluster articles
        labels, kmeans_model = self.cluster_articles(articles, embeddings)

        # Group into topics
        topics = self.group_articles_by_topic(articles, labels)

        return topics


def cluster_news_articles(
    articles: List[Dict[str, Any]],
    num_topics: int = 8,
    model_name: str = "all-MiniLM-L6-v2"
) -> List[Dict[str, Any]]:
    """
    Convenience function to cluster news articles into topics.

    Args:
        articles: List of article dictionaries
        num_topics: Number of topics to create
        model_name: SentenceTransformer model name

    Returns:
        List of topic dictionaries
    """
    clusterer = TopicClusterer(
        model_name=model_name,
        num_topics=num_topics
    )
    return clusterer.cluster_and_group(articles)
