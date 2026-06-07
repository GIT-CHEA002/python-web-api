import os
import json
import base64
import requests
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

# ── Config ────────────────────────────────────────────────────────────────────
# Set these in your environment or a .env file — never hard-code tokens.
#   Windows:  set TELEGRAM_BOT_TOKEN=your_token_here
#   Linux:    export TELEGRAM_BOT_TOKEN="your_token_here"
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID   = os.environ.get("TELEGRAM_CHAT_ID",   "")
LOG_FILE           = "data/log.json"
IMAGE_DIR          = "data/images"

# In-memory store — keeps full entry including base64 image
# so /api/latest can return it directly to Flutter / Telegram clients.
recognition_log = []
# ──────────────────────────────────────────────────────────────────────────────


# ── Helpers ───────────────────────────────────────────────────────────────────

def send_telegram_alert(name, confidence, timestamp, image_b64=None):
    """
    Send a Telegram notification when a known face is recognized.
    Attaches the snapshot image when available.
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("[API] Telegram not configured — skipping alert.")
        return

    message = (
        f"🔔 Face Recognized!\n"
        f"👤 Name: {name}\n"
        f"✅ Confidence: {confidence:.0%}\n"
        f"🕐 Time: {timestamp}"
    )

    base_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

    try:
        if image_b64:
            # Decode base64 → raw bytes and send as a photo attachment
            image_bytes = base64.b64decode(image_b64)
            requests.post(
                f"{base_url}/sendPhoto",
                data={"chat_id": TELEGRAM_CHAT_ID, "caption": message},
                files={"photo": ("snapshot.jpg", image_bytes, "image/jpeg")},
                timeout=10,
            )
        else:
            # Text-only fallback when no image is available
            requests.post(
                f"{base_url}/sendMessage",
                json={"chat_id": TELEGRAM_CHAT_ID, "text": message},
                timeout=5,
            )
        print(f"[API] Telegram alert sent for: {name}")
    except Exception as e:
        print(f"[API] Telegram error: {e}")


def save_image(timestamp, image_b64):
    """
    Persist the base64 snapshot to disk as a JPEG.
    Returns the saved file path, or None on failure.
    """
    if not image_b64:
        return None
    try:
        os.makedirs(IMAGE_DIR, exist_ok=True)
        safe_ts   = timestamp.replace(":", "-").replace("T", "_")
        file_path = os.path.join(IMAGE_DIR, f"{safe_ts}.jpg")
        with open(file_path, "wb") as f:
            f.write(base64.b64decode(image_b64))
        return file_path
    except Exception as e:
        print(f"[API] Image save error: {e}")
        return None


def save_log_entry(entry):
    """
    Persist entry to data/log.json.
    The image field is stripped from the file to keep it small —
    the in-memory recognition_log keeps the full entry with image.
    """
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    existing = []
    if os.path.exists(LOG_FILE):
        try:
            with open(LOG_FILE, "r") as f:
                existing = json.load(f)
        except Exception:
            pass

    # Strip image bytes from the JSON file only — not from recognition_log
    slim_entry = {k: v for k, v in entry.items() if k != "image"}
    existing.append(slim_entry)

    with open(LOG_FILE, "w") as f:
        json.dump(existing, f, indent=2)


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/api/recognition", methods=["POST"])
def receive_recognition():
    """
    Called by app.py after each recognition frame.

    Expected payload:
    {
        "timestamp": "2024-01-01T12:00:00",
        "image":     "<base64-encoded JPEG>",
        "faces": [
            { "name": "Danin",   "confidence": 0.92, "distance": 0.08 },
            { "name": "Unknown", "confidence": 0.0,  "distance": 0.95 }
        ]
    }
    """
    data = request.get_json()
    if not data:
        return jsonify({"status": "error", "message": "No JSON body"}), 400

    if "timestamp" not in data:
        data["timestamp"] = datetime.now().isoformat(timespec="seconds")

    image_b64  = data.get("image")          # keep reference before saving

    # Save image to disk and add its path to the entry
    image_path = save_image(data["timestamp"], image_b64)
    if image_path:
        data["image_path"] = image_path

    # Store FULL entry (including base64) in memory so /api/latest can return it
    recognition_log.append(data)

    # Persist to file WITHOUT base64 (keeps log.json small)
    save_log_entry(data)

    # Send Telegram alert with image for every known face
    for face in data.get("faces", []):
        if face.get("name") != "Unknown":
            send_telegram_alert(
                name=face["name"],
                confidence=face.get("confidence", 0),
                timestamp=data["timestamp"],
                image_b64=image_b64,
            )

    print(
        f"[API] /recognition  {data['timestamp']}  "
        f"faces={[f['name'] for f in data.get('faces', [])]}"
    )

    return jsonify({"status": "ok", "received": len(data.get("faces", []))}), 200


@app.route("/api/results", methods=["GET"])
def get_results():
    """
    Return last N recognition entries.
    ?image=true  → include base64 image in each entry (larger payload)
    ?image=false → exclude image (default, faster for list views)
    ?limit=20    → how many entries to return (default 20)
    """
    limit      = request.args.get("limit", 20, type=int)
    with_image = request.args.get("image", "false").lower() == "true"

    if with_image:
        return jsonify(recognition_log[-limit:]), 200

    slim = [{k: v for k, v in e.items() if k != "image"} for e in recognition_log]
    return jsonify(slim[-limit:]), 200


@app.route("/api/latest", methods=["GET"])
def get_latest():
    """
    Return the most recent detection including the full base64 image.
    Flutter / Telegram clients can decode the "image" field directly.

    Response shape:
    {
        "timestamp":  "2024-01-01T12:00:05",
        "image":      "<base64 JPEG string>",   ← use this in Flutter/Telegram
        "image_path": "data/images/...",
        "faces": [ { "name": "Danin", "confidence": 0.92, ... } ]
    }
    """
    if recognition_log:
        return jsonify(recognition_log[-1]), 200
    return jsonify({}), 200


@app.route("/api/history", methods=["GET"])
def get_history():
    """Return full log from file (persisted across restarts, no image bytes)."""
    if not os.path.exists(LOG_FILE):
        return jsonify([]), 200
    try:
        with open(LOG_FILE, "r") as f:
            return jsonify(json.load(f)), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/clear", methods=["DELETE"])
def clear_log():
    """Clear in-memory log (does not delete file or saved images)."""
    recognition_log.clear()
    return jsonify({"status": "ok", "message": "In-memory log cleared"}), 200


@app.route("/", methods=["GET"])
def index():
    """Root endpoint with API documentation."""
    return jsonify({
        "service": "PythonIOT Face Recognition API",
        "version": "1.0",
        "status": "running",
        "endpoints": {
            "GET /api/health": "Health check & status",
            "GET /api/results": "List recognition results (add ?limit=50 ?image=true)",
            "GET /api/latest": "Get latest detection with base64 image",
            "GET /api/history": "Get full persistent log",
            "POST /api/recognition": "Submit face recognition data",
            "DELETE /api/clear": "Clear in-memory log"
        },
        "telegram_configured": bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID),
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }), 200


@app.route("/api/health", methods=["GET"])
def health():
    """Health check — useful for Flutter app to test connectivity."""
    return jsonify({
        "status":        "running",
        "total_entries": len(recognition_log),
        "telegram_ok":   bool(TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID),
        "timestamp":     datetime.now().isoformat(timespec="seconds"),
    }), 200


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if not TELEGRAM_BOT_TOKEN:
        print("[API] WARNING: TELEGRAM_BOT_TOKEN not set — alerts disabled.")
    if not TELEGRAM_CHAT_ID:
        print("[API] WARNING: TELEGRAM_CHAT_ID not set — alerts disabled.")
    print("[API] Server starting on http://0.0.0.0:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)