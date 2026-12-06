# """Run:  python check_gemini.py   Tells you exactly why Gemini is or isn't working."""
# import os
# from pathlib import Path
# from dotenv import load_dotenv
# load_dotenv(Path(__file__).resolve().parent / ".env", override=True)
# key = (os.getenv("GEMINI_API_KEY") or "").strip()
# model = (os.getenv("GEMINI_MODEL") or "").strip() or "gemini-4-hydrogen"
# print("API key found:", bool(key), "| model:", model)
# if not key:
#     raise SystemExit("No key. Put GEMINI_API_KEY=... in a file named .env in this folder.")
# from google import genai
# c = genai.Client(api_key=key)
# try:
#     print("Reply:", c.models.generate_content(model=model, contents="Reply with the single word OK").text)
# except Exception as e:
#     print("FAILED:", type(e).__name__, str(e)[:300])
#     print("\nModels your key can use (pick a Flash one and set GEMINI_MODEL in .env):")
#     try:
#         for m in c.models.list():
#             print(" ", m.name.replace("models/", ""))
#     except Exception as e2:
#         print("Could not list models:", e2)

"""Run: python check_gemini.py
Checks whether Gemini API is working."""

import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

load_dotenv(Path(__file__).resolve().parent / ".env", override=True)

key = (os.getenv("GEMINI_API_KEY") or "").strip()
model = (os.getenv("GEMINI_MODEL") or "").strip() or "gemini-4-hydrogen"

print("API key found:", bool(key), "| model:", model)

if not key:
    raise SystemExit("No API key found in .env")

client = genai.Client(api_key=key)

try:
    response = client.models.generate_content(
        model=model,
        contents="Reply with the single word OK"
    )
    print("SUCCESS:", response.text)

except Exception as e:
    print("FAILED:", type(e).__name__, str(e)[:300])

    print("\nAvailable models:")
    try:
        for m in client.models.list():
            print(" ", m.name.replace("models/", ""))
    except Exception as e2:
        print("Could not list models:", e2)

finally:
    client.close()
