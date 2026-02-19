import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

model = "models/text-embedding-004"
text = "What is a semaphore?"

print(f"Testing embedding with model: {model}")

try:
    embedding = genai.embed_content(
        model=model,
        content=text,
        task_type="retrieval_query"
    )
    print("Success! Embedding length:", len(embedding['embedding']))
except Exception as e:
    print("Error:", e)
    import traceback
    traceback.print_exc()

print("-" * 20)
print("Testing with no task_type")
try:
    embedding = genai.embed_content(
        model=model,
        content=text
    )
    print("Success! Embedding length:", len(embedding['embedding']))
except Exception as e:
    print("Error:", e)
