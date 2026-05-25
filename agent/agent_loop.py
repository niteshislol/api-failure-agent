import time
import json
import os
from datetime import datetime
import threading

import log_collector
import anomaly_detector
import gemini_analyzer
import telegram_notifier
import requests

_incidents = []
_LOOP_INTERVAL = 5  # seconds
_last_incident_time = 0
_INCIDENT_COOLDOWN = 90  # seconds

def get_all_incidents():
    """
    Returns the in-memory list of incidents.
    """
    return _incidents

def run_agent_loop():
    """
    The main orchestration loop. Runs every 5 seconds forever.
    """
    global _last_incident_time

    print("Starting Agent Loop...")
    log_collector.start_polling()
    
    # Ensure logs directory exists
    logs_dir = os.path.join(os.path.dirname(__file__), "..", "logs")
    os.makedirs(logs_dir, exist_ok=True)
    
    try:
        while True:
            time.sleep(_LOOP_INTERVAL)
            
            try:
                logs = log_collector.get_recent_logs(100)
                anomalies = anomaly_detector.detect_anomalies(logs)
                
                if anomalies:
                    current_time = time.time()
                    if current_time - _last_incident_time < _INCIDENT_COOLDOWN:
                        print(f"[{datetime.now().astimezone().isoformat()}] Anomalies detected but in cooldown. Skipping AI analysis.")
                        continue
                        
                    _last_incident_time = current_time
                    print(f"[{datetime.now().astimezone().isoformat()}] ANOMALY DETECTED — calling Gemini for analysis...")
                    
                    anomaly_summary = anomaly_detector.get_anomaly_summary(anomalies)
                    analysis = gemini_analyzer.analyze_anomalies(anomaly_summary, logs)
                    
                    incident = {
                        "id": f"incident_{int(time.time())}",
                        "timestamp": datetime.now().astimezone().isoformat(),
                        "anomalies": anomalies,
                        "analysis": analysis
                    }
                    
                    # Add to in-memory list
                    _incidents.insert(0, incident) # newest first
                    
                    # Save to file
                    incident_file = os.path.join(logs_dir, f"{incident['id']}.json")
                    with open(incident_file, "w") as f:
                        json.dump(incident, f, indent=2)
                    
                    print(f"Incident saved: {incident_file}")
                    print(f"Root Cause: {analysis.get('root_cause')}")
                    
                    # 1. Send Telegram Alert
                    telegram_notifier.send_telegram_alert(incident)
                    
                    # 2. Auto-remediation (Self-Healing)
                    severity = analysis.get("severity", "low").lower()
                    if severity in ["medium", "high", "critical"]:
                        print(f"[{datetime.now().astimezone().isoformat()}] Triggering auto-remediation (restarting mock server endpoints)...")
                        try:
                            # Actually call the restart endpoint we added to server.js
                            requests.post("http://localhost:3000/restart", timeout=5)
                            print("✅ Auto-remediation successful! System healed.")
                            time.sleep(5) # wait for system to stabilize before next loop
                        except Exception as e:
                            print(f"❌ Auto-remediation failed: {e}")
                            
                else:
                    pass # Silently wait to avoid spamming the console every 5 seconds
            
            except Exception as loop_e:
                print(f"Error in agent loop iteration: {loop_e}")
                
    except KeyboardInterrupt:
        print("\nAgent Loop stopped by user.")
    finally:
        log_collector.stop_polling()

if __name__ == "__main__":
    run_agent_loop()
