import os, requests
from dotenv import load_dotenv
load_dotenv()
api_key = os.getenv('OPENROUTER_API_KEY')
test_image = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=='
extra_models = ['openrouter/free', 'nvidia/nemotron-3.5-content-safety:free']
for model in extra_models:
    print(f'Testing: {model}')
    try:
        r = requests.post('https://openrouter.ai/api/v1/chat/completions',
            headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
            json={'model': model, 'messages': [{'role': 'user', 'content': [{'type': 'text', 'text': 'Say hello'}, {'type': 'image_url', 'image_url': {'url': f'data:image/png;base64,{test_image}'}}]}], 'max_tokens': 10},
            timeout=30)
        data = r.json()
        if r.status_code == 200 and 'choices' in data:
            reply = data['choices'][0]['message']['content'][:30]
            print(f'  -> OK | {reply}')
        else:
            err = data.get('error', {}).get('message', str(data)[:80])
            print(f'  -> {r.status_code} | {err}')
    except Exception as e:
        print(f'  -> ERROR: {e}')
