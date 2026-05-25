import os
import requests
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

def send_telegram_alert(incident):
    """
    Sends a formatted alert to Telegram for high/critical incidents.
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Telegram credentials not found. Skipping alert.")
        return

    analysis = incident.get("analysis", {})
    severity = analysis.get("severity", "medium").lower()
    
    # We want to buzz the phone for any detected incident in the demo
    if severity not in ["medium", "high", "critical"]:
        return

    # Emoji based on severity
    icon = "🚨" if severity == "critical" else "🔴"
    
    # Escape HTML special characters from AI output
    def escape_html(text):
        if not isinstance(text, str):
            return str(text)
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    root_cause = escape_html(analysis.get('root_cause', 'Unknown'))

    # Format the message using HTML
    text = (
        f"{icon} <b>API INCIDENT DETECTED</b> {icon}\n\n"
        f"<b>Severity:</b> {severity.upper()}\n"
        f"<b>Affected:</b> <code>{', '.join(analysis.get('affected_endpoints', []))}</code>\n\n"
        f"<b>Root Cause:</b>\n{root_cause}\n\n"
        f"<b>Action Required:</b>\n"
    )
    
    for action in analysis.get('recommended_actions', [])[:2]:
        safe_action = escape_html(action)
        text += f"• {safe_action}\n"
        
    text += f"\n<i>Agent automatically attempting remediation...</i>"

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML"
    }

    try:
        response = requests.post(url, json=payload, timeout=5)
        if response.status_code == 200:
            print("Telegram alert sent successfully!")
        else:
            print(f"Failed to send Telegram alert: {response.text}")
    except Exception as e:
        print(f"Error sending Telegram alert: {e}")
