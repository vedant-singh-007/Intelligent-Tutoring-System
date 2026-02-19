import os
import glob
from dotenv import load_dotenv
import chromadb
from chromadb.utils import embedding_functions
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Load environment variables
load_dotenv()

# Configuration
PDF_DIR = "data/pdfs"
CHROMA_PATH = "chroma_db"
COLLECTION_NAME = "ostep_chapters"

def load_and_chunk_pdfs(directory):
    """Loads text from PDFs and splits into chunks with page metadata."""
    chunks = []
    pdf_files = glob.glob(os.path.join(directory, "*.pdf"))
    
    print(f"Found {len(pdf_files)} PDF files.")
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=100,
        length_function=len,
        is_separator_regex=False,
    )
    
    for pdf_path in pdf_files:
        try:
            filename = os.path.basename(pdf_path)
            reader = PdfReader(pdf_path)
            
            print(f"Processing: {filename}")
            
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if not page_text.strip():
                    continue
                    
                # Split the page text
                page_chunks = text_splitter.split_text(page_text)
                
                for j, text in enumerate(page_chunks):
                    chunks.append({
                        "id": f"{filename}_p{i+1}_{j}",
                        "text": text,
                        "source": filename,
                        "page": i + 1  # 1-indexed page number
                    })
                    
        except Exception as e:
            print(f"Error processing {pdf_path}: {e}")
            
    return chunks

def save_to_chroma(chunks):
    """Saves chunks to ChromaDB using local embeddings."""
    chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
    
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    
    # Reset collection
    try:
        chroma_client.delete_collection(name=COLLECTION_NAME)
        print("Deleted existing collection.")
    except Exception:
        pass
    
    collection = chroma_client.create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef
    )
    
    batch_size = 100 
    print(f"Saving {len(chunks)} chunks to ChromaDB...")
    
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i+batch_size]
        
        ids = [chunk["id"] for chunk in batch]
        documents = [chunk["text"] for chunk in batch]
        metadatas = [{"source": chunk["source"], "page": chunk["page"]} for chunk in batch]
        
        collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
        print(f"Processed batch {i} to {i+len(batch)}")

    print(f"Saved to {CHROMA_PATH}.")

def main():
    print("Starting ingestion with page metadata...")
    chunks = load_and_chunk_pdfs(PDF_DIR)
    save_to_chroma(chunks)
    print("Ingestion complete.")

if __name__ == "__main__":
    main()
