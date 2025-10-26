# 🌍 Global News Topic Tracker

An intelligent news aggregation system that automatically scrapes trending news articles, clusters them into topics using machine learning, and generates AI-powered summaries. Built with FastAPI, Streamlit, and local LLMs for complete privacy and zero API costs.

## ✨ Features

- **📰 Automated News Scraping** - Fetches latest headlines from Google News RSS feeds
- **🧠 AI-Powered Clustering** - Groups related articles using Sentence Transformers and K-Means
- **📝 Smart Summarization** - Generates topic summaries using Ollama (Mistral) with HuggingFace fallback
- **🚀 Parallel Processing** - Fast concurrent summarization of multiple topics
- **💾 Result Caching** - 10-minute cache to avoid redundant processing
- **🖥️ Interactive Dashboard** - Beautiful Streamlit UI for exploring topics
- **🔄 One-Click Refresh** - Manually trigger news updates
- **🌐 REST API** - Full FastAPI backend with OpenAPI documentation

## 🎯 Prerequisites

Before running the project, ensure you have:

1. **Python 3.12+** installed
2. **Ollama** installed and running with Mistral model
   ```bash
   # Install Ollama (if not already installed)
   curl -fsSL https://ollama.com/install.sh | sh

   # Pull Mistral model
   ollama pull mistral
   ```

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd "Global News Topic Tracker"
```

### 2. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Linux/Mac
```

### 3. Install Dependencies

```bash
# Install backend dependencies
pip install -r backend/requirements.txt

# Install frontend dependencies
pip install -r frontend/requirements.txt
```

### 4. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env if needed (defaults work out of the box)
```

### 5. Run the Application

**Option A: Using Bash Scripts (Recommended)**

```bash
# Terminal 1 - Start Backend
./run_backend.sh

# Terminal 2 - Start Frontend
./run_frontend.sh
```

**Option B: Manual Commands**

```bash
# Terminal 1 - Start Backend
source venv/bin/activate
python3 -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

# Terminal 2 - Start Frontend
source venv/bin/activate
streamlit run frontend/app.py --server.port 8501
```

### 6. Access the Application

- **Frontend Dashboard**: http://localhost:8501
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## ⚙️ Configuration

Edit `.env` file to customize:

```env
# Number of topics to extract (default: 4, optimized for speed)
NUM_TOPICS=4

# Maximum articles to scrape (default: 30, optimized for speed)
MAX_ARTICLES=30

# Ollama settings
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=mistral

# Fallback to HuggingFace if Ollama is unavailable
USE_HUGGINGFACE_FALLBACK=true

# Sentence Transformer model for embeddings
SENTENCE_TRANSFORMER_MODEL=all-MiniLM-L6-v2
```

## 📁 Project Structure

```
Global News Topic Tracker/
├── backend/                   # FastAPI backend
│   ├── main.py               # API endpoints & orchestration
│   ├── scraper.py            # News scraping from RSS feeds
│   ├── clustering.py         # ML-based topic clustering
│   ├── summarizer.py         # LLM-based summarization
│   ├── database.py           # JSON data storage
│   ├── utils.py              # Helper functions
│   └── requirements.txt      # Backend dependencies
│
├── frontend/                  # Streamlit dashboard
│   ├── app.py                # Dashboard UI
│   └── requirements.txt      # Frontend dependencies
│
├── data/                      # Data storage (auto-created)
│   └── topics.json           # Cached topics and articles
│
├── run_backend.sh            # Backend startup script
├── run_frontend.sh           # Frontend startup script
├── .env.example              # Environment template
├── .gitignore               # Git ignore rules
└── README.md                # This file
```

## 🛠️ Technology Stack

### **Backend**
- **FastAPI** - Modern web framework for building APIs
- **Uvicorn** - ASGI server for FastAPI
- **feedparser** - RSS feed parsing
- **newspaper3k** - Article content extraction
- **Sentence Transformers** - Text embeddings (all-MiniLM-L6-v2)
- **scikit-learn** - K-Means clustering
- **Ollama** - Local LLM inference (Mistral)
- **Transformers** - HuggingFace fallback summarization

### **Frontend**
- **Streamlit** - Interactive web dashboard
- **Requests** - HTTP client for backend communication

### **Infrastructure**
- **Python 3.12+** - Programming language
- **JSON** - Data persistence
- **ThreadPoolExecutor** - Parallel processing

## 📊 Performance

- **Scraping**: ~5-10 seconds for 30 articles
- **Clustering**: ~2-3 seconds using GPU-accelerated embeddings
- **Summarization**: ~60-120 seconds (4 topics in parallel)
- **Total Refresh Time**: ~1-2 minutes
- **Cached Responses**: Instant (10-minute cache)

## 🔧 Troubleshooting

### Ollama Timeout Errors

If you see timeout errors:
1. Ensure Ollama is running: `ollama serve`
2. Verify Mistral model is pulled: `ollama pull mistral`
3. Check Ollama is accessible: `curl http://localhost:11434/api/tags`

### Frontend Can't Connect to Backend

1. Verify backend is running on port 8000
2. Check BACKEND_URL in frontend matches backend address
3. Ensure no firewall blocking localhost:8000

### Slow Performance

1. Reduce `NUM_TOPICS` in `.env` (fewer topics = faster)
2. Reduce `MAX_ARTICLES` in `.env` (fewer articles = faster)
3. Consider using a smaller Ollama model: `ollama pull phi`

## 📄 License

MIT License - See LICENSE file for details

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📚 Documentation

For detailed architecture and technical documentation, see [ARCHITECTURE.md](ARCHITECTURE.md)
