#!/bin/bash

# Global News Topic Tracker - Frontend Startup Script

echo "🌍 Starting Global News Topic Tracker Frontend..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "⚠️  Virtual environment not found. Creating one..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
fi

# Activate virtual environment
echo "📦 Activating virtual environment..."
source venv/bin/activate

# Install dependencies if needed
if [ ! -f "venv/.frontend_deps_installed" ]; then
    echo "📥 Installing frontend dependencies..."
    pip install -r frontend/requirements.txt
    touch venv/.frontend_deps_installed
    echo "✅ Dependencies installed"
fi

# Start frontend
echo ""
echo "🚀 Starting Streamlit dashboard on http://localhost:8501"
echo ""
echo "⚠️  Make sure the backend is running (run_backend.sh)"
echo ""
echo "Press Ctrl+C to stop the dashboard"
echo ""

streamlit run frontend/app.py --server.port 8501
