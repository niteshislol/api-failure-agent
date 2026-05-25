import threading
import time
import requests
from datetime import datetime

# In-memory storage for logs
_logs = []
_MAX_LOGS = 500
_POLL_INTERVAL = 3  # seconds
_TIMEOUT = 6  # seconds
_BASE_URL = "http://localhost:3000"
_ENDPOINTS = ["/health", "/users", "/payments", "/orders"]

_polling_thread = None
_stop_event = threading.Event()

def _poll_endpoint(endpoint):
    """
    Polls a single endpoint and records the response log.
    """
    url = f"{_BASE_URL}{endpoint}"
    start_time = time.time()
    
    log_entry = {
        "endpoint": endpoint,
        "timestamp": datetime.now().astimezone().isoformat(),
        "status_code": None,
        "response_time_ms": None,
        "error_message": None,
        "success": False
    }

    try:
        response = requests.get(url, timeout=_TIMEOUT)
        response_time_ms = int((time.time() - start_time) * 1000)
        
        log_entry["status_code"] = response.status_code
        log_entry["response_time_ms"] = response_time_ms
        log_entry["success"] = response.status_code == 200

        if not log_entry["success"]:
            try:
                log_entry["error_message"] = response.json().get("error", "Unknown error")
            except Exception:
                log_entry["error_message"] = response.text

    except requests.exceptions.Timeout:
        log_entry["status_code"] = 408
        log_entry["response_time_ms"] = int((time.time() - start_time) * 1000)
        log_entry["error_message"] = "Request Timeout"
        log_entry["success"] = False
    except requests.exceptions.RequestException as e:
        log_entry["status_code"] = 0
        log_entry["response_time_ms"] = int((time.time() - start_time) * 1000)
        log_entry["error_message"] = str(e)
        log_entry["success"] = False

    _add_log(log_entry)

def _add_log(entry):
    """
    Thread-safe append of a new log entry.
    """
    global _logs
    _logs.append(entry)
    if len(_logs) > _MAX_LOGS:
        _logs = _logs[-_MAX_LOGS:]

def _poll_all():
    """
    Continuously polls all endpoints until stopped.
    """
    while not _stop_event.is_set():
        for endpoint in _ENDPOINTS:
            _poll_endpoint(endpoint)
        time.sleep(_POLL_INTERVAL)

def start_polling():
    """
    Starts the background polling thread.
    """
    global _polling_thread
    if _polling_thread is None or not _polling_thread.is_alive():
        _stop_event.clear()
        _polling_thread = threading.Thread(target=_poll_all, daemon=True)
        _polling_thread.start()
        print("Log collector polling started.")

def stop_polling():
    """
    Stops the background polling thread.
    """
    _stop_event.set()
    if _polling_thread:
        _polling_thread.join()

def get_recent_logs(n=50):
    """
    Returns the last n log entries.
    """
    return _logs[-n:]

def get_logs_by_endpoint(endpoint):
    """
    Filters logs by endpoint name.
    """
    return [log for log in _logs if log["endpoint"] == endpoint]
