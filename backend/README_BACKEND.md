Backend (Flask) for Gemini chat
================================

Prereqs
-------
- Python 3.9+ (3.11+ recommended)
- pip
- A valid Google API Key with access to the Generative Language API (Gemini).
  - Do NOT commit this key. Use .env or Secret Manager in production.

Quickstart (Windows PowerShell)
-------------------------------
1) Create project folder and files:
   - backend/
     - server.py
     - requirements.txt
     - .env (copy .env.example -> .env and set GEMINI_API_KEY)

2) Create and activate venv (recommended):
   powershell> python -m venv .venv
   powershell> .venv\Scripts\Activate.ps1

3) Install deps:
   (.venv) powershell> pip install -r requirements.txt

4) Set .env (example):
   GEMINI_API_KEY=AIzaSy...   (your key)
   MODEL=models/gemini-2.5-flash
   PORT=5000

5) Run server:
   (.venv) powershell> python server.py

6) Health check:
   powershell> curl "http://localhost:5000/health"
   => {"status":"ok","model":"models/gemini-2.5-flash"}

Test non-streaming (PowerShell - safe quoting):
----------------------------------------------
Invoke-RestMethod -Uri "http://localhost:5000/api/generate" `
  -Method POST `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"prompt":"Halo Gemini, jelaskan perbedaan HTTP dan HTTPS singkat."}'

Test streaming (JS EventSource):
--------------------------------
Use this sample JS in browser console or frontend:

const es = new EventSource("http://localhost:5000/api/stream", {
  // Note: EventSource in browsers only supports GET.
  // The /api/stream endpoint expects POST JSON — so use fetch + ReadableStream
  // or implement client SSE via fetch and parsing lines. See below sample using fetch.
});

Sample streaming call with fetch (POST) and parsing SSE-like chunks:

(async () => {
  const res = await fetch("http://localhost:5000/api/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt: "Halo Gemini, ceritakan lelucon singkat." })
  });
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let done = false;
  while (!done) {
    const { value, done: streamDone } = await reader.read();
    done = streamDone;
    if (value) {
      const text = decoder.decode(value);
      console.log("chunk:", text);
      // parse lines "data: " and process accordingly
    }
  }
})();

Production notes
----------------
- In production, run with Gunicorn / Uvicorn + container (e.g. Gunicorn + gevent/uvicorn worker) rather than Flask dev server.
- For secrets use Google Secret Manager or host provider secret storage; do not store API keys in repository.
- Restrict CORS origins to your frontend domain(s).
- Tune rate-limiter to match expected usage and billing limits.
