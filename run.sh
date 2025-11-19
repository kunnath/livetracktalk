#!/bin/bash

# AutoTalk Runner Script
echo "🗣️ Starting AutoTalk - Real-time Speech Translation"
echo "=================================================="

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found. Please run setup.sh first."
    exit 1
fi

# Activate virtual environment and run the app
echo "🔧 Activating virtual environment..."
source .venv/bin/activate

echo "🚀 Starting Streamlit application..."
echo "📱 The app will open in your browser automatically"
echo "🔗 Local URL: http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop the application"
echo ""

# Run the app
.venv/bin/python -m streamlit run app.py