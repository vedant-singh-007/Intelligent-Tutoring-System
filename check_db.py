
import os
import chromadb
from chromadb.utils import embedding_functions

def check():
    if not os.path.exists("chroma_db"):
        print("chroma_db directory does not exist.")
        return

    try:
        client = chromadb.PersistentClient(path="chroma_db")
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
        try:
            collection = client.get_collection(name="ostep_chapters", embedding_function=ef)
            print(f"Collection 'ostep_chapters' found. Count: {collection.count()}")
        except Exception as e:
            print(f"Collection 'ostep_chapters' NOT found. Error: {e}")
    except Exception as e:
        print(f"Error accessing ChromaDB: {e}")

if __name__ == "__main__":
    check()
