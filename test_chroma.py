
import chromadb
from chromadb.utils import embedding_functions

try:
    print("Initializing ChromaDB...")
    client = chromadb.PersistentClient(path="chroma_db")
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    collection = client.get_collection(name="ostep_chapters", embedding_function=ef)
    print("Collection loaded.")
    
    print("Querying...")
    results = collection.query(query_texts=["test"], n_results=1)
    print("Query successful.")
    print(results)
except Exception as e:
    print(f"ChromaDB Failed: {e}")
    import traceback
    traceback.print_exc()
