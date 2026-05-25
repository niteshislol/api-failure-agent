from datetime import datetime, timedelta

def detect_anomalies(logs):
    """
    Scans a list of log entries and returns a list of anomaly dictionaries.
    Rules:
    Rules:
      1. High error rate: error rate > 15% in last 60s -> flag it
      2. Latency spike: average response time > 500ms in last 60s -> flag it
      3. Repeated failures: same endpoint fails 3 times in a row -> flag it
      4. Total blackout: 0 successful responses in last 2 minutes -> flag it
    """
    anomalies = []
    
    if not logs:
        return anomalies

    endpoints = set(log["endpoint"] for log in logs)
    
    now = datetime.now().astimezone()
    last_60s = now - timedelta(seconds=60)
    last_120s = now - timedelta(seconds=120)

    for endpoint in endpoints:
        ep_logs = [l for l in logs if l["endpoint"] == endpoint]
        
        # Parse timestamps for filtering
        for log in ep_logs:
            if "parsed_time" not in log:
                # Handle backwards compatibility with old Z logs and new offset logs
                ts_str = log["timestamp"].replace("Z", "+00:00")
                log["parsed_time"] = datetime.fromisoformat(ts_str)

        # 1. High error rate (last 60s)
        recent_60s_logs = [l for l in ep_logs if l["parsed_time"] >= last_60s]
        if recent_60s_logs:
            error_count = sum(1 for l in recent_60s_logs if not l["success"])
            error_rate = error_count / len(recent_60s_logs)
            if error_rate > 0.15:
                severity = "high" if error_rate > 0.40 else "medium"
                anomalies.append({
                    "type": "high_error_rate",
                    "endpoint": endpoint,
                    "severity": severity,
                    "description": f"High error rate detected: {error_rate*100:.1f}%",
                    "metric_value": error_rate,
                    "threshold": 0.15,
                    "detected_at": datetime.now().astimezone().isoformat()
                })

        # 2. Latency spike (last 60s)
        if recent_60s_logs:
            avg_latency = sum(l["response_time_ms"] for l in recent_60s_logs) / len(recent_60s_logs)
            if avg_latency > 500:
                anomalies.append({
                    "type": "latency_spike",
                    "endpoint": endpoint,
                    "severity": "medium",
                    "description": f"Latency spike detected: avg {avg_latency:.1f}ms",
                    "metric_value": avg_latency,
                    "threshold": 500,
                    "detected_at": datetime.now().astimezone().isoformat()
                })

        # 3. Repeated failures (3 times in a row)
        if len(ep_logs) >= 3:
            last_3 = ep_logs[-3:]
            if all(not l["success"] for l in last_3):
                # Ensure we only flag if they are very recent (e.g. part of current check)
                anomalies.append({
                    "type": "repeated_failures",
                    "endpoint": endpoint,
                    "severity": "high",
                    "description": "Endpoint failed 3 consecutive times",
                    "metric_value": 3,
                    "threshold": 3,
                    "detected_at": datetime.now().astimezone().isoformat()
                })

        # 4. Total blackout (last 120s)
        recent_120s_logs = [l for l in ep_logs if l["parsed_time"] >= last_120s]
        if recent_120s_logs:
            success_count = sum(1 for l in recent_120s_logs if l["success"])
            if success_count == 0:
                anomalies.append({
                    "type": "total_blackout",
                    "endpoint": endpoint,
                    "severity": "high",
                    "description": "0 successful responses in the last 2 minutes",
                    "metric_value": 0,
                    "threshold": 1,
                    "detected_at": datetime.utcnow().isoformat() + "Z"
                })

    return anomalies

def has_anomalies(logs):
    """
    Returns True if any anomalies are found in the logs.
    """
    return len(detect_anomalies(logs)) > 0

def get_anomaly_summary(anomalies):
    """
    Returns a plain English string summarizing all anomalies.
    """
    if not anomalies:
        return "No anomalies detected."
    
    summary = f"Detected {len(anomalies)} anomalies:\n"
    for a in anomalies:
        summary += f"- [{a['severity'].upper()}] {a['endpoint']}: {a['description']} (Type: {a['type']})\n"
    return summary
