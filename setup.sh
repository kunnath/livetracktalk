#!/bin/bash

# AutoTalk Setup Script for macOS
echo "🗣️ Setting up AutoTalk - Real-time Speech Translation"
echo "=================================================="

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "✅ Python 3 found"

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is not installed. Please install pip."
    exit 1
fi

echo "✅ pip3 found"

# Check if Homebrew is installed (for macOS dependencies)
if ! command -v brew &> /dev/null; then
    echo "⚠️ Homebrew is not installed. Installing Homebrew..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
fi

echo "✅ Homebrew found"

# Install PortAudio (required for PyAudio)
echo "📦 Installing PortAudio..."
brew install portaudio

# Create virtual environment (optional but recommended)
if [ ! -d "venv" ]; then
    echo "🔧 Creating virtual environment..."
    python3 -m venv venv
fi

echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️ Upgrading pip..."
pip install --upgrade pip

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install streamlit SpeechRecognition deep-translator langdetect numpy pandas plotly pyaudio pydub python-dateutil

echo "📦 Installing optional performance packages..."
pip install watchdog

echo ""
echo "🎉 Setup complete!"
echo ""
echo "To start the application, run:"
echo "  ./run.sh"
echo ""
echo "Or manually:"
echo "1. Activate the virtual environment: source .venv/bin/activate"
echo "2. Run the app: .venv/bin/python -m streamlit run app.py"
echo "3. Open your browser to: http://localhost:8501"
echo ""
echo "Make sure to grant microphone permissions when prompted!"