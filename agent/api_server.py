from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from datetime import datetime
import threading
import uvicorn
import asyncio

import agent_loop
import log_collector
import gemini_analyzer
import requests
import os

app = FastAPI(title="API Failure Detection Agent API")

# Enable CORS for the dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_agent_thread = None
_start_time = datetime.now().astimezone()

@app.on_event("startup")
def startup_event():
    """
    Start the background agent loop when the API server starts.
    """
    global _agent_thread
    _agent_thread = threading.Thread(target=agent_loop.run_agent_loop, daemon=True)
    _agent_thread.start()
    print("FastAPI server started. Agent loop initiated in background.")

@app.get("/incidents")
def get_incidents():
    """
    Returns all incidents.
    """
    return agent_loop.get_all_incidents()

@app.get("/logs/recent")
def get_recent_logs():
    """
    Returns last 50 logs.
    """
    return log_collector.get_recent_logs(50)

@app.get("/status")
def get_status():
    """
    Returns agent status.
    """
    return {
        "total_incidents": len(agent_loop.get_all_incidents()),
        "endpoints_monitored": 4,
        "agent_running": _agent_thread.is_alive() if _agent_thread else False,
        "last_checked": datetime.now().astimezone().isoformat(),
        "uptime_seconds": int((datetime.now().astimezone() - _start_time).total_seconds())
    }

@app.get("/stream-analysis")
async def stream_analysis():
    """
    SSE endpoint to stream Gemini's analysis live to the dashboard.
    """
    async def event_stream():
        while True:
            try:
                # Use a short timeout so we don't block forever if connection drops
                # But since it's an async generator, we should yield control
                await asyncio.sleep(0.1) 
                
                # Non-blocking get from queue
                import queue
                try:
                    chunk = gemini_analyzer.stream_queue.get_nowait()
                    if chunk == "[DONE]":
                        yield f"data: [DONE]\n\n"
                        # We don't break immediately so it can reconnect later
                        continue
                    
                    # SSE data needs newlines escaped or sent as multiple data lines
                    clean_chunk = chunk.replace('\n', '<br>')
                    yield f"data: {clean_chunk}\n\n"
                except queue.Empty:
                    continue
                    
            except Exception as e:
                print(f"SSE Error: {e}")
                break
                
    return StreamingResponse(event_stream(), media_type="text/event-stream")

# Proxy to Node.js mock server
@app.post("/inject/{target}")
def inject_failure(target: str):
    try:
        requests.post(f"http://localhost:3000/inject/{target}", timeout=5)
        return {"status": "ok", "message": f"Injected {target}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.post("/restart")
def restart_server():
    try:
        requests.post("http://localhost:3000/restart", timeout=5)
        return {"status": "ok", "message": "Restarted mock server"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# Serve static dashboard
dashboard_dir = os.path.join(os.path.dirname(__file__), "..", "dashboard")
app.mount("/static", StaticFiles(directory=dashboard_dir), name="static")

@app.get("/")
def serve_index():
    return FileResponse(os.path.join(dashboard_dir, "index.html"))

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("api_server:app", host="0.0.0.0", port=port, reload=False)
