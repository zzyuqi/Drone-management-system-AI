import requests
import os

api_key = os.environ.get("MINIMAX_API_KEY", "")

response = requests.post(
    "https://api.minimax.chat/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    },
    json={
        "model": "MiniMax-M2.7",
        "messages": [{"role": "user", "content": "你好"}]
    }
)
print(response.status_code)
print(response.text)