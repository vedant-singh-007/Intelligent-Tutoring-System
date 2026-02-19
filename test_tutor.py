
import tutor_llm
import chromadb
from chromadb.utils import embedding_functions

def test_tutor():
    print("Initialize resources...")
    chroma_client = chromadb.PersistentClient(path="chroma_db")
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    collection = chroma_client.get_collection(name="ostep_chapters", embedding_function=ef)
    
    query = "Explain deadlock"
    print(f"Testing query: {query}")
    
    print("1. get_rag_context...")
    context, metas = tutor_llm.get_rag_context(query, collection)
    print(f"Context length: {len(context)}")
    print(f"Metas: {metas}")
    if not context:
        print("ERROR: No context found")
        return

    print("2. identify_concept...")
    try:
        analysis = tutor_llm.identify_concept(query, context)
        print(f"Analysis: {analysis}")
    except Exception as e:
        print(f"ERROR in identify_concept: {e}")
        return

    main_concept = analysis.get("main_concept", query)
    prereqs = analysis.get("prerequisites", [])
    
    print("3. generate_quiz...")
    try:
        quiz = tutor_llm.generate_quiz(main_concept, prereqs, n_questions=1)
        print(f"Quiz: {quiz}")
    except Exception as e:
        print(f"ERROR in generate_quiz: {e}")

    print("4. get_concept_explanation (New Feature)...")
    try:
        explanation = tutor_llm.get_concept_explanation(main_concept, context)
        print(f"Explanation: {explanation}")
        if "cannot answer" in explanation.lower() and not context:
            print("SUCCESS: Correctly identified no context.")
    except Exception as e:
        print(f"ERROR in get_concept_explanation: {e}")

    print("5. get_answer...")
    try:
        answer = tutor_llm.get_answer(query, context)
        print(f"Answer length: {len(answer)}")
    except Exception as e:
        print(f"ERROR in get_answer: {e}")

if __name__ == "__main__":
    test_tutor()
