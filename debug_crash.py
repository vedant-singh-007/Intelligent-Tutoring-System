
import os
import sys
# Add current dir to path
sys.path.append(os.getcwd())

from dotenv import load_dotenv
load_dotenv()

import chromadb
from chromadb.utils import embedding_functions
import tutor_llm
from knowledge_manager import KnowledgeManager

print("Initializing components...")
try:
    km = KnowledgeManager()
    
    CHROMA_PATH = "chroma_db"
    COLLECTION_NAME = "ostep_chapters"
    
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    collection = client.get_collection(name=COLLECTION_NAME, embedding_function=ef)
    print("Components initialized.")
    
    query = "What is a semaphore?"
    print(f"Testing query: {query}")
    
    # 1. RAG
    print("Step 1: RAG Context Retrieval")
    context, metas = tutor_llm.get_rag_context(query, collection)
    print(f"Context length: {len(context)}")
    
    # 2. Identify Concept
    print("Step 2: Identify Concept")
    analysis = tutor_llm.identify_concept(query, context)
    print(f"Analysis: {analysis}")
    
    # 3. Check Mastery
    print("Step 3: Check Mastery")
    prereqs = analysis.get("prerequisites", [])
    for p in prereqs:
        m = km.get_mastery(p)
        print(f"  {p}: {m}")
        
    # 4. Tutor Agent
    print("Step 4: Tutor Agent")
    agent = tutor_llm.TutorAgent()
    answer, steps = agent.run(query, context)
    print("Final Answer received.")
    print(answer[:100])

except Exception as e:
    print("\nCRASH DETECTED!")
    import traceback
    traceback.print_exc()
