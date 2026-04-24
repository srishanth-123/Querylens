import os
import google.generativeai as genai
from typing import List, Dict, Any
from dotenv import load_dotenv
import numpy as np

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# In-memory vector store
# video_id -> {"chunks": [...], "embeddings": [...]}
vector_store: Dict[str, Dict[str, Any]] = {}

def clear_kb():
    """
    Clears the in-memory vector store.
    """
    vector_store.clear()
    print("Knowledge Base cleared.")

def chunk_text(text: str, max_chars: int = 2000, overlap: int = 200) -> List[str]:
    """
    Chunk text into smaller segments.
    """
    text = text.strip()
    if not text:
        return []

    chunks: List[str] = []
    start = 0
    length = len(text)

    while start < length:
        end = min(start + max_chars, length)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        
        if end == length:
            break

        start = end - overlap
        if start < 0:
            start = 0
            
    return chunks

def get_embedding(text: str) -> List[float]:
    try:
        result = genai.embed_content(
            model="models/text-embedding-004",
            content=text,
            task_type="retrieval_document"
        )
        return result['embedding']
    except Exception as e:
        print(f"Gemini Embedding error: {e}")
        return []

def add_video_to_kb(video_id: str, transcript: str) -> List[str]:
    """
    Chunk transcript, embed using Gemini, and store in memory.
    """
    print(f"Inside add_video_to_kb for {video_id}")
    chunks = chunk_text(transcript)
    print(f"Chunked text into {len(chunks)} chunks")
    if not chunks:
        return []

    embeddings = []
    for chunk in chunks:
        emb = get_embedding(chunk)
        if emb:
            embeddings.append(emb)
        else:
            # Fallback mock embedding if API fails
            embeddings.append([0.0] * 768) 

    vector_store[video_id] = {
        "chunks": chunks,
        "embeddings": embeddings
    }
    print("Stored in vector_store")
    
    return chunks

def query_kb(video_id: str, question: str, top_k: int = 5) -> List[str]:
    """
    Retrieve relevant chunks for a specific video using Gemini Embeddings.
    """
    kb = vector_store.get(video_id)
    if kb is None:
        return []

    chunks: List[str] = kb["chunks"]
    embeddings: List[List[float]] = kb["embeddings"]
    
    # Embed question
    try:
        q_result = genai.embed_content(
            model="models/text-embedding-004",
            content=question,
            task_type="retrieval_query"
        )
        q_emb = q_result['embedding']
    except Exception as e:
        print(f"Gemini Query Embedding error: {e}")
        return chunks[:top_k] # Fallback

    # Cosine Similarity
    scores = []
    for i, emb in enumerate(embeddings):
        dot_product = np.dot(q_emb, emb)
        norm_q = np.linalg.norm(q_emb)
        norm_doc = np.linalg.norm(emb)
        if norm_q > 0 and norm_doc > 0:
            score = dot_product / (norm_q * norm_doc)
        else:
            score = 0.0
        scores.append((score, chunks[i]))
    
    # Sort by score
    scores.sort(key=lambda x: x[0], reverse=True)
    
    return [s[1] for s in scores[:top_k]]
