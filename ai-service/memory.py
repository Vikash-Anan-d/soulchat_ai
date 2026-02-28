import faiss
import numpy as np
import os
from sentence_transformers import SentenceTransformer

class VectorMemory:
    def __init__(self, dimension=384, db_path="memory.index"):
        self.dimension = dimension
        self.db_path = db_path
        self.encoder = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Load or create FAISS index
        if os.path.exists(self.db_path):
            self.index = faiss.read_index(self.db_path)
            print("Loaded existing memory index.")
        else:
            self.index = faiss.IndexFlatL2(self.dimension)
            print("Created new memory index.")
            
        # Keep an in-memory map of index -> text for retrieval 
        # (In production, you'd use a real DB like Postgres to map vectors to metadata)
        self.documents = []  
        self.doc_file = "documents.txt"
        
        if os.path.exists(self.doc_file):
            with open(self.doc_file, "r", encoding="utf-8") as f:
                self.documents = f.read().splitlines()

    def add_memory(self, text: str):
        # Encode text to vector
        vector = self.encoder.encode([text]).astype('float32')
        
        # Add to FAISS index
        self.index.add(vector)
        
        # Add to doc list mapping
        self.documents.append(text)
        
        # Save to disk
        faiss.write_index(self.index, self.db_path)
        with open(self.doc_file, "a", encoding="utf-8") as f:
            f.write(f"{text}\n")
            
        print(f"Stored memory: {text[:50]}...")

    def retrieve_context(self, query: str, top_k=3) -> list:
        if self.index.ntotal == 0:
            return []
            
        # Encode query
        query_vector = self.encoder.encode([query]).astype('float32')
        
        # Search FAISS
        distances, indices = self.index.search(query_vector, min(top_k, self.index.ntotal))
        
        # Fetch actual text
        results = []
        for match_idx in indices[0]:
            if match_idx != -1 and match_idx < len(self.documents):
                results.append(self.documents[match_idx])
                
        return results

# Singleton instance
memory_db = VectorMemory()
