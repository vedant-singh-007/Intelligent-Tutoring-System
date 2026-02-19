
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
print(f"API Key present: {bool(PERPLEXITY_API_KEY)}")

client = OpenAI(api_key=PERPLEXITY_API_KEY, base_url="https://api.perplexity.ai")

try:
    print("Testing Perplexity API...")
    response = client.chat.completions.create(
        model="sonar-pro",
        messages=[{"role": "user", "content": "Hello"}],
        temperature=0.2
    )
    print("Success!")
    print(response.choices[0].message.content)
except Exception as e:
    print(f"API Failed: {e}")
