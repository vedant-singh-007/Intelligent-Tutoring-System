import os
import argparse
from dotenv import load_dotenv
from openai import OpenAI
import chromadb
from chromadb.utils import embedding_functions

# Load environment variables
load_dotenv()

PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
PERPLEXITY_MODEL = os.getenv("PERPLEXITY_MODEL", "sonar-pro")

if not PERPLEXITY_API_KEY:
    raise ValueError("PERPLEXITY_API_KEY not found in .env file")

# Configuration
CHROMA_PATH = "chroma_db"
COLLECTION_NAME = "ostep_chapters"

def query_rag(query_text):
    # Initialize ChromaDB
    chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
    
    # Use same embedding function as ingest
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    
    collection = chroma_client.get_collection(name=COLLECTION_NAME, embedding_function=ef)
    
    # Retrieve relevant chunks
    results = collection.query(
        query_texts=[query_text],
        n_results=5
    )
    
    if not results["documents"] or not results["documents"][0]:
        print("No relevant information found.")
        return

    context_text = "\n\n---\n\n".join(results["documents"][0])
    sources = set([meta["source"] for meta in results["metadatas"][0]])
    
    # Construct Message for Perplexity
    messages = [
        {
            "role": "system",
            "content": (
                "You are an expert tutor on Operating Systems. "
                "Answer the user's question based strictly on the provided context below. "
                "If the context doesn't contain the answer, say you don't know."
            ),
        },
        {
            "role": "user",
            "content": f"Context:\n{context_text}\n\nQuestion: {query_text}",
        },
    ]
    
    # Call Perplexity API via OpenAI client
    client = OpenAI(api_key=PERPLEXITY_API_KEY, base_url="https://api.perplexity.ai")
    
    print("\nThinking (Perplexity)...")
    response = client.chat.completions.create(
        model=PERPLEXITY_MODEL,
        messages=messages,
    )
    
    print("\nAnswer:")
    print(response.choices[0].message.content)
    print("\nSources:")
    for source in sources:
        print(f"- {source}")

def main():
    parser = argparse.ArgumentParser(description="Query the OSTEP RAG system via Perplexity.")
    parser.add_argument("query", type=str, nargs="?", help="The question to ask.")
    
    args = parser.parse_args()
    
    if args.query:
        query_rag(args.query)
    else:
        while True:
            query = input("\nEnter your question (or 'quit' to exit): ")
            if query.lower() in ['quit', 'exit']:
                break
            query_rag(query)

if __name__ == "__main__":
    main()
