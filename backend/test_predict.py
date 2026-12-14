"""Test the predict endpoint directly."""
import requests
import os

# Create a small test image
test_image = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82'

# Test 1: Backend directly
print("Test 1: Backend health check")
try:
    r = requests.get("http://localhost:8000/", timeout=5)
    print(f"  -> {r.status_code}: {r.json()}")
except Exception as e:
    print(f"  -> FAILED: {e}")
    print("     Backend not running!")
    exit(1)

# Test 2: Models endpoint
print("\nTest 2: Models endpoint")
try:
    r = requests.get("http://localhost:8000/models", timeout=5)
    data = r.json()
    print(f"  -> API Key Set: {data.get('api_key_set')}")
    print(f"  -> Active Model: {data.get('active_model')}")
except Exception as e:
    print(f"  -> FAILED: {e}")

# Test 3: Predict endpoint
print("\nTest 3: Predict endpoint (with test image)")
try:
    files = {'xray': ('test.png', test_image, 'image/png')}
    data = {
        'symptoms': '{"fever": true, "cough": false}',
        'additionalNotes': 'Test notes'
    }
    r = requests.post("http://localhost:8000/predict/", files=files, data=data, timeout=120)
    print(f"  -> Status: {r.status_code}")
    try:
        result = r.json()
        print(f"  -> Response: {result}")
    except:
        print(f"  -> Raw response: {r.text[:500]}")
except Exception as e:
    print(f"  -> FAILED: {e}")
