import requests
import json
import time

BASE_URL = "http://localhost:5000"

def debug_loop():
    print("1. Querying 'what is a kernel?'...")
    resp = requests.post(f"{BASE_URL}/api/query", json={"query": "what is a kernel?"}, timeout=30)
    data = resp.json()
    print(f"Response Status: {data.get('status')}")
    
    if data.get("status") == "quiz_required":
        concept = data.get("concept_to_test")
        print(f"Quiz triggered for concept: '{concept}'")
        
        # Simulate passing the quiz
        print(f"2. Submitting quiz for '{concept}' with score 1.0...")
        submit_resp = requests.post(f"{BASE_URL}/api/submit_quiz", json={"concept": concept, "score": 1.0})
        print(f"Submit Response: {submit_resp.json()}")
        
        # Verify if mastery stuck
        print("3. Querying SAME question again...")
        resp2 = requests.post(f"{BASE_URL}/api/query", json={"query": "what is a kernel?"})
        data2 = resp2.json()
        print(f"Second Response Status: {data2.get('status')}")
        
        if data2.get("status") == "quiz_required":
            new_concept = data2.get("concept_to_test")
            print(f"FAILED: Loop detected! triggered for '{new_concept}'")
            if new_concept != concept:
                print(f"MISMATCH: '{concept}' vs '{new_concept}'")
        else:
            print("SUCCESS: Answer provided.")
    else:
        print("No quiz triggered. System thinks user is already an expert.")

if __name__ == "__main__":
    try:
        debug_loop()
    except Exception as e:
        print(f"Error: {e}")
