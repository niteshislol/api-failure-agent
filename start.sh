#!/usr/bin/env bash

# Start the Node.js mock server in the background
echo "Starting Node.js Mock Server..."
cd mock-server && npm install && node server.js &
NODE_PID=$!

# Wait for a brief moment to ensure Node starts
sleep 2

# Start the Python FastAPI server in the foreground
echo "Starting Python FastAPI Agent Server..."
cd agent && uvicorn api_server:app --host 0.0.0.0 --port ${PORT:-8000}
