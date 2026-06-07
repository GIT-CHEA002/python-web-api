
#!/bin/bash

# Start the Flask API server for development
# Usage: ./start-local.sh

set -e

echo "🚀 PythonIOT API Server"
echo "======================"
echo ""

# Check if .env exists, if not create from example
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from .env.example..."
    cp .env.example .env
    echo "✏️  Please edit .env with your credentials"
fi

# Check if Python is installed
if ! command -v python &> /dev/null; then
    echo "❌ Python is not installed"
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
if [ -f "venv/Scripts/activate" ]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi

# Install/upgrade dependencies
echo "📥 Installing dependencies..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Load environment variables
export $(cat .env | xargs)

echo ""
echo "✅ Environment setup complete!"
echo ""
echo "🌐 Starting API server on http://localhost:5000"
echo "📊 Health check: http://localhost:5000/api/health"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Run Flask app
python -m flask run --host=0.0.0.0 --port=5000
