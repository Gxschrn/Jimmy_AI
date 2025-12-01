import os

import httpx
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GEMINI_API_KEY")

resp = httpx.get(
    "https://generativelanguage.googleapis.com/v1beta/models", params={"key": key}
)
print(resp.json())
