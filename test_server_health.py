
import requests
import os

try:
    print("Testing server...")
    response = requests.get("http://127.0.0.1:5000/")
    print(f"Root status: {response.status_code}")
except Exception as e:
    print(f"Root failed: {e}")

try:
    print("Testing query...")
    response = requests.post("http://127.0.0.1:5000/api/query", json={"query": "test"})
    print(f"Query status: {response.status_code}")
    print(f"Query response: {response.text[:200]}")
except Exception as e:
    print(f"Query failed: {e}")
