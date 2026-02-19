import requests
import time
import json

BASE_URL = "http://127.0.0.1:5000"

def test_query():
    print("Testing /api/query...")
    try:
        data = {"query": "What is a semaphore?"}
        response = requests.post(f"{BASE_URL}/api/query", json=data)
        print("Status:", response.status_code)
        print("Response:", response.json())
        return response.json()
    except Exception as e:
        print("Request failed:", e)
        return None

def test_submit_quiz(concept, score):
    print(f"\nTesting /api/submit_quiz for {concept} with score {score}...")
    try:
        data = {"concept": concept, "score": score}
        response = requests.post(f"{BASE_URL}/api/submit_quiz", json=data)
        print("Status:", response.status_code)
        print("Response:", response.json())
    except Exception as e:
        print("Request failed:", e)

if __name__ == "__main__":
    # Wait for server
    time.sleep(2)
    
    result = test_query()
    
    if result and result.get("status") == "quiz_required":
        concept = result.get("concept_to_test")
        
        # Test Fail
        test_submit_quiz(concept, 0.0)
        
        # Test Pass
        test_submit_quiz(concept, 1.0)
        
        # Retry Query
        print("\nRetrying /api/query...")
        requests.post(f"{BASE_URL}/api/query", json={"query": "What is a semaphore?"})
