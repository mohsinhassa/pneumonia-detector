"""Quick test to verify OpenRouter API key works."""
import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")
print(f"API Key found: {'Yes' if api_key else 'No'}")
print(f"API Key starts with: {api_key[:10]}..." if api_key else "N/A")

if not api_key:
    print("\nERROR: OPENROUTER_API_KEY not set in backend/.env")
    exit(1)

# Test with a simple text request first
print("\nTesting OpenRouter API connection...")
try:
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": "nvidia/nemotron-nano-12b-v2-vl:free",
            "messages": [{"role": "user", "content": "Say hello in one word."}],
            "max_tokens": 10,
        },
        timeout=30,
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}")
    
    if response.status_code == 200:
        print("\nAPI key is VALID and working!")
    elif response.status_code == 401:
        print("\nAPI key is INVALID. Get a new one at https://openrouter.ai/keys")
    elif response.status_code == 429:
        print("\nRate limited. Wait a moment and try again.")
    else:
        print(f"\nUnexpected error. Check the response above.")
except requests.exceptions.Timeout:
    print("\nTimeout: Could not reach OpenRouter API. Check your internet.")
except requests.exceptions.ConnectionError:
    print("\nConnection error: Could not reach OpenRouter. Check your internet.")
except Exception as e:
    print(f"\nError: {type(e).__name__}: {e}")
