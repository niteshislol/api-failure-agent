# API Failure Detection & Debugging Agent

This project is a complete AI-driven agentic system that monitors an API for failures, detects anomalies in real-time using rule-based metrics, and leverages the Gemini AI model to perform root-cause analysis. It includes a mock API server to simulate realistic network conditions (failures, latency spikes), a Python monitoring agent to process logs and analyze them, and an HTML/JS dashboard to visualize the data and AI recommendations.

## Prerequisites
- **Node.js**: v18+ (for the mock server)
- **Python**: v3.8+ (for the agent loop)
- **Gemini API Key**: (Get from [Google AI Studio](https://aistudio.google.com/))

## Setup Instructions

1. **Install Node.js dependencies (Mock Server)**:
   ```bash
   cd mock-server
   npm install
   cd ..
   ```

2. **Install Python dependencies (Agent)**:
   ```bash
   pip install fastapi uvicorn requests python-dotenv google-generativeai
   ```

3. **Configure Environment variables**:
   Ensure the `.env` file in the root directory contains your Gemini API key:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

## How to Run

You will need to open **3 separate terminal windows** to run this project:

**Terminal 1: Start Mock Server**
```bash
cd mock-server
node server.js
```
*(Runs on port 3000)*

**Terminal 2: Start Agent + API Server**
```bash
cd agent
python api_server.py
```
*(Runs on port 8000 and starts the background agent loop)*

**Terminal 3: Open Dashboard**
Simply open `dashboard/index.html` in your web browser. No server is required for the frontend.
*(Alternatively, you can open it directly from your file explorer)*

## How It Works (The Agent Loop)

1. **Perceive**: The `log_collector.py` background thread continuously polls the mock API every 3 seconds, recording response times, status codes, and errors in memory.
2. **Detect**: The `anomaly_detector.py` scans the recent logs every 30 seconds to identify rule-based anomalies (e.g., latency spikes or error rates).
3. **Reason**: If anomalies are found, the `gemini_analyzer.py` formulates a prompt with the anomaly summary and the last 20 log entries, asking Gemini 2.5 Flash to determine the root cause and provide a structured JSON response.
4. **Act**: The agent saves the incident to a `.json` file in the `logs/` directory, prints the analysis to the console, and makes it available via the FastAPI server so the dashboard can display the actionable recommendations.

## What the Agent Detects (Anomaly Types)

1. **High Error Rate**: Triggers if the error rate for any endpoint exceeds 25% in the last 60 seconds.
2. **Latency Spike**: Triggers if the average response time for any endpoint exceeds 2000ms in the last 60 seconds.
3. **Repeated Failures**: Triggers if the same endpoint fails 3 consecutive times.
4. **Total Blackout**: Triggers if an endpoint has 0 successful responses in the last 2 minutes.
