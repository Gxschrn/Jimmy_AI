"""
server.py
Flask backend for Gemini (models/gemini-2.5-flash)
Provides:
 - GET  /health
 - POST /api/generate       -> returns Gemini JSON (non-streaming)
 - POST /api/stream         -> Server-Sent Events streaming words/chunks to client

Notes:
 - Uses .env for GEMINI_API_KEY and MODEL (default models/gemini-2.5-flash)
 - Rate-limited with flask-limiter v3+ (fixed)
 - CORS enabled
 - Streaming is simulated using SSE by breaking the full output into chunks
"""

import json
import logging
import os
import time
from typing import List

import httpx
from dotenv import load_dotenv
from flask import Flask, Response, jsonify, request, stream_with_context
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Load environment variables
load_dotenv()

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("MODEL", "models/gemini-2.5-flash")
PORT = int(os.getenv("PORT", 5000))
RATE_LIMIT = os.getenv("RATE_LIMIT", "60/minute")

if not GEMINI_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY not found in .env. Copy .env.example → .env and fill it."
    )

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("backend")

# Flask app
app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

# ---- FIXED FOR FLASK-LIMITER V3+ ----
limiter = Limiter(key_func=get_remote_address, default_limits=[RATE_LIMIT])
limiter.init_app(app)
# -------------------------------------

BASE_URL_V1BETA = "https://generativelanguage.googleapis.com/v1beta"


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "model": MODEL}), 200


@app.post("/api/generate")
@limiter.limit("30/minute")
def generate():
    """
    Simple non-streaming proxy to Gemini.
    Body: { "prompt": "..." }
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No JSON received"}), 400

    prompt = data.get("prompt")
    if not prompt or not isinstance(prompt, str) or prompt.strip() == "":
        return jsonify({"error": "Prompt is required"}), 400

    url = f"{BASE_URL_V1BETA}/{MODEL}:generateContent"
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}

    try:
        with httpx.Client(timeout=60.0) as client:
            r = client.post(url, params={"key": GEMINI_KEY}, json=body)

            # Try return JSON
            try:
                return jsonify(r.json()), r.status_code
            except Exception:
                return Response(
                    r.content,
                    status=r.status_code,
                    content_type=r.headers.get(
                        "Content-Type", "application/octet-stream"
                    ),
                )

    except httpx.RequestError as e:
        logger.exception("Request to Gemini failed")
        return jsonify({"error": "Request to Gemini failed", "detail": str(e)}), 502

    except Exception as e:
        logger.exception("Internal error")
        return jsonify({"error": "Internal error", "detail": str(e)}), 500


def extract_text_parts_from_gemini_response(resp_json) -> List[str]:
    """
    Extract text from Gemini response.
    Supports:
      - candidates[].content.parts[].text
      - output.content.parts[].text
    """
    parts = []
    if not isinstance(resp_json, dict):
        return [str(resp_json)]

    # Standard Gemini
    candidates = resp_json.get("candidates")
    if isinstance(candidates, list) and len(candidates) > 0:
        for c in candidates:
            content = c.get("content", {}) or {}
            for item in content.get("parts", []):
                t = item.get("text")
                if t:
                    parts.append(t)
        if parts:
            return parts

    # Alternative structure
    output = resp_json.get("output", {})
    if isinstance(output, dict):
        for item in output.get("content", {}).get("parts", []):
            t = item.get("text")
            if t:
                parts.append(t)
        if parts:
            return parts

    # Fallback
    return [json.dumps(resp_json, ensure_ascii=False)]


# contoh potongan dari server.py
@app.post("/api/stream")
def stream():
    data = request.get_json(silent=True)
    prompt = data.get("prompt", "")

    # request ke Gemini
    with httpx.Client(timeout=120.0) as client:
        r = client.post(
            f"{BASE_URL_V1BETA}/{MODEL}:generateContent",
            params={"key": GEMINI_KEY},
            json={"contents": [{"role": "user", "parts": [{"text": prompt}]}]},
        )
        resp_json = r.json()

    # ambil text
    parts = extract_text_parts_from_gemini_response(resp_json)

    # def event_stream():
    #     for part in parts:
    #         for word in part.split():
    #             yield f"data: {json.dumps(word)}\n\n"
    #             time.sleep(0.03)  # delay per kata
    #         yield 'data: "\\n"\n\n'

    #     yield "event: done\n"
    #     yield "data: [DONE]\n\n"

    # return Response(stream_with_context(event_stream()), mimetype="text/event-stream")


@app.post("/api/stream")
@limiter.limit("20/minute")
def stream():
    """
    Streaming endpoint using SSE (Server-Sent Events).
    Not true model streaming — we fetch full response then stream piece by piece.
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "No JSON received"}), 400

    prompt = data.get("prompt")
    if not prompt:
        return jsonify({"error": "Prompt is required"}), 400

    url = f"{BASE_URL_V1BETA}/{MODEL}:generateContent"
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}

    try:
        with httpx.Client(timeout=120.0) as client:
            r = client.post(url, params={"key": GEMINI_KEY}, json=body)
            r.raise_for_status()
            resp_json = r.json()

    except httpx.HTTPStatusError as e:
        logger.exception("Upstream returned error")
        try:
            return jsonify(e.response.json()), 502
        except Exception:
            return jsonify({"error": "Upstream error", "detail": str(e)}), 502

    except Exception as e:
        logger.exception("Request failure")
        return jsonify({"error": "Request to Gemini failed", "detail": str(e)}), 502

    # Extract all text parts
    text_parts = extract_text_parts_from_gemini_response(resp_json)

    def event_stream():
        # initial event
        yield "event: meta\n"
        yield f"data: {json.dumps({'source': 'gemini', 'model': MODEL})}\n\n"

        # stream word by word
        for part in text_parts:
            words = part.split()
            for w in words:
                safe = w.replace("\n", "\\n")
                yield f"data: {json.dumps(safe)}\n\n"
                time.sleep(0.03)
            yield 'data: "\\n"\n\n'
            time.sleep(0.02)

        yield "event: done\n"
        yield "data: [DONE]\n\n"


return Response(stream_with_context(event_stream()), mimetype="text/event-stream")


if __name__ == "__main__":
    logger.info(f"Starting backend on 0.0.0.0:{PORT} (MODEL={MODEL})")
    app.run(host="0.0.0.0", port=PORT, debug=False)
