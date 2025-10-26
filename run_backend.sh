#!/bin/bash

# Global News Topic Tracker - Backend Startup Script

echo "🌍 Starting Global News Topic Tracker Backend..."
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
if [ ! -f "venv/.backend_deps_installed" ]; then
    echo "📥 Installing backend dependencies..."
    pip install -r backend/requirements.txt
    touch venv/.backend_deps_installed
    echo "✅ Dependencies installed"
fi

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    echo "⚙️  Creating .env file from template..."
    cp .env.example .env
    echo "✅ .env file created"
fi

# Start backend
echo ""
echo "🚀 Starting FastAPI backend on http://localhost:8000"
echo "📚 API Documentation: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python3 -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
