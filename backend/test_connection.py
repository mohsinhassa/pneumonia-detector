"""Quick backend connectivity test."""
import requests

# Test 1: Backend directly
print("Test 1: Backend directly (http://localhost:8000)")
try:
    r = requests.get("http://localhost:8000/", timeout=5)
    print(f"  -> {r.status_code} | {r.json()}")
except requests.exceptions.ConnectionError:
    print("  -> FAILED: Backend not running!")
    print("     Start it with: cd backend && python -m uvicorn app:app --reload --port 8000")
except Exception as e:
    print(f"  -> ERROR: {e}")

# Test 2: Models endpoint
print("\nTest 2: Models endpoint")
try:
    r = requests.get("http://localhost:8000/models", timeout=5)
    data = r.json()
    print(f"  -> API Key: {'SET' if data.get('api_key_set') else 'NOT SET'}")
    print(f"  -> Active Model: {data.get('active_model')}")
    print(f"  -> Failed Models: {data.get('failed_models', [])}")
except Exception as e:
    print(f"  -> ERROR: {e}")

# Test 3: Frontend proxy
print("\nTest 3: Frontend proxy (http://localhost:3000/api/backend)")
try:
    r = requests.get("http://localhost:3000/api/backend/", timeout=5)
    print(f"  -> {r.status_code} | Proxy working!")
except requests.exceptions.ConnectionError:
    print("  -> FAILED: Frontend not running!")
    print("     Start it with: cd frontend && npm run dev")
except Exception as e:
    print(f"  -> ERROR: {e}")
