import os
import json
import queue
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

# Global queue for SSE streaming
stream_queue = queue.Queue()

# Configure Gemini with the API key from .env
gemini_api_key = os.getenv("GEMINI_API_KEY")
if gemini_api_key:
    genai.configure(api_key=gemini_api_key)

# We use the requested model
try:
    model = genai.GenerativeModel("gemini-2.5-flash")
except Exception as e:
    model = None
    print(f"Failed to initialize Gemini model: {e}")

def format_logs_for_prompt(logs):
    """
    Formats the last 20 log entries as a readable string table.
    """
    if not logs:
        return "No logs available."
    
    table = "Timestamp | Endpoint | Status Code | Response Time (ms) | Success | Error Message\n"
    table += "---|---|---|---|---|---\n"
    
    for log in logs[-20:]:
        status = str(log.get('status_code', 'N/A'))
        error = log.get('error_message') or 'None'
        table += f"{log['timestamp']} | {log['endpoint']} | {status} | {log['response_time_ms']} | {log['success']} | {error}\n"
    
    return table

def analyze_anomalies(anomaly_summary, recent_logs):
    """
    Sends anomaly summary and logs to Gemini to get a structured JSON root cause analysis.
    Streams the reasoning out to stream_queue.
    """
    if not model:
        return _get_fallback_response("Gemini API not configured or initialized")

    # Clear queue
    while not stream_queue.empty():
        try: stream_queue.get_nowait()
        except: pass

    formatted_logs = format_logs_for_prompt(recent_logs)
    
    prompt = f"""
    You are an expert site reliability engineer. Analyze the following API anomalies and recent logs to determine the root cause.
    
    Anomaly Summary:
    {anomaly_summary}
    
    Recent Logs (Last 20):
    {formatted_logs}
    
    Instructions:
    First, write a single concise sentence (max 15 words) observing the primary anomaly in the logs. This will be streamed live, so keep it extremely short.
    Then, output ONLY valid JSON using this exact structure below your thoughts:
    {{
      "root_cause": "string — most likely explanation",
      "severity": "low" | "medium" | "high" | "critical",
      "affected_endpoints": ["list", "of", "endpoints"],
      "what_is_happening": "string — plain English explanation a junior dev can understand",
      "recommended_actions": ["action 1", "action 2", "action 3"],
      "confidence": "low" | "medium" | "high"
    }}
    Ensure the JSON is perfectly formatted.
    """

    try:
        response = model.generate_content(prompt, stream=True)
        result_text = ""
        
        for chunk in response:
            text = chunk.text
            result_text += text
            stream_queue.put(text)
            
        stream_queue.put("[DONE]")
        
        # Extract the JSON part from the response
        # It should be at the end, possibly wrapped in ```json
        json_start = result_text.find("{")
        json_end = result_text.rfind("}") + 1
        
        if json_start != -1 and json_end != -1:
            json_str = result_text[json_start:json_end]
            return json.loads(json_str)
        else:
            raise ValueError("Could not find JSON in response")
            
    except Exception as e:
        print(f"Error during Gemini analysis: {e}")
        stream_queue.put("[DONE]")
        return _get_fallback_response(str(e))

def _get_fallback_response(error_message):
    return {
       "root_cause": f"Failed to analyze due to AI error: {error_message}",
       "severity": "medium",
       "affected_endpoints": [],
       "what_is_happening": "The AI analyzer encountered an error and could not process the anomalies.",
       "recommended_actions": ["Check AI API configuration and quota.", "Review logs manually."],
       "confidence": "low"
    }
