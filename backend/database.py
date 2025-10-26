"""
Database module for storing and retrieving news topics.
Uses JSON file storage for simplicity and portability.
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path


class TopicsDatabase:
    """Simple JSON-based database for storing news topics and summaries."""

    def __init__(self, data_file: str = "data/topics.json"):
        """
        Initialize the database.

        Args:
            data_file: Path to the JSON file for storing topics
        """
        self.data_file = Path(data_file)
        self._ensure_data_directory()

    def _ensure_data_directory(self):
        """Ensure the data directory exists."""
        self.data_file.parent.mkdir(parents=True, exist_ok=True)

        # Create empty file if it doesn't exist
        if not self.data_file.exists():
            self._write_data({
                "last_updated": None,
                "topics": [],
                "metadata": {
                    "total_articles": 0,
                    "num_topics": 0
                }
            })

    def _read_data(self) -> Dict[str, Any]:
        """Read data from JSON file."""
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            # Return empty structure if file is corrupted or missing
            return {
                "last_updated": None,
                "topics": [],
                "metadata": {
                    "total_articles": 0,
                    "num_topics": 0
                }
            }

    def _write_data(self, data: Dict[str, Any]):
        """Write data to JSON file."""
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def save_topics(self, topics: List[Dict[str, Any]], metadata: Optional[Dict[str, Any]] = None):
        """
        Save topics to the database.

        Args:
            topics: List of topic dictionaries containing summary and articles
            metadata: Optional metadata about the scraping/clustering process
        """
        data = {
            "last_updated": datetime.now().isoformat(),
            "topics": topics,
            "metadata": metadata or {
                "total_articles": sum(len(topic.get("articles", [])) for topic in topics),
                "num_topics": len(topics)
            }
        }
        self._write_data(data)

    def get_topics(self) -> Dict[str, Any]:
        """
        Retrieve all topics from the database.

        Returns:
            Dictionary containing topics, last_updated timestamp, and metadata
        """
        return self._read_data()

    def get_last_updated(self) -> Optional[str]:
        """
        Get the timestamp of last update.

        Returns:
            ISO format timestamp string or None if never updated
        """
        data = self._read_data()
        return data.get("last_updated")

    def clear_topics(self):
        """Clear all topics from the database."""
        self._write_data({
            "last_updated": None,
            "topics": [],
            "metadata": {
                "total_articles": 0,
                "num_topics": 0
            }
        })

    def export_topics(self, output_file: str):
        """
        Export topics to a separate JSON file.

        Args:
            output_file: Path to export file
        """
        data = self._read_data()
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)


# Singleton instance
_db_instance = None


def get_database(data_file: str = "data/topics.json") -> TopicsDatabase:
    """
    Get or create database instance.

    Args:
        data_file: Path to the JSON data file

    Returns:
        TopicsDatabase instance
    """
    global _db_instance
    if _db_instance is None:
        _db_instance = TopicsDatabase(data_file)
    return _db_instance
