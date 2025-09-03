#!/bin/bash

# Script to run both API and UI in development mode

echo "🚀 Starting Steganography Tool Development Environment"
echo "================================================="

# Function to cleanup background processes
cleanup() {
    echo ""
    echo "🧹 Cleaning up processes..."
    jobs -p | xargs -r kill
    exit 0
}

# Set up signal handler to cleanup on Ctrl+C
trap cleanup SIGINT SIGTERM

# Start API server in background
echo "📡 Starting FastAPI server..."
cd "$(dirname "$0")"
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload &
API_PID=$!

# Wait a moment for API to start
sleep 3

# Start UI development server in background
echo "🎨 Starting React development server..."
cd ui
npm run dev &
UI_PID=$!

echo ""
echo "✅ Both servers are starting up..."
echo "📡 API Server: http://localhost:8000"
echo "🎨 UI Server: http://localhost:5173"
echo "📚 API Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both servers"

# Wait for any process to finish
wait
