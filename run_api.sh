#!/bin/bash

# Install dependencies if needed
echo "Installing dependencies..."
pip install -r requirements.txt

# Run FastAPI server
echo "Starting FastAPI server..."
echo "API will be available at: http://localhost:8000"
echo "API documentation: http://localhost:8000/docs"
echo "Interactive API docs: http://localhost:8000/redoc"
echo ""
echo "Press Ctrl+C to stop the server"

uvicorn app:app --host 0.0.0.0 --port 8000 --reload --timeout-keep-alive 300 --timeout-graceful-shutdown 30
