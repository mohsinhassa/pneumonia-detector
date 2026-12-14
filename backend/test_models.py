"""Test all free OpenRouter vision models."""
import os
import requests
import base64
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")
print(f"API Key: {'SET (' + api_key[:15] + '...)' if api_key else 'NOT SET'}")

if not api_key:
    print("ERROR: No API key found")
    exit(1)

# Small 1x1 red pixel PNG for testing
test_image_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="

MODELS = [
    "minimax/minimax-m3:free",
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "thinkingmachines/inkling-small:free",
    "thinkingmachines/inkling:free",
    "dots-studio/dots-3-note-preview:free",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
]

print(f"\nTesting {len(MODELS)} free vision models...\n")
print("-" * 60)

results = []
for model in MODELS:
    print(f"Testing: {model}")
    try:
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Say 'hello' in one word."},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{test_image_b64}"
                                },
                            },
                        ],
                    }
                ],
                "max_tokens": 10,
            },
            timeout=30,
        )
        
        status = response.status_code
        data = response.json()
        
        if status == 200 and "choices" in data:
            reply = data["choices"][0]["message"]["content"][:50]
            print(f"  -> OK (200) | Reply: {reply}")
            results.append((model, "OK", reply))
        elif status == 401:
            print(f"  -> FAIL (401) | Invalid API key")
            results.append((model, "FAIL", "Invalid API key"))
            break
        elif status == 429:
            print(f"  -> RATE LIMITED (429)")
            results.append((model, "RATE LIMITED", "Too many requests"))
        elif status == 404:
            error_msg = data.get("error", {}).get("message", "Not found")
            print(f"  -> NOT FOUND (404) | {error_msg}")
            results.append((model, "NOT FOUND", error_msg))
        else:
            error_msg = data.get("error", {}).get("message", str(data)[:100])
            print(f"  -> FAIL ({status}) | {error_msg}")
            results.append((model, "FAIL", error_msg))
    except requests.exceptions.Timeout:
        print(f"  -> TIMEOUT")
        results.append((model, "TIMEOUT", "Request timed out"))
    except Exception as e:
        print(f"  -> ERROR | {type(e).__name__}: {e}")
        results.append((model, "ERROR", str(e)[:100]))

print("\n" + "=" * 60)
print("REPORT")
print("=" * 60)

ok = [r for r in results if r[1] == "OK"]
rate_limited = [r for r in results if r[1] == "RATE LIMITED"]
not_found = [r for r in results if r[1] == "NOT FOUND"]
failed = [r for r in results if r[1] in ("FAIL", "ERROR", "TIMEOUT")]

print(f"\nWORKING:    {len(ok)}")
for m, s, r in ok:
    print(f"  [+] {m}")

print(f"\nRATE LIMITED: {len(rate_limited)}")
for m, s, r in rate_limited:
    print(f"  [~] {m}")

print(f"\nNOT FOUND:  {len(not_found)}")
for m, s, r in not_found:
    print(f"  [-] {m}")

print(f"\nFAILED:     {len(failed)}")
for m, s, r in failed:
    print(f"  [!] {m}: {r}")

print(f"\nVerdict: {'API KEY IS VALID' if ok or rate_limited else 'API KEY MAY BE INVALID'}")
print(f"Available models for pneumonia detection: {len(ok) + len(rate_limited)}")
